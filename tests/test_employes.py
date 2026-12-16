from datetime import date
from dataclasses import replace
from io import BytesIO
import unittest

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from app.engine.calcul import Dossier, ErreurCalcul, Referentiel, calculer, ajouter_mois
from app.main import app


def j(s):
    return date.fromisoformat(s)


class EmployesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = Referentiel()

    def dossier(self, **kw):
        return replace(Dossier("Exercice employé", j("1980-06-15"), j("2023-01-01"), "E_B1_ADMIN"), **kw)

    def transitions(self, d):
        return {e.situation.grade: e for e in calculer(d,self.ref).carriere
                if e.nature in ("AVANCEMENT_GRADE","PROMOTION")}

    def test_seuils(self):
        for groupe, expected in {
            "A1":{"13":4,"14":7,"15":20},
            "A2":{"11":4,"12":7,"13":20},
            "B1":{"8":4,"9":7,"10":11,"11":19,"12":25},
            "C1":{"5":4,"6":7,"7bis":19},
            "C2":{"3":3,"4":6,"5":19}
        }.items():
            with self.subTest(groupe=groupe):
                events=self.transitions(self.dossier(sous_groupe_id="E_"+groupe+"_ADMIN"))
                self.assertEqual({g:e.date for g,e in events.items()},
                    {g:ajouter_mois(j("2025-01-01"),ans*12) for g,ans in expected.items()})

    def test_examen_et_dispense(self):
        # 50 ans déjà atteints avant le seuil de 8 années : pas d'avancement anticipé.
        for groupe,grade in [("B1","9"),("C1","6"),("C2","4")]:
            with self.subTest(groupe=groupe):
                d=self.dossier(sous_groupe_id="E_"+groupe+"_ADMIN", naissance=j("1960-06-15"),
                              examen_non_reussi=True)
                res=calculer(d,self.ref)
                self.assertEqual(self.transitions(d)[grade].date,j("2033-01-01"))
                self.assertEqual(res.carriere[-1].situation.grade,grade)
                self.assertEqual(res.motif_fin,"EXAMEN_PROMOTION_NON_REUSSI")
        # Seuil d'âge plus tardif.
        d=self.dossier(naissance=j("1990-06-15"),examen_non_reussi=True)
        self.assertEqual(self.transitions(d)["9"].date,j("2040-07-01"))
        # Réussite ultérieure débloque la progression selon les seuils ordinaires.
        d=replace(d,examen_non_reussi=False,examen=j("2041-03-15"))
        events=self.transitions(d)
        self.assertEqual(events["9"].date,j("2040-07-01"))
        self.assertEqual(events["10"].date,j("2041-07-01"))
        # Si la réussite intervient après le délai minimal, sa date d’effet prévaut.
        d=replace(d,examen=j("2041-09-15"))
        self.assertEqual(self.transitions(d)["10"].date,j("2041-10-01"))

    def test_delai_minimal_dans_toutes_les_carrieres(self):
        for groupe in ("A1","A2","B1","C1","C2"):
            with self.subTest(groupe=groupe):
                c="E_"+groupe
                premier=self.ref.carrieres[c]["grade_computation"]
                transitions=[(g,t) for (cid,g),t in self.ref.transitions.items() if cid==c]
                for g,t in transitions:
                    self.assertEqual(t.mois_precedent,None if g==premier else 12)
                for d in (self.dossier(sous_groupe_id=c+"_ADMIN"),
                          self.dossier(sous_groupe_id=c+"_ADMIN",
                                       naissance=j("2005-06-15"),examen=j("2048-03-15"),
                                       formation_12=j("2051-02-13"),formation_30=j("2051-07-15"))):
                    dates=[e.date for e in self.transitions(d).values()]
                    self.assertTrue(all(b>=ajouter_mois(a,12) for a,b in zip(dates,dates[1:])))

    def test_examen_tardif_delai_minimal(self):
        # Examen après les seuils ordinaires, mais avant la dispense à 50 ans.
        for groupe, expected in {
            "B1":{"8":"2029-01-01","9":"2048-04-01","10":"2049-04-01",
                  "11":"2050-04-01","12":"2051-04-01"},
            "C1":{"5":"2029-01-01","6":"2048-04-01","7bis":"2049-04-01"},
            "C2":{"3":"2028-01-01","4":"2048-04-01","5":"2049-04-01"},
        }.items():
            with self.subTest(groupe=groupe):
                d=self.dossier(sous_groupe_id="E_"+groupe+"_ADMIN",
                               naissance=j("2005-06-15"),examen=j("2048-03-15"))
                events=self.transitions(d)
                self.assertEqual({g:e.date for g,e in events.items()},
                                 {g:j(v) for g,v in expected.items()})

    def test_formation_tardive_delai_minimal(self):
        d=self.dossier(formation_12=j("2051-02-13"),formation_30=j("2051-07-15"))
        events=self.transitions(d)
        self.assertEqual(events["11"].date,j("2051-03-01"))
        self.assertEqual(events["12"].date,j("2052-03-01"))
        d=replace(d,formation_30=j("2052-07-15"))
        self.assertEqual(self.transitions(d)["12"].date,j("2052-08-01"))

    def test_report_anniversaire_50_ans(self):
        for sg,grade in [("B1_ADMIN","9"),("C1_ADMIN","6"),("C2_ADMIN","4"),
                         ("C2bis_TRANSPORT","6"),("C2bis_MUNICIPAL","6"),
                         ("E_B1_ADMIN","9"),("E_C1_ADMIN","6"),("E_C2_ADMIN","4")]:
            for naissance,attendu in [("1990-06-01","2040-06-01"),
                                       ("1990-06-02","2040-07-01")]:
                with self.subTest(sous_groupe=sg,naissance=naissance):
                    d=self.dossier(sous_groupe_id=sg,naissance=j(naissance),
                                   examen_non_reussi=True)
                    self.assertEqual(self.transitions(d)[grade].date,j(attendu))

    def test_initiation(self):
        d=self.dossier()
        r=calculer(d,self.ref)
        self.assertEqual(r.carriere[0].situation.points,194)
        self.assertEqual(r.carriere[1].situation.points,203)
        self.assertEqual(r.carriere[1].date,j("2024-01-01"))
        self.assertEqual(r.periodes[-1].periode.employeur,"Période d’initiation")
        r=calculer(replace(d,reduction=12),self.ref)
        self.assertEqual(r.nomination_definitive,j("2024-01-01"))
        self.assertFalse(any(e.nature=="INITIATION_DEUXIEME_ANNEE" for e in r.carriere))
        with self.assertRaises(ErreurCalcul):
            calculer(replace(d,duree_service=36),self.ref)

    def test_formation(self):
        d=self.dossier(formation_12=j("2045-02-13"),formation_30=j("2052-06-15"))
        events=self.transitions(d)
        self.assertEqual(events["11"].date,j("2045-03-01"))
        self.assertEqual(events["12"].date,j("2052-07-01"))
        d=replace(d,sous_groupe_id="E_A1_ADMIN",formation_30=j("2046-06-15"))
        self.assertEqual(self.transitions(d)["15"].date,j("2046-07-01"))

    def test_interface_et_exports(self):
        client=TestClient(app)
        data=dict(statut="EMPLOYE",nom="",naissance="1980-06-15",
            nomination_provisoire="2023-01-01",groupe="B1",sous_groupe_id="E_B1_ADMIN",
            duree_service="24",reduction="0",examen="2031-02-01")
        html=client.post("/calculer",data=data)
        self.assertEqual(html.status_code,200)
        resultat=html.text.split('id="resultats"',1)[1]
        for label in ("Fiche d’indemnité","Engagement","Début de carrière","Période d’initiation","Examen de carrière","Avancement","435"):
            self.assertIn(label,resultat)
        self.assertNotIn("Nomination définitive",resultat)
        self.assertNotIn("Avancement en traitement",resultat)
        self.assertNotIn("Promotion —",resultat)
        response=client.post("/exporter",data=data)
        self.assertEqual(response.status_code,200)
        wb=load_workbook(BytesIO(response.content))
        ws=wb.active
        self.assertEqual(ws["B7"].value,"Engagement")
        self.assertEqual(ws["B9"].value,"Début de carrière")
        self.assertEqual(ws["B11"].value,"Groupe d’indemnité")
        self.assertTrue(any(c.value=="Avancement" or isinstance(c.value,str) and c.value.startswith("Avancement —")
                            for row in ws for c in row))
        self.assertIn("Fiche_indemnite.xlsx",response.headers["content-disposition"])
        response=client.post("/imprimer",data=data)
        self.assertEqual(response.status_code,200)
        pdf=PdfReader(BytesIO(response.content))
        self.assertEqual(len(pdf.pages),2)
        text=pdf.pages[0].extract_text()
        self.assertIn("Engagement",text)
        self.assertIn("Début de carrière",text)
        self.assertIn("435",text)
        self.assertNotIn("Nomination définitive",text)
        self.assertIn("Examen de carrière",pdf.pages[1].extract_text())
        self.assertEqual(client.post("/calculer",data={**data,"statut":"FONCTIONNAIRE"}).status_code,422)
        self.assertEqual(client.post("/calculer",data={**data,"duree_service":"36"}).status_code,422)

    def test_avertissement_tous_formats(self):
        from app.terminologie import AVERTISSEMENT
        client=TestClient(app)
        self.assertIn(AVERTISSEMENT,client.get("/").text)
        for statut,sg in [("FONCTIONNAIRE","B1_ADMIN"),("EMPLOYE","E_B1_ADMIN")]:
            with self.subTest(statut=statut):
                data=dict(statut=statut,nom="",naissance="1990-06-15",
                          nomination_provisoire="2023-01-01",groupe="B1",sous_groupe_id=sg,
                          duree_service="24",reduction="0")
                html=client.post("/calculer",data=data)
                self.assertEqual(html.status_code,200)
                self.assertEqual(html.text.count(AVERTISSEMENT),1)
                avant,resultat=html.text.split('id="resultats"',1)
                self.assertIn(AVERTISSEMENT,avant)
                self.assertNotIn(AVERTISSEMENT,resultat)
                self.assertIn("Simulation non officielle — Règles au 01/08/2026 — Résultats indicatifs.",resultat)
                titre="Fiche de traitement" if statut=="FONCTIONNAIRE" else "Fiche d’indemnité"
                self.assertIn(f'<h2 id="titre-resultats">{titre}</h2>',resultat)
                pdf=client.post("/imprimer",data=data)
                self.assertEqual(pdf.status_code,200)
                pages=PdfReader(BytesIO(pdf.content)).pages
                self.assertEqual(len(pages),2)
                for page in pages:
                    self.assertIn(AVERTISSEMENT," ".join(page.extract_text().split()))
                    fragments=[]
                    page.extract_text(visitor_text=lambda txt,cm,tm,font,size:
                                      fragments.append((txt,font)))
                    self.assertTrue(any("Avertissement" in txt and font and
                                        "Bold" in str(font.get("/BaseFont",""))
                                        for txt,font in fragments))
                    self.assertTrue(any(op==b"rg" and len(args)==3 and
                        all(abs(float(a)-b/255)<0.001 for a,b in zip(args,(139,37,37)))
                        for args,op in page.get_contents().operations))
                    self.assertTrue(any(op==b"rg" and len(args)==3 and
                        all(abs(float(a)-b/255)<0.001 for a,b in zip(args,(253,240,238)))
                        for args,op in page.get_contents().operations))
                xlsx=client.post("/exporter",data=data)
                self.assertEqual(xlsx.status_code,200)
                for sheet in load_workbook(BytesIO(xlsx.content),rich_text=True):
                    cell=next(c for row in sheet for c in row
                              if str(c.value)=="Avertissement : "+AVERTISSEMENT)
                    self.assertIn("SIMULATION NON OFFICIELLE",sheet["B2"].value)
                    self.assertIn("Simulation non officielle",sheet.oddFooter.center.text)
                    self.assertIn("01/08/2026",sheet.oddFooter.center.text)
                    self.assertTrue(cell.value[0].font.b)
                    self.assertFalse(cell.value[1].font.b)
                    self.assertEqual(cell.value[0].font.color.rgb,"FF8B2525")
                    self.assertEqual(cell.value[1].font.color.rgb,"FF8B2525")
                    self.assertEqual(cell.font.color.rgb,"FF8B2525")
                    self.assertEqual(cell.fill.fgColor.rgb,"FFFDF0EE")
