from dataclasses import replace
from datetime import date
import unittest

from app.engine.calcul import (
    Dossier, ErreurCalcul, Periode, Referentiel, calculer, duree_mois, reporter
)


def j(s):
    return date.fromisoformat(s)


class MoteurTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = Referentiel()

    def dossier(self, **kw):
        base = Dossier("Cas fictif", j("1982-06-15"), j("2023-01-01"), "B1_ADMIN")
        return replace(base, **kw)

    def calcul(self, **kw):
        return calculer(self.dossier(**kw), self.ref)

    def grade(self, result, grade):
        return next(e for e in result.carriere
                    if e.situation.grade == grade and e.nature in ("AVANCEMENT_GRADE", "PROMOTION"))

    def test_report_dates(self):
        for avant, apres in [("2024-02-29", "2024-03-01"), ("2024-12-31", "2025-01-01"),
                             ("2025-01-01", "2025-01-01")]:
            with self.subTest(avant=avant):
                self.assertEqual(reporter(j(avant)), j(apres))
        self.assertEqual(duree_mois(j("2024-01-05"), j("2024-01-31")), 0)
        self.assertEqual(duree_mois(j("2024-01-05"), j("2024-01-05")), 0)

    def test_bonification(self):
        result = self.calcul(nomination_provisoire=j("2025-01-01"),
                             periodes=(Periode("A", j("2018-03-15"), j("2020-08-20")),
                                       Periode("B", j("2021-02-01"), j("2022-06-12"))))
        self.assertEqual([p.mois for p in result.periodes], [29, 17, 24])
        self.assertEqual(result.bonification_mois, 70)
        self.assertEqual(result.debut_fictif, j("2021-03-01"))
        self.assertTrue(result.periodes[-1].automatique)

    def test_reduction_et_duree(self):
        for duree in (24, 36):
            for reduction in (0, 12):
                with self.subTest(duree=duree, reduction=reduction):
                    res = self.calcul(duree_service=duree, reduction=reduction)
                    self.assertEqual(res.bonification_mois, duree - reduction)
                    self.assertEqual(res.debut_fictif, j("2023-01-01"))

    def test_saisies_invalides(self):
        for kw in [{"reduction": 13}, {"reduction": -1}, {"reduction": 1.5},
                   {"duree_service": 18}, {"nomination_provisoire": j("2023-01-15")},
                   {"nom": ""}, {"examen_non_reussi": True, "examen": j("2030-01-01")},
                   {"periodes": (Periode("A", j("2022-01-01"), j("2023-01-02")),)},
                   {"periodes": (Periode("A", j("2022-02-01"), j("2022-01-01")),)},
                   {"periodes": (Periode("A", j("2021-01-01"), j("2022-06-15")),
                                 Periode("B", j("2022-06-10"), j("2022-12-01")))}]:
            with self.subTest(kw=kw), self.assertRaises(ErreurCalcul):
                self.calcul(**kw)

    def test_periodes_jointives(self):
        res = self.calcul(periodes=(Periode("A", j("2021-01-01"), j("2022-01-01")),
                                    Periode("B", j("2022-01-01"), j("2023-01-01"))))
        self.assertEqual(res.bonification_mois, 48)

    def test_nomination_simultanee(self):
        res = self.calcul(sous_groupe_id="A1_ADMIN",
                          periodes=(Periode("A", j("2022-01-01"), j("2023-01-01")),))
        ev = [e for e in res.carriere if e.date == j("2025-01-01")]
        self.assertEqual([(e.ordre, e.nature, e.situation.echelon, e.situation.points) for e in ev],
                         [(1, "NOMINATION_DEFINITIVE", 4, 340), (2, "AVANCEMENT_ECHELON", 5, 360)])
        self.assertEqual(res.computation[-1].date, j("2023-01-01"))
        self.assertEqual(res.carriere[3].date, j("2027-01-01"))

    def test_classement(self):
        for c, g, i, dest, attendu in [
            ("A1", "12", 5, "13", (5, 395)),
            ("A1", "12", 9, "13", (9, 455)),
            ("C2bis_TRANSPORT", "7bis", 13, "8", (14, 332)),
            ("C2bis_MUNICIPAL", "6", 12, "7", (12, 272))]:
            with self.subTest(c=c, g=g, i=i):
                s = self.ref.changement_grade(c, self.ref.situation(c, g, i), dest)
                self.assertEqual((s.echelon, s.points), attendu)

    def test_simultane(self):
        for c, g, i, dest, ordre, points in [
            ("A2", "10", 9, "11", "GRADE_ECHELON", 380),
            ("C2bis_TRANSPORT", "7bis", 2, "8", "ECHELON_GRADE", 239),
            ("A1", "12", 3, "13", "GRADE_ECHELON", 380),
            ("C2bis_TRANSPORT", "7bis", 12, "8", "GRADE_ECHELON", 332),
            ("C2bis_MUNICIPAL", "6", 11, "7", "GRADE_ECHELON", 272)]:
            with self.subTest(c=c, g=g, i=i):
                o, _, final = self.ref.simultane(c, self.ref.situation(c, g, i), dest)
                self.assertEqual((o, final.points), (ordre, points))

    def test_examen_b1(self):
        for examen, jamais, g9, g10 in [
            (None, False, "2031-01-01", "2034-01-01"),
            (None, True, "2032-07-01", None),
            ("2033-09-15", False, "2032-07-01", "2034-01-01"),
            ("2035-02-10", False, "2032-07-01", "2035-03-01"),
            ("2031-04-15", False, "2031-05-01", "2034-01-01")]:
            with self.subTest(examen=examen, jamais=jamais):
                r = self.calcul(examen=j(examen) if examen else None, examen_non_reussi=jamais)
                self.assertEqual(self.grade(r, "9").date, j(g9))
                if g10:
                    self.assertEqual(self.grade(r, "10").date, j(g10))
                else:
                    self.assertEqual(r.carriere[-1].situation.grade, "9")
                    self.assertEqual(r.motif_fin, "EXAMEN_PROMOTION_NON_REUSSI")

    def test_transport(self):
        r = self.calcul(sous_groupe_id="C2bis_TRANSPORT")
        self.assertEqual((r.carriere[-1].situation.grade, r.carriere[-1].situation.points), ("7", 304))
        self.assertEqual(r.motif_fin, "DEUXIEME_EXAMEN_NON_REUSSI")
        r = self.calcul(sous_groupe_id="C2bis_TRANSPORT", examen_2=j("2040-04-15"))
        self.assertEqual(self.grade(r, "7bis").date, j("2040-05-01"))
        self.assertEqual(r.carriere[-1].situation.grade, "8bis")

    def test_formation(self):
        r = self.calcul(sous_groupe_id="A1_ADMIN", formation_12=j("2040-04-15"),
                        formation_30=j("2047-09-15"))
        self.assertEqual(self.grade(r, "15").date, j("2040-05-01"))
        self.assertEqual(self.grade(r, "16").date, j("2047-10-01"))

    def test_toutes_carrieres(self):
        attendus = {"A1": ("16", 560), "A2": ("14", 500), "B1": ("13", 470),
                    "C1": ("8bis", 348), "C2": ("6", 275),
                    "C2bis_TRANSPORT": ("8bis", 339), "C2bis_MUNICIPAL": ("7bis", 320),
                    "E_A1": ("15", 530), "E_A2": ("13", 470), "E_B1": ("12", 435),
                    "E_C1": ("7bis", 317), "E_C2": ("5", 259)}
        for sous_groupe, params in self.ref.sous_groupes.items():
            c = params["carriere_id"]
            with self.subTest(sous_groupe=sous_groupe):
                r = self.calcul(sous_groupe_id=sous_groupe, naissance=j("1960-06-15"),
                                examen_2=j("2030-01-01") if c == "C2bis_TRANSPORT" else None)
                dernier = r.carriere[-1]
                self.assertEqual((dernier.situation.grade, dernier.situation.points), attendus[c])
                self.assertEqual(r.motif_fin, "PLAFOND_CARRIERE")
                self.assertGreater(dernier.date.year, 2025)
                self.assertEqual(list(r.carriere), sorted(r.carriere, key=lambda e: (e.date, e.ordre)))
                self.assertTrue(all(e.date.day == 1 for e in r.carriere))
                for e in r.carriere:
                    self.assertEqual(e.situation, self.ref.situation(c, e.situation.grade, e.situation.echelon))

    def test_tous_classements(self):
        for (c, g), t in self.ref.transitions.items():
            for i in range(1, len(self.ref.grilles[c, g]) + 1):
                with self.subTest(c=c, g=g, i=i):
                    s = self.ref.situation(c, g, i)
                    final = self.ref.changement_grade(c, s, t.destination)
                    self.assertGreater(final.points, s.points)
                    if not self.ref.terminal(c, s):
                        _, _, final = self.ref.simultane(c, s, t.destination)
                        self.assertGreater(final.points, s.points)


if __name__ == "__main__":
    unittest.main()
