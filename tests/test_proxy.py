"""Tests du quota client ; les en-têtes sont simulés, pas un test de l'edge."""
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.datastructures import Headers
from app import main
from app.proxy import adresse_client, QuotasClients, configuration_proxy
from app.ressources import GardeRessources, Budget

ENV = dict(CARRIERES_MODE="private", CARRIERES_USER="test",
           CARRIERES_PASSWORD="fictif", RAILWAY_PROJECT_ID="test",
           RAILWAY_ENVIRONMENT_ID="test", CARRIERES_PROXY="railway-edge")
AUTH = ("test", "fictif")


class ProxyTests(unittest.TestCase):
    def test_activation_explicite(self):
        for env, mode, attendu in [
            ({}, "local", "off"),
            (ENV, "private", "railway-edge"),
            (ENV, "local", "invalide"),
            (dict(ENV, RAILWAY_ENVIRONMENT_ID=""), "private", "invalide"),
            (dict(ENV, CARRIERES_PROXY="inconnu"), "private", "invalide"),
        ]:
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(configuration_proxy(mode), attendu)

    def test_adresses(self):
        def adresse(val):
            return adresse_client(Headers({"X-Real-IP": val}))
        self.assertEqual(adresse("192.0.2.1"), adresse("::ffff:192.0.2.1"))
        self.assertEqual(adresse("2001:db8:1:2::1"), adresse("2001:db8:1:2::2"))
        self.assertNotEqual(adresse("2001:db8:1:2::1"), adresse("2001:db8:1:3::1"))
        for valeur in ("", "192.0.2.1, 192.0.2.2", "192.0.2.1:80", "fe80::1%eth0"):
            with self.subTest(valeur=valeur), self.assertRaises(ValueError):
                adresse(valeur)
        with self.assertRaises(ValueError):
            adresse_client(Headers(raw=[(b"x-real-ip", b"192.0.2.1"), (b"x-real-ip", b"192.0.2.2")]))
        with self.assertRaises(ValueError):
            adresse_client(Headers({"X-Forwarded-For": "192.0.2.1"}))

    def test_table_bornee_et_expiration(self):
        temps = [0.]
        q = QuotasClients(12, 2, maximum=2, ttl=300, horloge=lambda: temps[0])
        self.assertEqual([q.accepter(b"a") for _ in range(3)], [0, 0, 5])
        self.assertEqual(q.accepter(b"b"), 0)
        self.assertEqual(q.accepter(b"c"), 5)
        self.assertEqual(len(q.entrees), 2)
        self.assertNotIn(b"a", q.entrees)
        temps[0] += 5
        self.assertEqual(q.accepter(b"a"), 0)
        temps[0] += 300
        self.assertEqual(q.accepter(b"c"), 0)
        self.assertEqual(len(q.entrees), 1)

    def test_routes_quota_et_limite_globale(self):
        garde = GardeRessources()
        garde.requetes = Budget(60, 3, lambda: 0.)
        q = QuotasClients(12, 2, horloge=lambda: 0.)
        try:
            with patch.dict(os.environ, ENV, clear=True), patch.object(main, "garde", garde), patch.object(main, "quotas_clients", q):
                c = TestClient(main.app)
                self.assertEqual(c.get("/health").status_code, 200)
                self.assertEqual(c.post("/calculer", json={}, auth=AUTH).status_code, 400)
                self.assertEqual(c.post("/calculer", json={}, headers={"X-Real-IP":"192.0.2.1"}).status_code, 401)
                for route in ("/calculer", "/exporter"):
                    self.assertEqual(c.post(route, json={}, auth=AUTH, headers={"X-Real-IP":"192.0.2.1"}).status_code, 415)
                r = c.post("/imprimer", json={}, auth=AUTH, headers={"X-Real-IP":"192.0.2.1", "X-Forwarded-For":"192.0.2.9"})
                self.assertEqual(r.status_code, 429)
                self.assertEqual(r.headers["retry-after"], "5")
                self.assertEqual(r.headers["cache-control"], "no-store")
                self.assertEqual(c.post("/imprimer", json={}, auth=AUTH, headers={"X-Real-IP":"192.0.2.2"}).status_code, 415)
                self.assertEqual(c.post("/imprimer", json={}, auth=AUTH, headers={"X-Real-IP":"192.0.2.3"}).status_code, 429)
        finally:
            garde.executeur.shutdown()

    def test_configuration_invalide_fermee(self):
        with patch.dict(os.environ, dict(ENV, RAILWAY_ENVIRONMENT_ID=""), clear=True):
            c = TestClient(main.app)
            self.assertEqual(c.get("/", auth=AUTH).status_code, 503)
            self.assertEqual(c.get("/health").status_code, 503)
