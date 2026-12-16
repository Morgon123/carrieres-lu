from io import BytesIO
import unittest

from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from app.main import app


class ExportPdfTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.donnees = dict(nom="", naissance="1990-07-26",
            nomination_provisoire="2022-01-01", groupe="B1", sous_groupe_id="B1_ADMIN",
            duree_service="24", reduction="0", employeur=["",""],
            debut=["2015-08-15","2020-06-01"], fin=["2020-05-31","2021-12-31"],
            examen="2039-11-19")

    def exporter(self, **kw):
        r = self.client.post("/imprimer", data={**self.donnees, **kw})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(r.headers["content-type"], "application/pdf")
        fichier = "Fiche_indemnite.pdf" if kw.get("statut") == "EMPLOYE" else "Fiche_de_traitement.pdf"
        self.assertIn(f'filename="{fichier}"', r.headers["content-disposition"])
        return PdfReader(BytesIO(r.content))

    def test_deux_pages_b1(self):
        for examen in ("", "2031-03-12", "2039-11-19"):
            with self.subTest(examen=examen):
                pdf = self.exporter(examen=examen)
                self.assertEqual(len(pdf.pages),2)
                for page in pdf.pages:
                    self.assertAlmostEqual(float(page.mediabox.width),595.28,places=1)
                    self.assertAlmostEqual(float(page.mediabox.height),841.89,places=1)
                fiche,conditions = [p.extract_text() for p in pdf.pages]
                for label in ("Fiche de traitement","Nom et prénom","Périodes computables",
                              "Développement de la carrière","13/10","470","55 ans","Max."):
                    self.assertIn(label,fiche)
                self.assertEqual(pdf.get_fields()["nom"]["/V"], "")
                self.assertIn("B1 — Administratif",fiche)
                self.assertIn("Nomination provisoire",fiche)
                self.assertIn("01/01/2022",fiche)
                self.assertLess(fiche.index("Nomination provisoire"),fiche.index("Nomination définitive"))
                self.assertNotIn("Dernier classement simulé",fiche)
                self.assertNotIn("Conditions et hypothèses",fiche)
                self.assertIn("Conditions et hypothèses",conditions)
                self.assertNotIn("Développement de la carrière",conditions)
                # Vérifie la présence de la couleur CSS des événements importants.
                ops = pdf.pages[0].get_contents().operations
                self.assertTrue(any(op == b"rg" and len(args)==3 and
                    all(abs(float(a)-b/255)<0.001 for a,b in zip(args,(234,242,247)))
                    for args,op in ops))

    def test_periodes_ordre_chronologique(self):
        pdf = self.exporter(employeur=["",""],
                            debut=["2020-06-01","2015-08-15"],
                            fin=["2021-12-31","2020-05-31"])
        champs = pdf.get_fields()
        self.assertEqual(champs["employeur_1"]["/V"],"Période 1")
        self.assertEqual(champs["employeur_2"]["/V"],"Période 2")
        widgets = [a.get_object() for a in pdf.pages[0]["/Annots"]
                   if a.get_object().get("/Subtype") == "/Widget"]
        ordre = [str(w.get("/T")) for w in widgets]
        self.assertLess(ordre.index("employeur_2"),ordre.index("employeur_1"))

    def test_avertissement_dans_la_marge(self):
        from reportlab.platypus import Paragraph
        from reportlab.lib.pagesizes import A4
        from xml.sax.saxutils import escape
        from app.export_pdf import MARGIN, MARGE_BASSE, para, WARNING
        from app.terminologie import AVERTISSEMENT
        p = Paragraph("<b>Avertissement :</b> " + escape(AVERTISSEMENT),
                      para("",8,color=WARNING).style)
        _, hauteur = p.wrap(A4[0]-2*MARGIN-10,MARGE_BASSE)
        self.assertLessEqual(23+hauteur+10,MARGE_BASSE)

    def test_longue_fiche(self):
        # 84 périodes distinctes d'un mois, pour forcer la pagination.
        dates = [f"{2010+i//12:04d}-{i%12+1:02d}-01" for i in range(85)]
        noms = [""]*84
        pdf = self.exporter(employeur=noms,debut=dates[:-1],fin=dates[1:])
        self.assertGreater(len(pdf.pages),2)
        texts = [p.extract_text() for p in pdf.pages]
        from app.terminologie import AVERTISSEMENT
        self.assertTrue(all(AVERTISSEMENT in " ".join(t.split()) for t in texts))
        self.assertIn("Conditions et hypothèses",texts[-1])
        self.assertTrue(all("Conditions et hypothèses" not in t for t in texts[:-1]))
        fiche = "\n".join(texts[:-1])
        for i in range(1,85):
            self.assertEqual(pdf.get_fields()[f"employeur_{i}"]["/V"],f"Période {i}")
        self.assertIn("13/10",fiche)

    def test_validation_et_bouton(self):
        r = self.client.post("/imprimer",data={**self.donnees,"reduction":"13"})
        self.assertEqual(r.status_code,422)
        self.assertIn("Calcul impossible",r.text)
        r = self.client.post("/calculer",data=self.donnees)
        self.assertEqual(r.status_code,200)
        self.assertIn('formaction="/imprimer"',r.text)
        self.assertIn(">Exporter vers PDF</button>",r.text)
        self.assertNotIn(">Imprimer</button>",r.text)

    def test_texte_echappe(self):
        r = self.client.post("/imprimer",data={**self.donnees,"nom":"A <b> & B"})
        self.assertEqual(r.status_code,422)
        self.assertNotIn("A <b> & B",r.text)

    def test_champ_nom_modifiable(self):
        for statut, sg in (("FONCTIONNAIRE", "B1_ADMIN"), ("EMPLOYE", "E_B1_ADMIN")):
            for nom in ("",):
                with self.subTest(statut=statut, nom=nom):
                    pdf = self.exporter(statut=statut, sous_groupe_id=sg, nom=nom)
                    champs = pdf.get_fields()
                    self.assertEqual(set(champs), {"nom","employeur_1","employeur_2"})
                    self.assertEqual(champs["nom"]["/FT"], "/Tx")
                    self.assertEqual(champs["nom"]["/V"], nom)
                    self.assertFalse(int(champs["nom"].get("/Ff",0)) & 1)
                    widgets = [a.get_object() for a in pdf.pages[0]["/Annots"]
                               if a.get_object().get("/Subtype") == "/Widget"]
                    self.assertEqual(len(widgets), 3)
                    widget = next(w for w in widgets if w.get("/T")=="nom")
                    self.assertTrue(int(widget["/F"]) & 4)
                    self.assertIn("/N",widget["/AP"])
                    self.assertTrue(all(not any(a.get_object().get("/Subtype") == "/Widget"
                                                for a in page.get("/Annots", []))
                                        for page in pdf.pages[1:]))
                    if nom:
                        self.assertNotIn(nom, " ".join(p.extract_text() for p in pdf.pages))
                    writer = PdfWriter(clone_from=pdf)
                    writer.update_page_form_field_values(writer.pages[0],
                                                         {"nom":"Jean Exemple"},
                                                         auto_regenerate=False)
                    buffer = BytesIO()
                    writer.write(buffer)
                    relu = PdfReader(BytesIO(buffer.getvalue()))
                    self.assertEqual(relu.get_fields()["nom"]["/V"], "Jean Exemple")
                    self.assertEqual(len(relu.pages),len(pdf.pages))
                    self.assertEqual(relu.pages[0].extract_text(),pdf.pages[0].extract_text())
