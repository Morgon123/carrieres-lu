"""Les refus de traitement ne reflètent ni ne conservent le dossier."""
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main
from app.ressources import Budget, GardeRessources


class RefusTests(unittest.TestCase):
    def test_saturation_html_et_texte(self):
        garde = GardeRessources()
        garde.requetes = Budget(60, 1, lambda: 0.)
        env = dict(CARRIERES_MODE="private", CARRIERES_USER="test", CARRIERES_PASSWORD="fictif")
        try:
            with patch.dict(os.environ, env, clear=True), patch.object(main, "garde", garde):
                c = TestClient(main.app)
                auth = ("test", "fictif")
                self.assertEqual(c.post("/calculer", json={}, auth=auth).status_code, 415)
                r = c.post("/calculer", data={"nom":"MARQUEUR-PRIVE"}, auth=auth,
                           headers={"Accept":"text/html,application/xhtml+xml"})
                self.assertEqual(r.status_code, 429)
                self.assertIn("text/html", r.headers["content-type"])
                self.assertEqual(r.headers["retry-after"], "1")
                self.assertEqual(r.headers["cache-control"], "no-store")
                self.assertIn("Précédent", r.text)
                self.assertNotIn("MARQUEUR-PRIVE", r.text)
                self.assertNotIn("<script", r.text)
                r = c.post("/imprimer", json={}, auth=auth)
                self.assertEqual(r.status_code, 429)
                self.assertIn("text/plain", r.headers["content-type"])
        finally:
            garde.executeur.shutdown()

    def test_service_occupe_et_format_html(self):
        garde = GardeRessources()
        try:
            with patch.dict(os.environ, {}, clear=True), patch.object(main, "garde", garde):
                c = TestClient(main.app)
                h = {"Accept":"text/html"}
                r = c.post("/calculer", json={"nom":"MARQUEUR-PRIVE"}, headers=h)
                self.assertEqual(r.status_code, 415)
                self.assertNotIn("MARQUEUR-PRIVE", r.text)
                with garde.place(garde.travaux):
                    r = c.post("/imprimer", data={"nom":"MARQUEUR-PRIVE"}, headers=h)
                    self.assertEqual(r.status_code, 503)
                    self.assertEqual(r.headers["retry-after"], "2")
                    self.assertIn("Service momentanément occupé", r.text)
                    self.assertNotIn("MARQUEUR-PRIVE", r.text)
        finally:
            garde.executeur.shutdown()
