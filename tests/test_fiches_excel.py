"""Cas de référence des fiches Excel fournies le 14/12/2026.
Données sans noms individuels; aucun classeur original dans le dépôt.
Les dates de réussite non renseignées sont présumées remplies selon la
convention du moteur. Pour Ex2 retard, seule la date d'effet est connue.
"""
from datetime import date
import unittest
from app.engine.calcul import Dossier, Periode, Referentiel, calculer
from app.engine.accessoires import supplement_55

def j(s):
    return date.fromisoformat(s)

def periodes(s):
    return tuple(Periode("Employeur "+str(i), j(a), j(b))
                 for i,(a,b) in enumerate((v.split() for v in s.split(";")),1))

def attendu(s):
    return [(j(a), g, int(p), int(prime), mode)
            for a,mode,g,p,prime in (l.split() for l in s.splitlines() if l.strip())]

P_A1 = "2015-02-01 2020-07-15;2020-09-01 2022-02-28"
P_B1 = "2015-08-15 2020-05-31;2020-06-01 2021-12-31"
FICTIF_A1 = """
2015-03-01 D 12/3 320 0
2016-03-01 E 12/4 340 0
2018-03-01 E 12/5 360 0
2020-03-01 E 12/6 380 0
2022-03-01 E 12/7 395 0
2024-03-01 D 12/7 395 0
2024-03-01 E 12/8 410 0
2026-03-01 E 12/9 425 0
"""
B1_COMMUN = """
2015-09-01 D 7/3 194 0
2016-09-01 E 7/4 203 0
2018-09-01 E 7/5 212 0
2020-09-01 E 7/6 221 0
2022-09-01 E 7/7 230 0
2024-01-01 D 7/7 230 0
2024-09-01 E 7/8 239 0
2026-09-01 E 7/9 248 0
2027-01-01 D 8/8 266 0
2028-09-01 E 8/9 275 0
"""

class FichesExcelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=Referentiel()

    def verifier(self, sg, naissance, entree, debut, fictif, mois, per, rows,
                 reduction=0, examen=None, avant=None):
        d=Dossier("Cas de référence anonymisé",j(naissance),j(entree),sg,
                  reduction=reduction,periodes=periodes(per),examen=j(examen) if examen else None)
        r=calculer(d,self.ref)
        self.assertEqual((r.nomination_definitive,r.debut_fictif,r.bonification_mois),
                         (j(debut),j(fictif),mois))
        lignes,_=supplement_55(d,r,self.ref)
        actuel=[(x.evenement.date,
                 f"{x.evenement.situation.grade}/{x.evenement.situation.echelon}",
                 x.evenement.situation.points,x.prime,
                 "E" if x.evenement.nature in ("ECHELON_FICTIF","AVANCEMENT_ECHELON") else "D")
                for x in lignes if avant is None or x.evenement.date<j(avant)]
        self.assertEqual(actuel,attendu(rows))

    def test_ECEx1(self):
        self.verifier("E_A1_ADMIN","1995-06-13","2022-03-01","2024-03-01","2015-03-01",108,P_A1,FICTIF_A1+"""
2028-03-01 D 13/9 455 0
2030-03-01 E 13/10 470 0
2031-03-01 D 14/10 500 0
2044-03-01 D 15/11 530 0
""")

    def test_ECEx2(self):
        self.verifier("E_B1_TECH","1989-03-12","2022-01-01","2023-08-01","2016-03-01",89,
                      "2015-08-15 2017-04-22;2017-10-21 2020-05-31;2020-06-01 2021-12-31","""
2016-03-01 D 7/3 194 0
2017-03-01 E 7/4 203 0
2019-03-01 E 7/5 212 0
2021-03-01 E 7/6 221 0
2023-03-01 E 7/7 230 0
2023-08-01 D 7/7 230 0
2025-03-01 E 7/8 239 0
2027-03-01 E 7/9 248 0
2027-08-01 D 8/8 266 0
2029-03-01 E 8/9 275 0
2030-08-01 D 9/7 290 0
2031-03-01 E 9/8 302 0
2033-03-01 E 9/9 314 0
2034-08-01 D 10/9 338 0
2035-03-01 E 10/10 350 0
2037-03-01 E 10/11 362 0
2042-08-01 D 11/10 380 0
2044-08-01 E 11/11 395 0
2048-08-01 D 12/9 425 10
2050-08-01 E 12/10 435 0
""",reduction=5)

    def test_Ex1(self):
        # La fiche inscrit l'échelon avant la nomination à date identique.
        # Convention confirmée du moteur : nomination avant l'échelon;
        # les deux événements et le classement final restent identiques.
        self.verifier("A1_ADMIN","1995-06-13","2022-03-01","2024-03-01","2015-03-01",108,P_A1,FICTIF_A1+"""
2027-03-01 D 13/9 455 0
2029-03-01 E 13/10 470 0
2030-03-01 D 14/10 500 0
2036-03-01 D 15/11 530 0
2044-03-01 D 16/11 560 0
""")

    def test_Ex2(self):
        self.verifier("B1_TECH","1989-03-12","2022-01-01","2024-01-01","2015-09-01",100,P_B1,B1_COMMUN+"""
2030-01-01 D 9/7 290 0
2030-09-01 E 9/8 302 0
2032-09-01 E 9/9 314 0
2033-01-01 D 10/9 338 0
2034-09-01 E 10/10 350 0
2036-01-01 D 11/9 365 0
2036-09-01 E 11/10 380 0
2038-09-01 E 11/11 395 0
2039-01-01 D 12/9 425 0
2044-01-01 D 13/9 455 0
2044-04-01 D 13/9 455 15
2046-01-01 E 13/10 470 0
""")

    def test_Ex2_retard(self):
        # La date exacte de réussite n'est pas renseignée. On utilise sa
        # date d'effet, déduite de l'avancement au grade 9.
        self.verifier("B1_TECH","1989-03-12","2022-01-01","2024-01-01","2015-09-01",100,P_B1,B1_COMMUN+"""
2030-09-01 E 8/10 287 0
2032-09-01 E 8/11 299 0
2034-09-01 E 8/12 311 0
2035-12-01 D 9/10 326 0
2036-12-01 D 10/10 350 0
2037-12-01 E 10/11 362 0
2039-12-01 D 11/10 380 0
2041-12-01 E 11/11 395 0
2042-12-01 D 12/9 425 0
2044-04-01 D 12/9 425 45
2045-12-01 D 13/9 455 15
2047-12-01 E 13/10 470 0
""",examen="2035-12-01")

    def test_Ex4(self):
        self.verifier("B1_ADMIN","1992-03-12","2026-02-01","2027-09-01","2014-12-01",153,
                      "2014-07-01 2019-09-01;2020-02-01 2026-01-31","""
2014-12-01 D 7/3 194 0
2015-12-01 E 7/4 203 0
2017-12-01 E 7/5 212 0
2019-12-01 E 7/6 221 0
2021-12-01 E 7/7 230 0
2023-12-01 E 7/8 239 0
2025-12-01 E 7/9 248 0
2027-09-01 D 7/9 248 0
2027-12-01 E 7/10 257 0
2029-12-01 E 7/11 266 0
2030-09-01 D 8/9 275 0
2031-12-01 E 8/10 287 0
2033-09-01 D 9/8 302 0
2033-12-01 E 9/9 314 0
2035-12-01 E 9/10 326 0
2036-09-01 D 10/10 350 0
2037-12-01 E 10/11 362 0
2039-09-01 D 11/10 380 0
2041-09-01 E 11/11 395 0
2042-09-01 D 12/9 425 0
2047-04-01 D 12/9 425 45
2047-09-01 D 13/9 455 15
2049-09-01 E 13/10 470 0
""",reduction=5)

    def test_Ex6_avant_changement_carriere(self):
        # Changement C1 -> B1 au 01/01/2047 hors périmètre actuel.
        # Comme Ex1, normaliser la présentation de la nomination simultanée.
        self.verifier("C1_ADMIN","1993-03-12","2026-09-01","2028-06-01","2017-06-01",132,
                      "2017-04-01 2020-05-15;2020-08-01 2026-08-31","""
2017-06-01 D 4/3 160 0
2018-06-01 E 4/4 168 0
2020-06-01 E 4/5 176 0
2022-06-01 E 4/6 184 0
2024-06-01 E 4/7 192 0
2026-06-01 E 4/8 200 0
2028-06-01 D 4/8 200 0
2028-06-01 E 4/9 208 0
2030-06-01 E 4/10 216 0
2031-06-01 D 5/8 226 0
2032-06-01 E 5/9 235 0
2034-06-01 D 6/10 252 0
2034-06-01 E 6/11 261 0
2036-06-01 E 6/12 270 0
2038-06-01 E 6/13 279 0
2040-06-01 D 7bis/10 290 0
2042-06-01 E 7bis/11 300 0
2044-06-01 E 7bis/12 310 0
2046-06-01 E 7bis/13 320 0
""",reduction=3,avant="2047-01-01")
