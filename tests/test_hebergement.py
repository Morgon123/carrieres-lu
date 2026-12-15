import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app


class HebergementTests(unittest.TestCase):
    def test_local(self):
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.get("/health").status_code, 200)

    def test_railway_sans_identifiants(self):
        with patch.dict(os.environ, {"RAILWAY_PROJECT_ID": "fictif"}, clear=True):
            client = TestClient(app)
            self.assertEqual(client.get("/").status_code, 503)
            self.assertEqual(client.get("/health").status_code, 503)

    def test_protection(self):
        with patch.dict(os.environ, {"RAILWAY_PROJECT_ID": "fictif",
                        "CARRIERES_USER": "test", "CARRIERES_PASSWORD": "mot-de-passe-fictif"}, clear=True):
            client = TestClient(app)
            for url in ("/", "/static/style.css"):
                self.assertEqual(client.get(url).status_code, 401)
                self.assertEqual(client.get(url, auth=("test", "incorrect")).status_code, 401)
                self.assertEqual(client.get(url, auth=("test", "mot-de-passe-fictif")).status_code, 200)
            self.assertEqual(client.post("/calculer").status_code, 401)
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/", headers={"Authorization": "Basic !"}).status_code, 401)

    def test_modes_explicites_fermes(self):
        for env in (
            {"CARRIERES_MODE": "public"},
            {"CARRIERES_MODE": "inconnu"},
            {"CARRIERES_MODE": "local", "RAILWAY_PROJECT_ID": "fictif"},
            {"CARRIERES_MODE": "private"},
            {"CARRIERES_MODE": "public", "CARRIERES_USER": "test", "CARRIERES_PASSWORD": "test"},
        ):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                client = TestClient(app)
                self.assertEqual(client.get("/").status_code, 503)
                self.assertEqual(client.get("/health").status_code, 503)
                self.assertEqual(client.post("/calculer").status_code, 503)

    def test_entetes_securite(self):
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            for url in ("/", "/health", "/static/formulaire.js", "/inexistant"):
                r = client.get(url)
                self.assertEqual(r.headers["cache-control"], "no-store")
                self.assertEqual(r.headers["x-content-type-options"], "nosniff")
                self.assertEqual(r.headers["x-frame-options"], "DENY")
                self.assertIn("frame-ancestors 'none'", r.headers["content-security-policy"])
                self.assertIn("form-action 'self'", r.headers["content-security-policy"])
                self.assertIn("script-src 'self'", r.headers["content-security-policy"])
                self.assertNotIn("unsafe-inline", r.headers["content-security-policy"])
                self.assertEqual(r.headers["x-robots-tag"], "noindex, nofollow")

    def test_limites_requetes_toutes_routes(self):
        from app.securite import MAX_CORPS, MAX_PERIODES, MAX_CHAMPS
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            for route in ("/calculer", "/exporter", "/imprimer"):
                with self.subTest(route=route):
                    self.assertEqual(client.post(route, json={"nom":"fictif"}).status_code, 415)
                    self.assertEqual(client.post(route, files={"fichier":("test.txt",b"x")}).status_code, 415)
                    headers = {"Content-Type":"application/x-www-form-urlencoded"}
                    self.assertEqual(client.post(route, content=b"nom="+b"x"*MAX_CORPS, headers=headers).status_code, 413)
                    self.assertEqual(client.post(route, content=iter([b"nom=", b"x"*MAX_CORPS]), headers=headers).status_code, 413)
                    self.assertEqual(client.post(route, content=b"nom=%FF", headers=headers).status_code, 400)
                    self.assertEqual(client.post(route, data={"nom":"x"*201}).status_code, 422)
                    self.assertEqual(client.post(route, data={"employeur":["x"]*(MAX_PERIODES+1)}).status_code, 422)
                    self.assertEqual(client.post(route, content=b"x=1&"*(MAX_CHAMPS+1), headers=headers).status_code, 400)
