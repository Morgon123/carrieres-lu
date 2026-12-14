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

    def test_dispense_ne_donne_pas_droit_au_supplement(self):
        for sg, grade in [
            ("B1_ADMIN","9"),("C1_ADMIN","6"),("C2_ADMIN","4"),
            ("C2bis_TRANSPORT","6"),("C2bis_MUNICIPAL","6"),
        ]:
            with self.subTest(sous_groupe=sg):
                d = self.dossier(sg, examen_non_reussi=True)
                lignes = self.projection(d)
                self.assertEqual(lignes[-1].evenement.situation.grade,grade)
                self.assertTrue(any("Dispense examen à 50 ans" in x.evenement.detail
                                    for x in lignes))
                self.assertTrue(all(x.prime == 0 for x in lignes))

    def test_fonctionnaire_examen_tardif_apres_dispense(self):
        # C1 : l'accès au grade 6 à 50 ans ne suffit pas. L'examen
        # réussi après 55 ans ouvre le droit dès sa date d'effet
        # si le classement est admissible et les autres conditions réunies.
        d = self.dossier("C1_ADMIN", examen=date(2025,2,15))
        lignes = self.projection(d)
        effet = date(2025,3,1)
        self.assertTrue(any("Dispense examen à 50 ans" in x.evenement.detail
                            for x in lignes))
        self.assertTrue(all(x.prime == 0 for x in lignes if x.evenement.date < effet))
        premier = next(x for x in lignes if x.prime)
        self.assertEqual(premier.evenement.date,effet)
        self.assertGreater(premier.prime,0)

    def test_coincidence_age_et_avancement(self):
        # 55 ans effectifs le jour du changement de grade : événement distinct.
        d = self.dossier("B1_ADMIN", naissance=date(1967, 7, 1))
        lignes = self.projection(d)
        ce_jour = [x for x in lignes if x.evenement.date == date(2022, 8, 1)]
        self.assertEqual(ce_jour[-1].evenement.nature, "SUPPLEMENT_55_ANS")
        self.assertGreater(ce_jour[-1].prime, 0)
        self.assertEqual(ce_jour[-1].evenement.ordre, ce_jour[-2].evenement.ordre + 1)

    def test_employes_dernier_grade_et_vingt_ans(self):
        for groupe, final, plafond in [
            ("A1","15",530), ("A2","13",470), ("B1","12",435),
            ("C1","7bis",317), ("C2","5",259),
        ]:
            with self.subTest(groupe=groupe):
                d = self.dossier("E_"+groupe+"_ADMIN")
                lignes = self.projection(d)
                primes = [x for x in lignes if x.prime]
                if groupe == "A1":
                    # Dans ce cas l'accès au grade 15 se fait directement
                    # à son dernier échelon : aucun supplément positif.
                    self.assertFalse(primes)
                else:
                    self.assertTrue(primes)
                # Vérifier aussi le droit à un montant positif pour chaque grille
                # avec un classement isolé à l'avant-dernier échelon du grade final.
                grille = self.ref.grilles["E_"+groupe,final]
                ev = (Evenement(date(2036,8,1),1,"PROMOTION",
                                Situation(final,len(grille)-1,grille[-2])),)
                res = Resultat("E_"+groupe,d.sous_groupe_id,date(2010,8,1),
                               date(2008,8,1),24,(),(),ev,"PLAFOND_CARRIERE",())
                self.assertEqual(supplement_55(d,res,self.ref)[0][-1].prime,plafond-grille[-2])
                for x in primes:
                    self.assertGreaterEqual(x.evenement.date, date(2030,8,1))
                    self.assertEqual(x.evenement.situation.grade, final)
                    self.assertEqual(x.prime, plafond-x.evenement.situation.points)
                self.assertEqual(lignes[-1].prime, 0)
                self.assertTrue(all(x.prime == 0 for x in lignes
                                    if x.evenement.situation.grade != final))

    def test_employes_dispense_ne_donne_pas_droit(self):
        for groupe, grade in [("B1","9"),("C1","6"),("C2","4")]:
            with self.subTest(groupe=groupe):
                d = Dossier("Exercice fictif",date(1969,2,26),date(2023,1,1),
                            "E_"+groupe+"_ADMIN",examen_non_reussi=True)
                lignes = self.projection(d)
                self.assertEqual(lignes[-1].evenement.situation.grade,grade)
                self.assertTrue(any("Dispense examen à 50 ans" in x.evenement.detail
                                    for x in lignes))
                self.assertTrue(all(x.prime == 0 for x in lignes))
                # Situation isolée non terminale : même avec 20 ans
                # de service et un écart positif au plafond, aucun droit.
                grille = self.ref.grilles["E_"+groupe,grade]
                ev = (Evenement(date(2045,1,1),1,"AVANCEMENT_GRADE",
                                Situation(grade,3,grille[2]),"Dispense examen à 50 ans"),)
                res = Resultat("E_"+groupe,d.sous_groupe_id,date(2025,1,1),
                               date(2023,1,1),24,(),(),ev,"PLAFOND_CARRIERE",())
                self.assertTrue(all(x.prime == 0 for x in supplement_55(d,res,self.ref)[0]))

    def test_employes_seuils_independants_et_examen_tardif(self):
        # Etats de classement isolés pour vérifier l'accessoire sans dépendre
        # des échéances du moteur de base.
        for naissance, attendu in [(date(1960,2,26),date(2030,8,1)),
                                    (date(1977,2,26),date(2032,3,1))]:
            d = self.dossier("E_C1_ADMIN", naissance=naissance)
            ev = (Evenement(date(2029,8,1),1,"PROMOTION",Situation("7bis",8,270)),)
            r = Resultat("E_C1",d.sous_groupe_id,date(2010,8,1),date(2008,8,1),
                         24,(),(),ev,"PLAFOND_CARRIERE",())
            lignes,_ = supplement_55(d,r,self.ref)
            self.assertEqual(lignes[0].prime,0)
            self.assertEqual(lignes[-1].evenement.date,attendu)
            self.assertEqual(lignes[-1].prime,47)

        d = self.dossier("E_B1_ADMIN",examen=date(2032,2,15))
        ev = (
            Evenement(date(2020,8,1),1,"AVANCEMENT_GRADE",Situation("9",6,278),"Dispense examen à 50 ans"),
            Evenement(date(2031,8,1),1,"AVANCEMENT_ECHELON",Situation("9",7,290)),
            Evenement(date(2032,3,1),1,"AVANCEMENT_GRADE",Situation("10",7,314)),
            Evenement(date(2035,8,1),1,"PROMOTION",Situation("12",8,410)),
            Evenement(date(2037,8,1),1,"AVANCEMENT_ECHELON",Situation("12",9,425)),
            Evenement(date(2039,8,1),1,"AVANCEMENT_ECHELON",Situation("12",10,435)),
        )
        r = Resultat("E_B1",d.sous_groupe_id,date(2010,8,1),date(2008,8,1),
                     24,(),(),ev,"PLAFOND_CARRIERE",())
        lignes,_ = supplement_55(d,r,self.ref)
        self.assertEqual([(x.evenement.date,x.prime) for x in lignes if x.prime],
                         [(date(2035,8,1),25),(date(2037,8,1),10)])
        self.assertEqual(lignes[-1].prime,0)
