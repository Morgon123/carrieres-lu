"""Cas de référence B1 fournis par l'utilisateur (exercices sans nom).
Les primes à 55 ans sont hors périmètre du moteur V1.
Les dates et classements attendus sont transcrits des trois fiches, pas générés par le moteur.
"""
from datetime import date
import unittest
from app.engine.calcul import Dossier, Periode, Referentiel, calculer


def j(s):
    return date.fromisoformat(s)


# Date; grade; échelon; points. La fiche de référence ne comporte pas
# de ligne de traitement du service provisoire dans le développement réel.
COMPUTATION = """
2015-09-01;7;3;194
2016-09-01;7;4;203
2018-09-01;7;5;212
2020-09-01;7;6;221
2022-09-01;7;7;230
"""
COMMUN = """
2024-01-01;7;7;230
2024-09-01;7;8;239
2026-09-01;7;9;248
2027-01-01;8;8;266
2028-09-01;8;9;275
"""
FIN_STANDARD = """
2032-09-01;9;9;314
2033-01-01;10;9;338
2034-09-01;10;10;350
2036-01-01;11;9;365
2036-09-01;11;10;380
2038-09-01;11;11;395
2039-01-01;12;9;425
2044-01-01;13;9;455
2046-01-01;13;10;470
"""
CAS = {
    "sans retard": (None, COMMUN + """
2030-01-01;9;7;290
2030-09-01;9;8;302
""" + FIN_STANDARD),
    "retard 2031": ("2031-03-12", COMMUN + """
2030-09-01;8;10;287
2031-04-01;9;8;302
""" + FIN_STANDARD),
    "retard 2039": ("2039-11-19", COMMUN + """
2030-09-01;8;10;287
2032-09-01;8;11;299
2034-09-01;8;12;311
2039-12-01;9;10;326
2040-12-01;10;10;350
2041-12-01;10;11;362
2043-12-01;11;10;380
2045-12-01;11;11;395
2046-12-01;12;9;425
2049-12-01;13;9;455
2051-12-01;13;10;470
"""),
}


def attendu(texte):
    return [tuple(line.split(";")) for line in texte.splitlines() if line.strip()]


def obtenu(evenements):
    return [(e.date.isoformat(), e.situation.grade, str(e.situation.echelon),
             str(e.situation.points)) for e in evenements]


class FichesB1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = Referentiel()

    def verifier(self, cas):
        examen, chronologie = CAS[cas]
        d = Dossier("Exercice B1", j("1990-07-26"), j("2022-01-01"), "B1_ADMIN",
                    periodes=(Periode("Privé", j("2015-08-15"), j("2020-05-31")),
                              Periode("État", j("2020-06-01"), j("2021-12-31"))),
                    examen=j(examen) if examen else None)
        r = calculer(d, self.ref)
        self.assertEqual(r.nomination_definitive, j("2024-01-01"))
        self.assertEqual(r.bonification_mois, 100)
        self.assertEqual(r.debut_fictif, j("2015-09-01"))
        self.assertEqual([p.mois for p in r.periodes], [57, 19, 24])
        self.assertEqual([(p.debut_retenu.isoformat(), p.fin_retenue.isoformat()) for p in r.periodes],
                         [("2015-09-01", "2020-06-01"), ("2020-06-01", "2022-01-01"),
                          ("2022-01-01", "2024-01-01")])
        self.assertEqual(obtenu(r.computation), attendu(COMPUTATION))
        self.assertEqual(obtenu(e for e in r.carriere if e.nature != "NOMINATION_PROVISOIRE"),
                         attendu(chronologie))
        self.assertEqual(r.motif_fin, "PLAFOND_CARRIERE")

    def test_b1_sans_retard(self):
        self.verifier("sans retard")

    def test_b1_retard_2031(self):
        self.verifier("retard 2031")

    def test_b1_retard_2039(self):
        self.verifier("retard 2039")
