"""Tests des limites de ressources, y compris les annulations ASGI."""
import asyncio
import os
import unittest
from threading import Event
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.ressources import Budget, GardeRessources
from app import main


DONNEES = dict(nom="Cas fictif", naissance="1990-06-15",
               nomination_provisoire="2023-01-01", groupe="B1",
               sous_groupe_id="B1_ADMIN", duree_service="24", reduction="0")
PRIVE = {"CARRIERES_MODE":"private", "CARRIERES_USER":"test",
         "CARRIERES_PASSWORD":"mot-de-passe-fictif"}
AUTH = ("test", "mot-de-passe-fictif")


class BudgetTests(unittest.TestCase):
    def test_recharge(self):
        temps = [100.0]
        b = Budget(30, 2, lambda: temps[0])
        self.assertEqual([b.accepter() for _ in range(3)], [0,0,2])
        temps[0] += 1
        self.assertEqual(b.accepter(),1)
        temps[0] += 1
        self.assertEqual(b.accepter(),0)
        self.assertEqual(b.accepter(),2)
        temps[0] += 1000
        self.assertEqual([b.accepter() for _ in range(3)], [0,0,2])

    def test_budget_global_independant_des_entetes(self):
        garde = GardeRessources()
        garde.requetes = Budget(60, 2, lambda: 1.0)
        try:
            with patch.dict(os.environ,PRIVE,clear=True), patch.object(main,"garde",garde):
                client = TestClient(app)
                for route in ("/calculer","/exporter"):
                    self.assertEqual(client.post(route,auth=AUTH,json={}).status_code,415)
                r=client.post("/imprimer",auth=AUTH,data=DONNEES,
                              headers={"X-Forwarded-For":"203.0.113.1","X-Real-IP":"203.0.113.2"})
                self.assertEqual(r.status_code,429)
                self.assertEqual(r.headers["retry-after"],"1")
                self.assertEqual(r.headers["cache-control"],"no-store")
                self.assertEqual(client.get("/health").status_code,200)
                self.assertEqual(client.get("/",auth=AUTH).status_code,200)
        finally:
            garde.executeur.shutdown()

    def test_echecs_auth_budget_separe(self):
        garde = GardeRessources()
        temps = [1.0]
        garde.echecs_auth = Budget(20,2,lambda: temps[0])
        try:
            with patch.dict(os.environ,PRIVE,clear=True), patch.object(main,"garde",garde):
                client=TestClient(app)
                self.assertEqual(client.get("/").status_code,401)
                self.assertEqual(client.get("/",auth=("test","incorrect")).status_code,401)
                r=client.get("/",auth=("test","incorrect"))
                self.assertEqual(r.status_code,429)
                self.assertEqual(r.headers["retry-after"],"3")
                self.assertEqual(client.get("/",auth=AUTH).status_code,429)
                self.assertEqual(client.get("/health").status_code,200)
                temps[0] += 3
                self.assertEqual(client.get("/",auth=AUTH).status_code,200)
        finally:
            garde.executeur.shutdown()


class ConcurrenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_calcul_et_exports_partagent_un_creneau(self):
        garde=GardeRessources()
        entree=Event()
        sortie=Event()
        original=main.traiter_formulaire

        def lent(*args):
            entree.set()
            if not sortie.wait(5):
                raise RuntimeError("Délai de test")
            return original(*args)

        try:
            with patch.dict(os.environ,{},clear=True), patch.object(main,"garde",garde), patch.object(main,"traiter_formulaire",lent):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as c:
                    premier=asyncio.create_task(c.post("/calculer",data=DONNEES))
                    try:
                        self.assertTrue(await asyncio.to_thread(entree.wait,2))
                        for route in ("/calculer","/imprimer","/exporter"):
                            r=await asyncio.wait_for(c.post(route,data=DONNEES),2)
                            self.assertEqual(r.status_code,503)
                            self.assertEqual(r.headers["retry-after"],"2")
                        self.assertEqual((await asyncio.wait_for(c.get("/health"),2)).status_code,200)
                    finally:
                        sortie.set()
                        r=await premier
                    self.assertEqual(r.status_code,200)
                    self.assertEqual((await c.post("/exporter",data=DONNEES)).status_code,200)
        finally:
            sortie.set()
            garde.executeur.shutdown()

    async def test_annulation_ne_libere_pas_thread_actif(self):
        garde=GardeRessources()
        entree=Event()
        sortie=Event()

        def lent():
            entree.set()
            sortie.wait(5)
            return "OK"

        try:
            t=asyncio.create_task(garde.executer(lent))
            self.assertTrue(await asyncio.to_thread(entree.wait,2))
            t.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await t
            self.assertIsNone(await garde.executer(lambda:"autre"))
        finally:
            sortie.set()
            garde.executeur.shutdown()
        with garde.place(garde.travaux) as disponible:
            self.assertTrue(disponible)

    async def test_reception_lente_et_reprise(self):
        garde=GardeRessources()
        async def lent():
            yield b"nom="
            await asyncio.sleep(1)
            yield b"Cas+fictif"
        try:
            with patch.dict(os.environ,{},clear=True), patch.object(main,"garde",garde), patch("app.securite.DELAI_LECTURE",0.05):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as c:
                    r=await c.post("/calculer",content=lent(),headers={"Content-Type":"application/x-www-form-urlencoded"})
                    self.assertEqual(r.status_code,408)
                    self.assertEqual((await c.post("/calculer",data=DONNEES)).status_code,200)
                    for _ in range(4):
                        self.assertTrue(garde.lectures.acquire(blocking=False))
                    try:
                        r=await c.post("/imprimer",data=DONNEES)
                        self.assertEqual(r.status_code,503)
                    finally:
                        for _ in range(4):
                            garde.lectures.release()
                    self.assertEqual((await c.post("/imprimer",data=DONNEES)).status_code,200)
        finally:
            garde.executeur.shutdown()
