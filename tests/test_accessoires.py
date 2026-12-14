from datetime import date
import unittest

from app.engine.calcul import Dossier, Referentiel, calculer, Situation, Evenement, Resultat
from app.engine.accessoires import supplement_55


class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = Referentiel()

    def dossier(self, sous_groupe, naissance=date(1969, 2, 26), **kw):
        return Dossier("Exercice fictif", naissance, date(2008, 8, 1), sous_groupe, **kw)

    def projection(self, d):
        return supplement_55(d, calculer(d, self.ref), self.ref)[0]

    def test_exemple_b1_fourni(self):
        # Situation de départ et promotions transcrites de l'exemple du supplément.
        d = self.dossier("B1_ADMIN")
        events = tuple(Evenement(date.fromisoformat(j), 1, n, Situation(g, e, p))
            for j, n, g, e, p in [
                ("2022-08-01", "PROMOTION", "11", 9, 365),
                ("2025-08-01", "PROMOTION", "12", 7, 395),
                ("2027-08-01", "AVANCEMENT_ECHELON", "12", 8, 410),
                ("2029-08-01", "AVANCEMENT_ECHELON", "12", 9, 425),
                ("2030-08-01", "PROMOTION", "13", 9, 455),
                ("2032-08-01", "AVANCEMENT_ECHELON", "13", 10, 470),
            ])
        r = Resultat("B1", "B1_ADMIN", date(2010, 8, 1), date(2008, 8, 1), 24,
                     (), (), events, "PLAFOND_CARRIERE", ())
        lignes, _ = supplement_55(d, r, self.ref)
        self.assertEqual([(x.evenement.date.isoformat(), x.prime) for x in lignes], [
            ("2022-08-01", 0), ("2024-03-01", 60), ("2025-08-01", 75),
            ("2027-08-01", 60), ("2029-08-01", 45), ("2030-08-01", 15),
            ("2032-08-01", 0)])
        self.assertEqual(lignes[1].evenement.detail, "55 ans")

    def test_transport_non_promu(self):
        d = self.dossier("C2bis_TRANSPORT", formation_12=date(2025, 6, 12))
        lignes = self.projection(d)
        droit = next(x for x in lignes if x.prime)
        self.assertEqual(droit.evenement.date, date(2025, 7, 1))
        self.assertEqual(droit.evenement.situation.grade, "7")
        self.assertEqual(droit.prime, 320 - droit.evenement.situation.points)
        self.assertEqual(lignes[-1].evenement.situation.points, 304)
        self.assertEqual(lignes[-1].prime, 16)

    def test_transport_grade7_puis_controleur(self):
        # Un deuxième examen futur ne supprime pas le droit acquis au grade 7.
        for formation, date_droit in [
            (date(2022, 1, 1), date(2024, 3, 1)),
            (date(2025, 6, 12), date(2025, 7, 1)),
        ]:
            with self.subTest(formation=formation):
                sans = self.dossier("C2bis_TRANSPORT", formation_12=formation)
                avec = self.dossier("C2bis_TRANSPORT", formation_12=formation,
                                    examen_2=date(2026, 6, 15))
                lignes = self.projection(avec)
                promotion = next(x for x in lignes if x.evenement.situation.grade == "7bis")
                self.assertEqual(promotion.evenement.date, date(2026, 7, 1))
                avant = [x for x in lignes if x.evenement.date < promotion.evenement.date]
                self.assertEqual(avant, [x for x in self.projection(sans)
                                         if x.evenement.date < promotion.evenement.date])
                droit = next(x for x in avant if x.prime)
                self.assertEqual(droit.evenement.date, date_droit)
                self.assertEqual(droit.evenement.situation.grade, "7")
                for x in avant:
                    s = x.evenement.situation
                    if s.grade == "7" and x.evenement.date >= date_droit:
                        self.assertEqual(x.prime, 320 - s.points)
                self.assertEqual(promotion.prime, 332 - promotion.evenement.situation.points)
                for x in lignes:
                    s = x.evenement.situation
                    if s.grade == "7bis":
                        self.assertEqual(x.prime, 332 - s.points)
                    elif s.grade in ("8", "8bis"):
                        self.assertEqual(x.prime, 339 - s.points)
                self.assertEqual(lignes[-1].prime, 0)

    def test_transport_age_apres_plafond(self):
        d = self.dossier("C2bis_TRANSPORT", naissance=date(1995, 2, 1))
        lignes = self.projection(d)
        self.assertEqual(lignes[-1].evenement.date, date(2050, 3, 1))
        self.assertEqual(lignes[-1].prime, 16)

    def test_transport_controleur(self):
        d = self.dossier("C2bis_TRANSPORT", examen_2=date(2020, 1, 1))
        lignes = self.projection(d)
        for x in lignes:
            s = x.evenement.situation
            if x.prime and s.grade == "7bis":
                self.assertEqual(x.prime, 332 - s.points)
            elif x.prime and s.grade in ("8", "8bis"):
                self.assertEqual(x.prime, 339 - s.points)
        self.assertTrue(any(x.prime and x.evenement.situation.grade == "7bis" for x in lignes))
        self.assertEqual(lignes[-1].prime, 0)

    def test_dispense_et_examen(self):
        # La dispense réglementaire du premier examen est considérée suffisante.
        d = self.dossier("C1_ADMIN", examen_non_reussi=True)
        lignes = self.projection(d)
        self.assertTrue(any(x.prime for x in lignes))
        self.assertEqual(lignes[-1].evenement.situation.grade, "6")
        self.assertEqual(lignes[-1].prime, 320 - lignes[-1].evenement.situation.points)
        d = self.dossier("B1_ADMIN", examen_non_reussi=True)
        self.assertTrue(all(x.prime == 0 for x in self.projection(d)))

    def test_coincidence_age_et_avancement(self):
        # 55 ans effectifs le jour du changement de grade : événement distinct.
        d = self.dossier("B1_ADMIN", naissance=date(1967, 7, 1))
        lignes = self.projection(d)
        ce_jour = [x for x in lignes if x.evenement.date == date(2022, 8, 1)]
        self.assertEqual(ce_jour[-1].evenement.nature, "SUPPLEMENT_55_ANS")
        self.assertGreater(ce_jour[-1].prime, 0)
        self.assertEqual(ce_jour[-1].evenement.ordre, ce_jour[-2].evenement.ordre + 1)
