from html.parser import HTMLParser
import unittest

from fastapi.testclient import TestClient
from app.main import app, ref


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
        base = dict(nom="", naissance="1990-07-26",
                    nomination_provisoire="2022-01-01", groupe="B1",
                    sous_groupe_id="B1_ADMIN", duree_service="24", reduction="0",
                    debut=["2015-08-15", "2020-06-01"],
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
        self.assertIn('id="nom-local"', r.text)
        self.assertNotIn('name="nom"', r.text)
        self.assertNotIn('name="employeur"', r.text)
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
                self.assertIn('<strong class="identity-name">Simulation sans nom</strong>', r.text)
                self.assertIn('<strong class="identity-group">B1 — Administratif</strong>', r.text)
                synthese = r.text.split('<div class="summary">', 1)[1].split('<section class="panel result-panel">', 1)[0]
                self.assertIn("<small>Nomination provisoire</small><strong>01/01/2022</strong>", synthese)
                self.assertLess(synthese.index("Nomination provisoire"), synthese.index("Nomination définitive"))
                self.assertNotIn("Dernier classement simulé", synthese)
                self.assertIn("01/09/2015", r.text)
                rows = self.lignes(r, "table-carriere")
                self.assertEqual(rows[:6], [
                    ["01/09/2015", "7/3", "", "194", "", "Début fictif de la carrière"],
                    ["", "7/4", "01/09/2016", "203", "", ""],
                    ["", "7/5", "01/09/2018", "212", "", ""],
                    ["", "7/6", "01/09/2020", "221", "", ""],
                    ["", "7/7", "01/09/2022", "230", "", ""],
                    ["01/01/2024", "7/7", "", "230", "", "Nomination définitive"],
                ])
                self.assertNotIn('id="table-computation"', r.text)
                self.assertTrue(all(bool(x[0]) != bool(x[2]) for x in rows))
                self.assertFalse(any("Nomination provisoire" in x[5] for x in rows))
                self.assertFalse(any("01/01/2022" in (x[0], x[2]) for x in rows))
                self.assertTrue(any(x[0] == date_grade9 and x[1].startswith("9/")
                                    and x[5].startswith("Avancement en traitement") for x in rows))
                self.assertFalse(any("Avancement en grade" in x[5] for x in rows))
                self.assertEqual(rows[-1][:4], ["", "13/10", fin, "470"])
                self.assertEqual(len(self.lignes(r, "table-bonification")), 3)

    def test_maximum_par_grade(self):
        for groupe, sous_groupe in [
            ("A1", "A1_ADMIN"), ("A2", "A2_ADMIN"), ("B1", "B1_ADMIN"),
            ("C1", "C1_ADMIN"), ("C2", "C2_ADMIN"),
            ("C2bis", "C2bis_TRANSPORT"), ("C2bis", "C2bis_MUNICIPAL"),
        ]:
            with self.subTest(sous_groupe=sous_groupe):
                c = ref.sous_groupes[sous_groupe]["carriere_id"]
                r = self.soumettre(groupe=groupe, sous_groupe_id=sous_groupe,
                                  examen_2="2040-04-15" if c == "C2bis_TRANSPORT" else "")
                self.assertEqual(r.status_code, 200)
                rows = self.lignes(r, "table-carriere")
                for row in rows:
                    grade, echelon = row[1].split("/")
                    self.assertEqual("Max." in row[5],
                                     int(echelon) == len(ref.grilles[c, grade]), row)
                self.assertIn("Max.", rows[-1][5])
        r = self.soumettre(examen="2039-11-19")
        rows = self.lignes(r, "table-carriere")
        self.assertIn(["", "8/12", "01/09/2034", "311", "", "Max."], rows)
        self.assertIn(["01/12/2046", "12/9", "", "425", "45", "Promotion — Max."], rows)

    def test_primes_b1(self):
        for examen, attendu in [
            ("", ["01/08/2045", "13/9", "", "455", "15", "55 ans"]),
            ("2031-03-12", ["01/08/2045", "13/9", "", "455", "15", "55 ans"]),
            ("2039-11-19", ["01/08/2045", "11/10", "", "380", "45", "55 ans"]),
        ]:
            with self.subTest(examen=examen):
                r = self.soumettre(examen=examen)
                rows = self.lignes(r, "table-carriere")
                self.assertIn(attendu, rows)
                self.assertEqual(rows[-1][4], "")
        rows = self.lignes(self.soumettre(examen="2039-11-19"), "table-carriere")
        self.assertIn(["", "11/11", "01/12/2045", "395", "30", "Max."], rows)
        self.assertIn(["01/12/2046", "12/9", "", "425", "45", "Promotion — Max."], rows)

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
                self.assertNotIn("Exercice B1", r.text)

    def test_controles_entree_reduction(self):
        for statut,sg in [("FONCTIONNAIRE","B1_ADMIN"),("EMPLOYE","E_B1_ADMIN")]:
            base=dict(statut=statut,sous_groupe_id=sg,naissance="1990-07-01",
                      employeur=[],debut=[],fin=[])
            for invalide,message in [
                ({"nomination_provisoire":"1990-06-01"},"à la date de naissance"),
                ({"nomination_provisoire":"1990-07-01"},"à la date de naissance"),
                ({"reduction":"13"},"compris entre 0 et 12 mois"),
                ({"reduction":"-1"},"compris entre 0 et 12 mois"),
                ({"reduction":"1.5"},"compris entre 0 et 12 mois"),
            ]:
                for route in ("/calculer","/imprimer","/exporter"):
                    with self.subTest(statut=statut,donnees=invalide,route=route):
                        r=self.client.post(route,data=self.formulaire(**base,**invalide))
                        self.assertEqual(r.status_code,422)
                        self.assertIn(message,r.text)
            for reduction in ("","0","12"):
                self.assertEqual(self.soumettre(**base,reduction=reduction).status_code,200)
        page=self.client.get("/").text
        self.assertIn('id="erreur-nomination_provisoire"',page)
        self.assertIn('id="erreur-reduction"',page)

    def test_toutes_erreurs_dates_dans_la_meme_reponse(self):
        r=self.soumettre(examen="2023-12-31",formation_12="2024-01-01",
                         formation_30="2023-12-30",debut=["1990-07-26","2020-06-01"],
                         fin=["2020-07-01","2022-01-01"])
        self.assertEqual(r.status_code,422)
        self.assertIn('id="erreur" tabindex="-1"',r.text)
        for champ in ("examen","formation_12","formation_30","debut_1","debut_2","fin_2"):
            with self.subTest(champ=champ):
                self.assertIn(f'aria-describedby="erreur-{champ}" aria-invalid="true"',r.text)
                self.assertIn(f'id="erreur-{champ}" aria-live="polite">',r.text)
        self.assertIn("chevauchement",r.text)
        self.assertNotIn('id="resultats"',r.text)
        self.assertIn("2023-12-31",r.text)
        self.assertIn("novalidate",r.text)
        self.assertRegex(r.text,r'/static/formulaire\.js\?v=[0-9a-f]{12}')
        r=self.soumettre(champ_incomplet=["examen"],examen="")
        self.assertEqual(r.status_code,422)
        self.assertIn("Examen de promotion : saisissez une date complète et valide.",r.text)

    def test_dates_formulaire_bornes_strictes(self):
        for statut,sg in [("FONCTIONNAIRE","B1_ADMIN"),("EMPLOYE","E_B1_ADMIN")]:
            base = dict(statut=statut, sous_groupe_id=sg)
            for champ in ("examen","formation_12","formation_30"):
                for date_invalide in ("2023-12-31","2024-01-01"):
                    for route in ("/calculer","/imprimer","/exporter"):
                        with self.subTest(statut=statut,champ=champ,date=date_invalide,route=route):
                            r = self.client.post(route,data=self.formulaire(
                                **base,**{champ:date_invalide}))
                            self.assertEqual(r.status_code,422)
                            self.assertIn("strictement postérieure",r.text)
            for invalide, message in [
                ({"debut":["1990-07-25","2020-06-01"]},"date de naissance"),
                ({"debut":["1990-07-26","2020-06-01"]},"date de naissance"),
                ({"fin":["2020-05-31","2022-01-01"]},"strictement antérieure"),
                ({"fin":["2020-05-31","2022-01-02"]},"Période"),
                ({"formation_12":"2025-02-10","formation_30":"2025-02-09"},"Formation 30 jours"),
                ({"formation_12":"2025-02-10","formation_30":"2025-02-10"},"Formation 30 jours"),
            ]:
                for route in ("/calculer","/imprimer","/exporter"):
                    with self.subTest(statut=statut,donnees=invalide,route=route):
                        r=self.client.post(route,data=self.formulaire(**base,**invalide))
                        self.assertEqual(r.status_code,422)
                        self.assertIn(message,r.text)
            # Dates originales strictement ordonnées mais reportées au même mois.
            for valide in [
                {"examen":"2024-01-02","formation_12":"2024-01-02","formation_30":"2024-01-03"},
                {"formation_12":"","formation_30":"2024-01-02"},
                {"examen":"2023-07-02","reduction":"6"},
                {"debut":["1990-07-27","2020-06-01"]},
            ]:
                with self.subTest(statut=statut,donnees=valide):
                    r=self.soumettre(**base,**valide)
                    self.assertEqual(r.status_code,200)

    def test_dates_deuxieme_examen(self):
        base=dict(groupe="C2bis",sous_groupe_id="C2bis_TRANSPORT")
        for premier,second in [
            ("2026-03-15","2026-03-14"),("2026-03-15","2026-03-15"),
            ("","2024-01-01"),("","2023-12-31"),
        ]:
            for route in ("/calculer","/imprimer","/exporter"):
                with self.subTest(premier=premier,second=second,route=route):
                    r=self.client.post(route,data=self.formulaire(**base,
                                        examen=premier,examen_2=second))
                    self.assertEqual(r.status_code,422)
                    self.assertIn("Deuxième examen de promotion",r.text)
        for premier,second in [("2026-03-15","2026-03-16"),("","2024-01-02"),("2026-03-15","")]:
            with self.subTest(premier=premier,second=second):
                self.assertEqual(self.soumettre(**base,examen=premier,
                                                examen_2=second).status_code,200)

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
        r = self.soumettre(groupe="A1",
                          sous_groupe_id="A1_ADMIN", nomination_provisoire="2023-01-01",
                          debut=["2022-01-01"], fin=["2022-12-31"])
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("<script>alert(1)</script>", r.text)
        self.assertNotIn("&lt;script&gt;alert(1)&lt;/script&gt;", r.text)
        rows = [x for x in self.lignes(r, "table-carriere") if "01/01/2025" in (x[0], x[2])]
        self.assertEqual(rows, [
            ["01/01/2025", "12/4", "", "340", "", "Nomination définitive"],
            ["", "12/5", "01/01/2025", "360", "", ""],
        ])
        self.assertIn('data-ordre="2"', r.text)
        self.assertNotIn("alert(1)", self.client.get("/").text)
