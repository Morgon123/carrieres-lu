"""Vérification des frontières de saisie et des exports hostiles."""
from io import BytesIO
import os
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from app import main
from app.ressources import GardeRessources

BASE = dict(nom="Cas fictif", statut="FONCTIONNAIRE", naissance="1990-06-15",
            nomination_provisoire="2023-01-01", groupe="B1", sous_groupe_id="B1_ADMIN",
            duree_service="24", reduction="0", employeur="Employeur fictif",
            debut="2015-01-01", fin="2019-12-31")
ROUTES = ("/calculer", "/exporter", "/imprimer")


class RevueSecuriteTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.garde = GardeRessources()
        self.addCleanup(self.garde.executeur.shutdown)
        p = patch.object(main, "garde", self.garde)
        p.start()
        self.addCleanup(p.stop)
        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)

    def test_formulaires_non_ambigus(self):
        entetes = {"Content-Type": "application/x-www-form-urlencoded"}
        base = urlencode(BASE)
        for route in ROUTES:
            for suffixe, statut in (("&nom=autre",400), ("&champ_inconnu=1",400),
                                     ("&champ_incomplet=%QZ",400), ("&champ_incomplet=%",400)):
                with self.subTest(route=route, suffixe=suffixe):
                    r = self.client.post(route, content=base+suffixe, headers=entetes)
                    self.assertEqual(r.status_code,statut)
                    self.assertEqual(r.headers["cache-control"],"no-store")
            for valeur in ("Nom\x00test", "Nom\x0btest", "Nom\x1btest", "Nom\ufffe", "Nom\uffff"):
                with self.subTest(route=route, valeur=repr(valeur)):
                    self.assertEqual(self.client.post(route,data=dict(BASE,nom=valeur)).status_code,422)

    def test_origine_privee_et_locale(self):
        for env, url, auth in (
            ({}, "http://testserver", None),
            (dict(CARRIERES_MODE="private", CARRIERES_USER="test", CARRIERES_PASSWORD="fictif",
                  RAILWAY_PROJECT_ID="test"), "http://dev.example.test", ("test","fictif")),
        ):
            with self.subTest(env=env), patch.dict(os.environ,env,clear=True):
                c=TestClient(main.app,base_url=url)
                for entetes in (
                    {"Origin":"https://autre.example.test"},
                    {"Sec-Fetch-Site":"cross-site"},
                    {"Sec-Fetch-Site":"same-site"},
                    {"Origin":"null"},
                    {"Origin":"https://autre.example.test","Sec-Fetch-Site":"same-origin"},
                ):
                    self.assertEqual(c.post("/calculer",data=BASE,headers=entetes,auth=auth).status_code,403)
                attendu="https://dev.example.test" if auth else url
                for entetes in ({}, {"Origin":attendu}, {"Origin":"null","Sec-Fetch-Site":"same-origin"}):
                    self.assertEqual(c.post("/calculer",data=BASE,headers=entetes,auth=auth).status_code,200)
                c.close()

    def test_html_et_pdf_donnees_litterales(self):
        marqueur = '<img src="https://example.test/image" onerror="alert(1)">'
        nom = 'Nom <script>test</script>'
        donnees = dict(BASE,nom=nom,employeur=marqueur)
        r=self.client.post("/calculer",data=donnees)
        self.assertEqual(r.status_code,200)
        self.assertNotIn(marqueur,r.text)
        self.assertNotIn("<script>test</script>",r.text)
        self.assertIn("&lt;script&gt;test&lt;/script&gt;",r.text)
        r=self.client.post("/imprimer",data=donnees)
        self.assertEqual(r.status_code,200)
        pdf=PdfReader(BytesIO(r.content))
        self.assertEqual(pdf.get_fields()["nom"]["/V"],nom)
        self.assertNotIn("/OpenAction",pdf.trailer["/Root"])
        for page in pdf.pages:
            for ref in page.get("/Annots",[]):
                a=ref.get_object().get("/A")
                if a:
                    self.assertNotIn(str(a.get("/S")),("/JavaScript","/Launch"))
                    self.assertNotIn("example.test",str(a))

    def test_excel_formules_non_executees(self):
        for valeur in ('=1+1','+1+1','-1+1','@SUM(1,2)'):
            with self.subTest(valeur=valeur):
                r=self.client.post("/exporter",data=dict(BASE,nom=valeur,employeur=valeur))
                self.assertEqual(r.status_code,200)
                wb=load_workbook(BytesIO(r.content),data_only=False)
                cellules=[c for row in wb.active for c in row if c.value==valeur]
                self.assertGreaterEqual(len(cellules),2)
                self.assertTrue(all(c.data_type=="s" for c in cellules))
                self.assertFalse(any(c.data_type=="f" for ws in wb for row in ws for c in row))
                wb.close()

    def test_dates_extremes_et_reprise(self):
        for route in ROUTES:
            for valeurs in (dict(naissance="0001-01-01",nomination_provisoire="9999-12-01",
                                employeur=""), dict(examen="9999-12-31")):
                donnees=dict(BASE,**valeurs)
                r=self.client.post(route,data=donnees)
                self.assertIn(r.status_code,(200,422))
            self.assertEqual(self.client.post(route,data=BASE).status_code,200)

    def test_authentification_ambigue(self):
        env = dict(CARRIERES_MODE="private", CARRIERES_USER="test", CARRIERES_PASSWORD="fictif")
        with patch.dict(os.environ,env,clear=True):
            for headers in ([("Authorization","Basic dGVzdDpmaWN0aWY="),
                             ("Authorization","Basic dGVzdDpmaWN0aWY=")],
                            {"Authorization":"Basic " + "A"*4096}):
                self.assertEqual(self.client.get("/",headers=headers).status_code,401)
            self.assertEqual(self.client.get("/",auth=("test","fictif")).status_code,200)
