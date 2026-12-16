"""Non-régression : minimisation des données et exports sans persistance."""
from io import BytesIO
import re
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from app.main import app


class ConfidentialiteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.donnees = dict(nom="", naissance="1990-07-26",
            nomination_provisoire="2022-01-01", groupe="B1", sous_groupe_id="B1_ADMIN",
            duree_service="24", reduction="0", employeur=["",""],
            debut=["2015-08-15","2020-06-01"], fin=["2020-05-31","2021-12-31"])

    def test_identifiants_facultatifs(self):
        for statut, sg in (("FONCTIONNAIRE", "B1_ADMIN"), ("EMPLOYE", "E_B1_ADMIN")):
            with self.subTest(statut=statut):
                base = dict(self.donnees, statut=statut, sous_groupe_id=sg)
                anonyme = {k:v for k,v in base.items() if k not in ("nom","employeur")}
                avant = self.client.post("/calculer", data=base)
                apres = self.client.post("/calculer", data=anonyme)
                self.assertEqual(avant.status_code, 200)
                self.assertEqual(apres.status_code, 200)
                self.assertIn("Simulation sans nom", apres.text)
                self.assertIn("Période 1", apres.text)
                self.assertIn("Période 2", apres.text)
                def tableau(r):
                    return r.text.split('id="table-carriere"', 1)[1].split("</table>", 1)[0]
                self.assertEqual(tableau(avant), tableau(apres))
                pdf = self.client.post("/imprimer", data=anonyme)
                self.assertEqual(pdf.status_code, 200)
                self.assertTrue(pdf.content.startswith(b"%PDF-"))
                self.assertEqual(PdfReader(BytesIO(pdf.content)).get_fields()["nom"]["/V"], "")
                xlsx = self.client.post("/exporter", data=anonyme)
                self.assertEqual(xlsx.status_code, 200)
                wb = load_workbook(BytesIO(xlsx.content))
                valeurs = [c.value for row in wb.active for c in row]
                for label in ("Simulation sans nom", "Période 1", "Période 2"):
                    self.assertIn(label, valeurs)
                wb.close()

    def test_nom_omis_et_dates_obligatoires(self):
        data = dict(self.donnees, employeur=["", ""])
        del data["nom"]
        self.assertEqual(self.client.post("/calculer", data=data).status_code, 200)
        data["naissance"] = ""
        self.assertEqual(self.client.post("/calculer", data=data).status_code, 422)
        data["naissance"] = "1990-07-26"
        data["debut"] = ["", "2020-06-01"]
        self.assertEqual(self.client.post("/exporter", data=data).status_code, 422)

    def test_notice(self):
        r = self.client.get("/confidentialite")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertIn("Information provisoire", r.text)
        self.assertIn("CNPD", r.text)
        self.assertIn('href="/confidentialite"', self.client.get("/").text)

    def test_conditions_utilisation(self):
        r = self.client.get("/conditions-utilisation")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        for texte in ("projet privé et indépendant", "1er août 2026",
                      "ne constitue pas un outil officiel", "dossiers réels",
                      "ne peuvent être écartées", "identification indirecte"):
            self.assertIn(texte, r.text)
        self.assertIn('href="/confidentialite"', r.text)
        for route in ("/", "/confidentialite"):
            self.assertIn('href="/conditions-utilisation"', self.client.get(route).text)
        import os
        with patch.dict(os.environ, {"CARRIERES_MODE":"private", "CARRIERES_USER":"test",
                                     "CARRIERES_PASSWORD":"fictif"}, clear=True):
            self.assertEqual(self.client.get("/conditions-utilisation").status_code,401)
            self.assertEqual(self.client.get("/conditions-utilisation",auth=("test","fictif")).status_code,200)

    def test_excel_sans_fichier_temporaire(self):
        with patch("openpyxl.worksheet._writer.create_temporary_file",
                   side_effect=AssertionError("Fichier temporaire interdit")) as temporaire:
            r = self.client.post("/exporter", data=self.donnees)
            self.assertEqual(r.status_code, 200)
            temporaire.assert_not_called()
        wb = load_workbook(BytesIO(r.content))
        self.assertIn("Conditions", wb.sheetnames)
        liens = [c.hyperlink.target for row in wb["Conditions"] for c in row if c.hyperlink]
        self.assertTrue(liens)
        self.assertTrue(all(url.startswith("https://") for url in liens))
        wb.close()

    def test_erreur_interne_sans_donnees_personnelles(self):
        marqueur = "DONNEE_FICTIVE_CONFIDENTIELLE_987"
        with patch("app.main.exporter_fiche", side_effect=RuntimeError(marqueur)):
            with self.assertLogs("uvicorn.error", level="ERROR") as journal:
                r = self.client.post("/exporter", data=self.donnees)
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.headers["cache-control"], "no-store")
        incident = re.search(r"Référence : ([a-f0-9]{12})", r.text)
        self.assertIsNotNone(incident)
        self.assertIn(incident.group(1), " ".join(journal.output))
        self.assertNotIn(marqueur, r.text + " ".join(journal.output))
        self.assertNotIn("Traceback", " ".join(journal.output))
        self.assertEqual(self.client.post("/exporter", data=self.donnees).status_code, 200)

    def test_refus_identifiants_directs(self):
        for route in ("/calculer","/imprimer","/exporter"):
            for valeurs in ({"nom":"MARQUEUR-NOM"},{"employeur":["MARQUEUR-EMPLOYEUR",""]}):
                with self.subTest(route=route,valeurs=valeurs):
                    r = self.client.post(route,data={**self.donnees,**valeurs})
                    self.assertEqual(r.status_code,422)
                    self.assertNotIn("MARQUEUR-",r.text)
