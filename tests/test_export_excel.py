from datetime import datetime
from io import BytesIO
import unittest

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app.main import app


class ExportExcelTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.donnees = dict(nom="Exercice B1", naissance="1990-07-26",
            nomination_provisoire="2022-01-01", groupe="B1", sous_groupe_id="B1_ADMIN",
            duree_service="24", reduction="0", employeur=["Privé","État"],
            debut=["2015-08-15","2020-06-01"], fin=["2020-05-31","2021-12-31"],
            examen="2039-11-19")

    def exporter(self, **kw):
        r = self.client.post("/exporter", data={**self.donnees, **kw})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(r.headers["content-disposition"], 'attachment; filename="Fiche_de_traitement.xlsx"')
        return load_workbook(BytesIO(r.content))

    def test_export_b1(self):
        wb = self.exporter()
        self.assertEqual(wb.sheetnames, ["Fiche de traitement", "Conditions"])
        ws = wb.active
        self.assertEqual(ws["B1"].value,"FICHE DE TRAITEMENT")
        self.assertEqual(ws["I3"].value,"Exercice B1")
        self.assertEqual(ws["S5"].value,datetime(2045,8,1))
        self.assertEqual(ws["I9"].value,datetime(2024,1,1))
        self.assertEqual(ws["B17"].value,"Service provisoire")
        self.assertEqual(ws["V18"].value,8)
        self.assertEqual(ws["W18"].value,4)
        self.assertEqual(ws["S20"].value,datetime(2015,9,1))
        self.assertEqual(ws["B22"].value,"Date")
        self.assertEqual(ws["M22"].value,"Primes")
        rows = [tuple(ws.cell(i,j).value for j in (2,5,6,10,13,15))
                for i in range(23,ws.max_row+1) if ws.cell(i,5).value is not None]
        self.assertEqual(rows[0],(datetime(2015,9,1),"7/3",None,194,None,"Début fictif de la carrière"))
        self.assertIn((datetime(2045,8,1),"11/10",None,380,45,"55 ans"),rows)
        age_row = next(i for i in range(23,ws.max_row+1) if ws.cell(i,15).value == "55 ans")
        self.assertTrue(all(ws.cell(age_row,j).font.bold for j in (2,5,6,10,13,15)))
        self.assertFalse(ws.cell(24,5).font.bold)
        self.assertIn((datetime(2046,12,1),"12/9",None,425,45,"Promotion — Max."),rows)
        self.assertEqual(rows[-1],(None,"13/10",datetime(2051,12,1),470,None,"Max."))
        self.assertTrue(all(bool(x[0]) != bool(x[2]) for x in rows))
        self.assertEqual(str(ws.page_setup.paperSize),str(ws.PAPERSIZE_A4))
        self.assertEqual(ws.page_setup.fitToWidth,1)
        self.assertEqual(ws.page_setup.fitToHeight,0)
        self.assertEqual(wb["Conditions"]["D6"].value,datetime(2039,12,1))
        self.assertTrue(all(c.data_type!="f" for sheet in wb for row in sheet for c in row))

    def test_periodes_ordre_chronologique(self):
        ws = self.exporter(employeur=["État","Privé"],
                           debut=["2020-06-01","2015-08-15"],
                           fin=["2021-12-31","2020-05-31"]).active
        self.assertEqual([(ws.cell(i,2).value,ws.cell(i,9).value)
                          for i in range(15,18)],
                         [("Privé",datetime(2015,8,15)),
                          ("État",datetime(2020,6,1)),
                          ("Service provisoire",datetime(2022,1,1))])
        self.assertEqual((ws["V18"].value,ws["W18"].value),(8,4))

    def test_saisie_texte_et_periodes_variables(self):
        wb = self.exporter(nom="=1+1", employeur=[], debut=[], fin=[])
        ws = wb.active
        self.assertEqual(ws["I3"].value,"=1+1")
        self.assertEqual(ws["I3"].data_type,"s")
        self.assertEqual(ws["B15"].value,"Service provisoire")
        self.assertEqual(ws["V16"].value,2)
        self.assertEqual(ws["B20"].value,"Date")

    def test_validation_et_bouton(self):
        r = self.client.post("/exporter",data={**self.donnees,"reduction":"13"})
        self.assertEqual(r.status_code,422)
        self.assertIn("Calcul impossible",r.text)
        r = self.client.post("/calculer",data=self.donnees)
        self.assertEqual(r.status_code,200)
        self.assertIn('form="export-fiche"',r.text)
        self.assertIn('action="/exporter"',r.text)
