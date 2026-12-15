from datetime import date
from io import BytesIO
import unittest

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader

from app.bases_legales import bases_legales, catalogue
from app.engine.calcul import Dossier, Referentiel, calculer
from app.main import app


class BasesLegalesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=Referentiel()

    def dossier(self,sg,naissance=date(1990,6,15),**kw):
        return Dossier("Cas fictif",naissance,date(2023,1,1),sg,**kw)

    def test_catalogue_integrite(self):
        refs,liens=catalogue()
        self.assertTrue(all(l["reference_id"] in refs for l in liens if l["reference_id"]))
        self.assertTrue(all(r["url"].startswith("https://") for r in refs.values()))
        self.assertEqual(len(refs),115)
        self.assertTrue(all(None not in l for l in liens))

    def test_filtrage_toutes_carrieres(self):
        attendus={
            "A1":"Art. 12 (1) a) à c)", "A2":"Art. 12 (2) a) à c)",
            "B1":"Art. 12 (3) a) à c)", "C1":"Art. 12 (4)",
            "C2":"Art. 12 (6)", "C2bis_TRANSPORT":"Art. 12 (5) 1°",
            "C2bis_MUNICIPAL":"Art. 12 (5) 2°",
            "E_A1":"Art. 43 (1)-(2)", "E_A2":"Art. 44 (1)-(2)",
            "E_B1":"Art. 45 (1)-(2)", "E_C1":"Art. 46 (1)-(2)", "E_C2":"Art. 47",
        }
        for sg,params in self.ref.sous_groupes.items():
            with self.subTest(sous_groupe=sg):
                d=self.dossier(sg)
                r=calculer(d,self.ref)
                rubriques=bases_legales(d,r,self.ref)
                references=[x for rubrique in rubriques for x in rubrique.references]
                articles={a for x in references for a in x.articles}
                c=params["carriere_id"]
                enseignement = sg.endswith("_ENSEIGNEMENT")
                enseignement_ec = enseignement and d.est_employe
                self.assertIn({"E_A1":"Art. 95 (4)","E_A2":"Art. 95 (5)","E_B1":"Art. 95 (6)"}[c] if enseignement_ec else "Art. 36 et 37" if enseignement else attendus[c],articles)
                if enseignement:
                    self.assertNotIn(attendus[c],articles)
                    self.assertFalse(any(x.source.startswith("RGD du 28.07.2017") for x in references))
                else:
                    self.assertFalse(any(x.source.startswith("Loi du 26.07.2023") for x in references))
                for autre,article in attendus.items():
                    if autre!=c:
                        self.assertNotIn(article,articles)
                self.assertIn("Art. 90" if enseignement_ec else "Art. 35" if d.est_employe else "Art. 47 (6)" if enseignement else "Art. 26 (8)",articles)
                self.assertNotIn("Art. 26 (8)" if d.est_employe else "Art. 35",articles)
                self.assertNotIn("Art. 7 (4)" if d.est_employe else "Art. 22 (2)",articles)
                self.assertIn("Art. 77" if enseignement_ec else "Art. 22 (2)" if d.est_employe else "Art. 7 (4)",articles)
                self.assertFalse(any("RGD du 14.08.2017" in x.source for x in references))
                self.assertFalse(any("Art. 8 (ancienne" in a for a in articles))
                self.assertEqual(len({x.titre for x in rubriques}),len(rubriques))
                if enseignement_ec:
                    self.assertIn("Art. 76 (4)",articles)
                    self.assertNotIn("Art. 35",articles)
                    self.assertNotIn("Art. 38",articles)
                if d.est_employe and not enseignement:
                    echelon=next(x for x in rubriques if x.titre=="Avancements en échelon")
                    self.assertIn("renvoi précis à confirmer",echelon.note)

    def test_examen_bloquant(self):
        d=self.dossier("B1_ADMIN",examen_non_reussi=True)
        r=calculer(d,self.ref)
        rubriques=bases_legales(d,r,self.ref)
        self.assertTrue(any(x.titre=="Examens et formations" for x in rubriques))
        d=self.dossier("E_A1_ADMIN")
        rubriques=bases_legales(d,calculer(d,self.ref),self.ref)
        articles={a for x in rubriques for y in x.references for a in y.articles}
        self.assertNotIn("Art. 38",articles)

    def test_trois_formats(self):
        client=TestClient(app)
        for statut,sg,article,exclu in [
            ("FONCTIONNAIRE","B1_ADMIN","Art. 12 (3) a) à c)","Art. 45 (1)-(2)"),
            ("EMPLOYE","E_B1_ADMIN","Art. 45 (1)-(2)","Art. 12 (3) a) à c)"),
        ]:
            with self.subTest(statut=statut):
                data=dict(statut=statut,nom="Cas fictif",naissance="1990-06-15",
                          nomination_provisoire="2023-01-01",groupe="B1",sous_groupe_id=sg,
                          duree_service="24",reduction="0")
                html=client.post("/calculer",data=data)
                self.assertEqual(html.status_code,200)
                section=html.text.split('id="bases-legales"',1)[1]
                self.assertIn(article,section)
                self.assertNotIn(exclu,section)
                self.assertIn('href="https://',section)
                self.assertIn("Bases légales",section)
                titre = "RGD du 28.07.2017 — " + ("Employés" if statut == "EMPLOYE" else "Fonctionnaires")
                self.assertIn(titre,section)
                self.assertIn("Loi du 24.12.1985 — Statut général",section)
                pdf=client.post("/imprimer",data=data)
                self.assertEqual(pdf.status_code,200)
                pages=PdfReader(BytesIO(pdf.content)).pages
                conditions=" ".join(" ".join(p.extract_text().split()) for p in pages[1:])
                self.assertIn("Bases légales",conditions)
                self.assertIn(titre,conditions)
                self.assertIn("Loi du 24.12.1985 — Statut général",conditions)
                self.assertIn(article,conditions)
                self.assertNotIn(exclu,conditions)
                self.assertTrue(any(a.get_object().get("/A",{}).get("/URI")
                                    for page in pages[1:] for a in page.get("/Annots",[])))
                xlsx=client.post("/exporter",data=data)
                self.assertEqual(xlsx.status_code,200)
                wb=load_workbook(BytesIO(xlsx.content))
                cellules=[c for row in wb["Conditions"] for c in row if c.value]
                self.assertTrue(any(c.value=="BASES LÉGALES" for c in cellules))
                self.assertTrue(any(titre in str(c.value) for c in cellules))
                self.assertTrue(any("Loi du 24.12.1985 — Statut général" in str(c.value) for c in cellules))
                self.assertTrue(any(article in str(c.value) and c.hyperlink for c in cellules))
                self.assertFalse(any(exclu in str(c.value) for c in cellules))
                self.assertFalse(any(c.data_type=="f" for c in cellules))

    def test_libelles_hypotheses_trois_formats(self):
        client = TestClient(app)
        commun = "30 jours de formation continue supposés accomplis"
        formation12 = "12 jours de formation continue supposés accomplis"
        for statut, groupe, sg, attendus, exclus in [
            ("FONCTIONNAIRE", "B1", "B1_ADMIN",
             ("Examen de promotion supposé réussi", formation12, commun),
             ("Examen de carrière supposé réussi", "cycle de formation en management public")),
            ("EMPLOYE", "B1", "E_B1_ADMIN",
             ("Examen de carrière supposé réussi", formation12, commun),
             ("Examen de promotion supposé réussi", "cycle de formation en management public")),
            ("FONCTIONNAIRE", "A1", "A1_ENSEIGNEMENT",
             (formation12, commun),
             ("Examen de promotion supposé réussi", "Examen de carrière supposé réussi", "cycle de formation en management public")),
            ("FONCTIONNAIRE", "A1", "A1_ADMIN",
             ("12 jours cycle de formation en management public supposés accomplis", commun),
             ("Examen de promotion supposé réussi", "Examen de carrière supposé réussi", formation12)),
        ]:
            with self.subTest(sous_groupe=sg):
                d = self.dossier(sg)
                resultat = calculer(d, self.ref)
                for libelle in attendus:
                    self.assertIn(libelle, resultat.hypotheses)
                data = dict(statut=statut, nom="Cas fictif", naissance="1990-06-15",
                            nomination_provisoire="2023-01-01", groupe=groupe,
                            sous_groupe_id=sg, duree_service="24", reduction="0")
                html = client.post("/calculer", data=data)
                self.assertEqual(html.status_code, 200)
                pdf = client.post("/imprimer", data=data)
                self.assertEqual(pdf.status_code, 200)
                texte_pdf = " ".join(" ".join(p.extract_text().split())
                                     for p in PdfReader(BytesIO(pdf.content)).pages)
                xlsx = client.post("/exporter", data=data)
                self.assertEqual(xlsx.status_code, 200)
                wb = load_workbook(BytesIO(xlsx.content))
                texte_excel = " ".join(str(c.value) for row in wb["Conditions"] for c in row if c.value)
                for texte in (html.text, texte_pdf, texte_excel):
                    for libelle in attendus:
                        self.assertIn(libelle, texte)
                    for libelle in exclus + ("Examen supposé réussi", "Formation 12 jours supposée accomplie",
                                              "Formation 30 jours supposée accomplie"):
                        self.assertNotIn(libelle, texte)

    def test_enseignement_avancements(self):
        from dataclasses import replace
        for formation12, formation30 in [(None,None),
                                         (date(2041,3,15),date(2049,8,2))]:
            d = self.dossier("A1_ADMIN", formation_12=formation12, formation_30=formation30)
            a = calculer(d,self.ref)
            b = calculer(replace(d,sous_groupe_id="A1_ENSEIGNEMENT"),self.ref)
            self.assertEqual(a.carriere_id,b.carriere_id)
            self.assertEqual(a.computation,b.computation)
            self.assertEqual([(e.date,e.ordre,e.situation) for e in a.carriere],
                             [(e.date,e.ordre,e.situation) for e in b.carriere])
            self.assertEqual([e.situation.grade for e in b.carriere if e.nature=="AVANCEMENT_GRADE"],["13","14","15","16"])
            self.assertFalse(any(e.nature=="PROMOTION" for e in b.carriere))
            self.assertEqual([e.situation.grade for e in a.carriere if e.nature=="PROMOTION"],["15","16"])
            self.assertEqual(a.bonification_mois,b.bonification_mois)
            from app.engine.accessoires import supplement_55
            self.assertEqual([x.prime for x in supplement_55(d,a,self.ref)[0]],
                             [x.prime for x in supplement_55(replace(d,sous_groupe_id="A1_ENSEIGNEMENT"),b,self.ref)[0]])
        # Formation de 12 jours tardive : le dernier avancement n’attend qu’un an.
        d = self.dossier("A1_ENSEIGNEMENT",formation_12=date(2047,3,15),formation_30=date(2047,4,15))
        b = calculer(d,self.ref)
        a = calculer(replace(d,sous_groupe_id="A1_ADMIN"),self.ref)
        self.assertEqual([(e.situation.grade,e.date) for e in b.carriere if e.nature=="AVANCEMENT_GRADE"],
                         [("13",date(2028,1,1)),("14",date(2031,1,1)),("15",date(2047,4,1)),("16",date(2048,4,1))])
        self.assertEqual(next(e.date for e in a.carriere if e.nature=="PROMOTION" and e.situation.grade=="16"),date(2050,4,1))
        self.assertFalse(any(e.nature=="PROMOTION" for e in b.carriere))
        client = TestClient(app)
        data = dict(statut="FONCTIONNAIRE",nom="Cas fictif",naissance="1990-06-15",
                    nomination_provisoire="2023-01-01",groupe="A1",sous_groupe_id="A1_ENSEIGNEMENT",
                    duree_service="24",reduction="0",formation_12="2041-03-15",formation_30="2049-08-02")
        html=client.post("/calculer",data=data)
        self.assertEqual(html.status_code,200)
        self.assertIn("A1 — Enseignement",html.text)
        self.assertEqual(html.text.count(">Avancement en traitement"),4)
        self.assertNotIn(">Promotion<",html.text)
        self.assertIn("Loi du 26.07.2023 — Enseignement musical",html.text)
        self.assertNotIn("Base spécifique à confirmer",html.text)
        self.assertNotIn("RGD du 28.07.2017 — Fonctionnaires",html.text)
        self.assertIn("art. 47 (6)",html.text)
        self.assertIn("Formation 12 jours",html.text)
        pdf=client.post("/imprimer",data=data)
        self.assertEqual(pdf.status_code,200)
        texte=" ".join(" ".join(p.extract_text().split()) for p in PdfReader(BytesIO(pdf.content)).pages)
        self.assertIn("Enseignement",texte)
        self.assertEqual(texte.count("Avancement en traitement"),4)
        self.assertNotIn(" Promotion ",texte)
        self.assertIn("Loi du 26.07.2023 — Enseignement musical",texte)
        self.assertIn("Art. 47 (6)",texte)
        self.assertNotIn("RGD du 28.07.2017 — Fonctionnaires",texte)
        self.assertIn("Formation 12 jours",texte)
        excel=client.post("/exporter",data=data)
        self.assertEqual(excel.status_code,200)
        wb=load_workbook(BytesIO(excel.content))
        self.assertTrue(any(c.value=="Formation 12 jours" for row in wb["Conditions"] for c in row))
        self.assertFalse(any(c.value=="Cycle de management public" for row in wb["Conditions"] for c in row))
        remarques = [str(c.value) for row in wb.worksheets[0] for c in row if c.value]
        self.assertEqual(sum("Avancement en traitement" in x for x in remarques),4)
        self.assertFalse(any(x.startswith("Promotion") for x in remarques))
        cellules = [c for row in wb["Conditions"] for c in row if c.value]
        self.assertTrue(any("Loi du 26.07.2023 — Enseignement musical" in str(c.value) and c.hyperlink for c in cellules))
        self.assertFalse(any("RGD du 28.07.2017 — Fonctionnaires" in str(c.value) for c in cellules))
        invalide=client.post("/calculer",data={**data,"formation_30":"2041-03-15"})
        self.assertEqual(invalide.status_code,422)
        self.assertIn("date d’accomplissement (Formation 12 jours)",invalide.text)
        self.assertEqual(client.post("/calculer",data={**data,"statut":"EMPLOYE"}).status_code,422)

    def test_employes_enseignement(self):
        from dataclasses import replace
        from app.engine.accessoires import supplement_55
        from app.engine.calcul import ajouter_mois
        client=TestClient(app)
        for groupe, seuils, plafond in [
            ("A1", [("13",48),("14",84),("15",240)],530),
            ("A2", [("11",48),("12",84),("13",240)],470),
            ("B1", [("8",48),("9",84),("10",132),("11",228),("12",300)],435),
        ]:
            with self.subTest(groupe=groupe):
                sg="E_"+groupe+"_ENSEIGNEMENT"
                d=self.dossier(sg,naissance=date(1970,6,15),examen_non_reussi=True)
                r=calculer(d,self.ref)
                ordinaire=replace(d,sous_groupe_id="E_"+groupe+"_ADMIN",examen_non_reussi=False)
                a=calculer(ordinaire,self.ref)
                self.assertEqual(r.computation,a.computation)
                self.assertEqual([(e.date,e.ordre,e.situation) for e in r.carriere],
                                 [(e.date,e.ordre,e.situation) for e in a.carriere])
                self.assertEqual([(e.situation.grade,e.date) for e in r.carriere if e.nature=="AVANCEMENT_GRADE"],
                                 [(g,ajouter_mois(r.nomination_definitive,m)) for g,m in seuils])
                self.assertEqual(r.carriere[-1].situation.points,plafond)
                self.assertFalse(any("examen" in h.lower() for h in r.hypotheses))
                self.assertEqual([x.prime for x in supplement_55(d,r,self.ref)[0]],
                                 [x.prime for x in supplement_55(ordinaire,a,self.ref)[0]])
                self.assertFalse(supplement_55(d,r,self.ref)[1])
                self.assertFalse(self.ref.examen_requis(d))
                data=dict(statut="EMPLOYE",nom="Cas fictif",naissance="1970-06-15",
                          nomination_provisoire="2023-01-01",groupe=groupe,sous_groupe_id=sg,
                          duree_service="24",reduction="0",examen_non_reussi="1")
                html=client.post("/calculer",data=data)
                self.assertEqual(html.status_code,200)
                self.assertIn(groupe+" — Enseignement",html.text)
                self.assertIn("art. 90",html.text)
                self.assertIn("Loi du 26.07.2023 — Enseignement musical",html.text)
                self.assertNotIn("RGD du 28.07.2017 — Employés",html.text)
                self.assertNotIn("Examen de carrière supposé réussi",html.text)
                pdf=client.post("/imprimer",data=data)
                self.assertEqual(pdf.status_code,200)
                texte=" ".join(" ".join(p.extract_text().split()) for p in PdfReader(BytesIO(pdf.content)).pages)
                xlsx=client.post("/exporter",data=data)
                self.assertEqual(xlsx.status_code,200)
                wb=load_workbook(BytesIO(xlsx.content))
                excel=" ".join(str(c.value) for row in wb["Conditions"] for c in row if c.value)
                for sortie in (texte,excel):
                    self.assertIn("Loi du 26.07.2023 — Enseignement musical",sortie)
                    self.assertIn("Art. 90",sortie)
                    self.assertNotIn("Examen de carrière supposé réussi",sortie)
                    self.assertNotIn("RGD du 28.07.2017 — Employés",sortie)
        # B1 ordinaire reste soumis à l’examen, y compris au supplément.
        d=self.dossier("E_B1_ENSEIGNEMENT",naissance=date(1970,6,15),
                       formation_12=date(2051,3,15),formation_30=date(2051,4,15))
        r=calculer(d,self.ref)
        self.assertEqual([(e.situation.grade,e.date) for e in r.carriere if e.nature=="AVANCEMENT_GRADE"][-2:],
                         [("11",date(2051,4,1)),("12",date(2052,4,1))])
        self.assertFalse(self.ref.examen_requis(d))
        self.assertTrue(self.ref.examen_requis(replace(d,sous_groupe_id="E_B1_ADMIN")))
