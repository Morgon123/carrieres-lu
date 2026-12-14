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
