from html.parser import HTMLParser
import unittest

from fastapi.testclient import TestClient
from app.main import app


class Tableau(HTMLParser):
    def __init__(self, ident):
        super().__init__()
        self.ident = ident
        self.actif = False
        self.row = None
        self.cell = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "table" and dict(attrs).get("id") == self.ident:
            self.actif = True
        if not self.actif:
            return
        if tag == "tr":
            self.row = []
        if tag == "td":
            self.cell = []

    def handle_data(self, data):
        if self.actif and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if not self.actif:
            return
        if tag == "td" and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        if tag == "tr" and self.row:
            self.rows.append(self.row)
        if tag == "table":
            self.actif = False


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def formulaire(self, **kw):
        base = dict(nom="Exercice B1", naissance="1990-07-26",
                    nomination_provisoire="2022-01-01", groupe="B1",
                    sous_groupe_id="B1_ADMIN", duree_service="24", reduction="0",
                    employeur=["Privé", "État"], debut=["2015-08-15", "2020-06-01"],
                    fin=["2020-05-31", "2021-12-31"])
        base.update(kw)
        return base

    def soumettre(self, **kw):
        return self.client.post("/calculer", data=self.formulaire(**kw))

    def lignes(self, response, ident):
        parser = Tableau(ident)
        parser.feed(response.text)
        return parser.rows

    def test_accueil(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn('name="nom"', r.text)
        self.assertIn("C2bis_TRANSPORT", r.text)
        self.assertIn("Service provisoire", r.text)
        self.assertNotIn('id="resultats"', r.text)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/static/formulaire.js").status_code, 200)
        self.assertEqual(self.client.get("/static/style.css").status_code, 200)

    def test_trois_cas_b1(self):
        for examen, date_grade9, fin in [
            ("", "01/01/2030", "01/01/2046"),
            ("2031-03-12", "01/04/2031", "01/01/2046"),
            ("2039-11-19", "01/12/2039", "01/12/2051"),
        ]:
            with self.subTest(examen=examen):
                r = self.soumettre(examen=examen)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.headers["cache-control"], "no-store")
                self.assertIn("8 a. 4 m.", r.text)
                self.assertIn("01/09/2015", r.text)
                rows = self.lignes(r, "table-carriere")
                self.assertEqual(rows[:6], [
                    ["01/09/2015", "7/3", "", "194", "Début fictif de la carrière"],
                    ["", "7/4", "01/09/2016", "203", ""],
                    ["", "7/5", "01/09/2018", "212", ""],
                    ["", "7/6", "01/09/2020", "221", ""],
                    ["", "7/7", "01/09/2022", "230", ""],
                    ["01/01/2024", "7/7", "", "230", "Nomination définitive"],
                ])
                self.assertNotIn('id="table-computation"', r.text)
                self.assertTrue(all(bool(x[0]) != bool(x[2]) for x in rows))
                self.assertFalse(any("Nomination provisoire" in x[4] for x in rows))
                self.assertFalse(any("01/01/2022" in (x[0], x[2]) for x in rows))
                self.assertTrue(any(x[0] == date_grade9 and x[1].startswith("9/") for x in rows))
                self.assertEqual(rows[-1][:4], ["", "13/10", fin, "470"])
                self.assertEqual(len(self.lignes(r, "table-bonification")), 3)

    def test_validation(self):
        for kw in [
            {"nomination_provisoire": "2022-01-02"},
            {"reduction": "13"},
            {"reduction": "1.5"},
            {"duree_service": "25"},
            {"sous_groupe_id": "A1_ADMIN"},
            {"fin": ["2020-06-02", "2021-12-31"]},
            {"fin": ["2020-05-31", "2022-01-02"]},
            {"fin": ["2020-05-31"]},
            {"examen": "2030-01-01", "examen_non_reussi": "1"},
        ]:
            with self.subTest(kw=kw):
                r = self.soumettre(**kw)
                self.assertEqual(r.status_code, 422)
                self.assertIn("Calcul impossible", r.text)
                self.assertNotIn('id="resultats"', r.text)
                self.assertIn("Exercice B1", r.text)

    def test_transport(self):
        r = self.soumettre(groupe="C2bis", sous_groupe_id="C2bis_TRANSPORT")
        self.assertEqual(r.status_code, 200)
        rows = self.lignes(r, "table-carriere")
        self.assertEqual([rows[-1][1], rows[-1][3]], ["7/15", "304"])
        self.assertIn("deuxième examen de promotion non renseigné", r.text)
        r = self.soumettre(groupe="C2bis", sous_groupe_id="C2bis_TRANSPORT", examen_2="2040-04-15")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([self.lignes(r, "table-carriere")[-1][i] for i in (1, 3)], ["8bis/13", "339"])

    def test_simultane_et_echappement(self):
        r = self.soumettre(nom="<script>alert(1)</script>", groupe="A1",
                          sous_groupe_id="A1_ADMIN", nomination_provisoire="2023-01-01",
                          employeur=["Fictif"], debut=["2022-01-01"], fin=["2023-01-01"])
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("<script>alert(1)</script>", r.text)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", r.text)
        rows = [x for x in self.lignes(r, "table-carriere") if "01/01/2025" in (x[0], x[2])]
        self.assertEqual(rows, [
            ["01/01/2025", "12/4", "", "340", "Nomination définitive"],
            ["", "12/5", "01/01/2025", "360", ""],
        ])
        self.assertIn('data-ordre="2"', r.text)
        self.assertNotIn("alert(1)", self.client.get("/").text)
