"""Le chemin public est testé par substitution du verrou, jamais par activation réelle."""
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main, publication
from app.ressources import Budget, GardeRessources
from app.proxy import QuotasClients

HOST = "beta.example.test"
ENV = dict(CARRIERES_MODE="public-beta", CARRIERES_PROXY="railway-edge",
           RAILWAY_PROJECT_ID="projet", RAILWAY_ENVIRONMENT_ID="env-beta",
           RAILWAY_SERVICE_ID="service-beta",
           CARRIERES_PUBLIC_ENVIRONMENT_ID="env-beta",
           CARRIERES_PUBLIC_SERVICE_ID="service-beta",
           CARRIERES_PUBLIC_HOST=HOST,
           CARRIERES_PRIVACY_CONTROLLER="Responsable fictif",
           CARRIERES_PRIVACY_EMAIL="contact@example.test",
           CARRIERES_PRIVACY_RECIPIENTS="Hébergement fictif",
           CARRIERES_PRIVACY_TRANSFERS="Garanties fictives",
           CARRIERES_PRIVACY_RETENTION="Journaux fictifs",
           CARRIERES_PRIVACY_RIGHTS_RETENTION="Durée fictive",
           CARRIERES_PRIVACY_DATE="2026-12-16",
           CARRIERES_PRIVACY_APPROVED="yes")
HEADERS = {"Origin":"https://" + HOST, "Sec-Fetch-Site":"same-origin",
           "X-Real-IP":"192.0.2.1"}
DONNEES = dict(nom="", statut="FONCTIONNAIRE", naissance="1990-06-15",
               nomination_provisoire="2023-01-01", groupe="B1",
               sous_groupe_id="B1_ADMIN", duree_service="24", reduction="0")


class PublicationTests(unittest.TestCase):
    def test_verrou_reel(self):
        self.assertIs(publication.PUBLICATION_AUTORISEE, False)
        with patch.dict(os.environ, dict(ENV, CARRIERES_PUBLICATION_AUTORISEE="true"), clear=True):
            c = TestClient(main.app, base_url="https://" + HOST)
            for route in ("/", "/health", "/confidentialite", "/conditions-utilisation", "/static/style.css"):
                self.assertEqual(c.get(route).status_code, 503)
            for route in ("/calculer", "/exporter", "/imprimer"):
                self.assertEqual(c.post(route, data=DONNEES, headers=HEADERS).status_code, 503)

    def test_configuration_incomplete(self):
        with patch.object(publication, "PUBLICATION_AUTORISEE", True):
            for cle, valeur in (
                ("CARRIERES_PROXY","off"), ("CARRIERES_PUBLIC_HOST",""),
                ("CARRIERES_PUBLIC_HOST","https://beta.example.test"),
                ("CARRIERES_PUBLIC_HOST","beta.example.test/path"),
                ("RAILWAY_PROJECT_ID",""), ("RAILWAY_ENVIRONMENT_ID",""),
                ("RAILWAY_SERVICE_ID",""), ("CARRIERES_PUBLIC_ENVIRONMENT_ID","autre"),
                ("CARRIERES_PUBLIC_SERVICE_ID","autre"), ("CARRIERES_USER","heritage"),
                ("CARRIERES_PASSWORD","heritage"), ("CARRIERES_MODE","public"),
                ("CARRIERES_PRIVACY_APPROVED","no"), ("CARRIERES_PRIVACY_EMAIL",""),
                ("CARRIERES_PRIVACY_CONTROLLER",""), ("CARRIERES_PRIVACY_TRANSFERS",""),
                ("CARRIERES_PRIVACY_RETENTION",""), ("CARRIERES_PRIVACY_DATE","2026-02-31"),
            ):
                with self.subTest(cle=cle, valeur=valeur), patch.dict(os.environ, dict(ENV, **{cle:valeur}), clear=True):
                    self.assertFalse(publication.configuration_publique_valide())
                    self.assertEqual(TestClient(main.app).get("/").status_code,503)

    def test_beta_simulee_origine_et_quota(self):
        garde = GardeRessources()
        garde.requetes = Budget(60,12,lambda:0.)
        q = QuotasClients(12,6,horloge=lambda:0.)
        try:
            with patch.dict(os.environ, ENV, clear=True), patch.object(publication,"PUBLICATION_AUTORISEE",True), patch.object(main,"garde",garde), patch.object(main,"quotas_clients",q):
                c = TestClient(main.app,base_url="https://" + HOST)
                self.assertEqual(c.get("/").status_code,200)
                self.assertEqual(c.get("/static/style.css").status_code,200)
                notice = c.get("/confidentialite")
                self.assertEqual(notice.status_code,200)
                self.assertIn("Responsable fictif",notice.text)
                self.assertIn("contact@example.test",notice.text)
                self.assertNotIn("Aperçu privé",notice.text)
                self.assertIn("Bêta publique",c.get("/conditions-utilisation").text)
                self.assertEqual(c.get("/",headers={"Host":"autre.example.test"}).status_code,403)
                self.assertEqual(c.get("/health",headers={"Host":"healthcheck.railway.app"}).status_code,200)
                for h in (
                    {"Origin":"https://autre.example.test","Sec-Fetch-Site":"same-origin"},
                    dict(HEADERS, **{"Sec-Fetch-Site":"cross-site"}),
                    {"Origin":"null"}, {}, {"Origin":"http://" + HOST},
                    dict(HEADERS,Host="autre.example.test"),
                ):
                    self.assertEqual(c.post("/calculer",data=DONNEES,headers=h).status_code,403)
                self.assertEqual(c.post("/calculer",data=DONNEES,headers={"Origin":"https://" + HOST}).status_code,400)
                for route, signature in (("/calculer", b'id="table-carriere"'), ("/imprimer", b"%PDF-"), ("/exporter", b"PK\x03\x04")):
                    r=c.post(route,data=DONNEES,headers=HEADERS)
                    self.assertEqual(r.status_code,200)
                    self.assertIn(signature,r.content)
                    self.assertEqual(r.headers["cache-control"],"no-store")
                    self.assertEqual(r.headers["x-robots-tag"],"noindex, nofollow")
                h=dict(HEADERS,Origin="null")
                self.assertEqual(c.post("/calculer",json={},headers=h).status_code,415)
                for _ in range(2):
                    self.assertEqual(c.post("/calculer",json={},headers=HEADERS).status_code,415)
                r=c.post("/calculer",json={},headers=HEADERS)
                self.assertEqual(r.status_code,429)
                self.assertEqual(r.headers["retry-after"],"5")
        finally:
            garde.executeur.shutdown()

    def test_apercu_prive_et_configuration_notice(self):
        env = dict(ENV, CARRIERES_MODE="private", CARRIERES_PROXY="off",
                   CARRIERES_USER="test", CARRIERES_PASSWORD="fictif",
                   CARRIERES_PRIVACY_APPROVED="no")
        with patch.dict(os.environ,env,clear=True):
            c = TestClient(main.app)
            self.assertEqual(c.get("/confidentialite").status_code,401)
            auth = ("test","fictif")
            r=c.get("/confidentialite",auth=auth)
            self.assertIn("Information provisoire",r.text)
            self.assertNotIn("contact@example.test",r.text)
            os.environ["CARRIERES_PRIVACY_PREVIEW"]="yes"
            r=c.get("/confidentialite",auth=auth)
            self.assertEqual(r.status_code,200)
            self.assertIn("Aperçu privé",r.text)
            self.assertIn("contact@example.test",r.text)
            self.assertIn("Responsable fictif",r.text)
            self.assertEqual(r.headers["cache-control"],"no-store")
            self.assertFalse(publication.configuration_publique_valide())
            for valeur in ("invalid", "contact@example.test?subject=foo", "a\nb@example.test"):
                with patch.dict(os.environ,{"CARRIERES_PRIVACY_EMAIL":valeur}):
                    self.assertIn("Information provisoire",c.get("/confidentialite",auth=auth).text)
            with patch.dict(os.environ,{"CARRIERES_PRIVACY_CONTROLLER":"<script>alert(1)</script>"}):
                r=c.get("/confidentialite",auth=auth)
                self.assertIn("Information provisoire",r.text)
                self.assertNotIn("<script>alert(1)</script>",r.text)
