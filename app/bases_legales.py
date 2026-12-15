"""Sélection des bases légales à partir des deux catalogues CSV.

Les références décrivent les règles examinées par la simulation, et non une
certification individuelle du droit. Aucun effet sur le moteur de calcul.
"""
import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parents[1] / "data"
STATUTS = {"DIRECT", "APPLICATION", "INTERPRETATION", "CONVENTION"}
NOTE_BASES = ("Références des règles examinées pour cette carrière, y compris les conditions "
              "qui peuvent bloquer sa progression. Les interprétations et conventions de "
              "simulation ne constituent pas une validation juridique individuelle.")
SOURCES = {
    "ENS_": "Loi du 26.07.2023 — Enseignement musical",
    "F_": "RGD du 28.07.2017 — Fonctionnaires",
    "EC_": "RGD du 28.07.2017 — Employés",
    "L1985_": "Loi du 24.12.1985 — Statut général",
    "R20170814_": "RGD du 14.08.2017 — Réduction du service provisoire",
    "CIRC": "Circulaire n° 3757",
}


@dataclass(frozen=True)
class Reference:
    source: str
    intitule: str
    articles: tuple[str, ...]
    url: str

    @property
    def libelle(self):
        return self.source + " : " + " ; ".join(self.articles)


@dataclass(frozen=True)
class Rubrique:
    titre: str
    references: tuple[Reference, ...]
    note: str = ""


@lru_cache(maxsize=1)
def catalogue():
    def lire(nom):
        with (DATA / nom).open(encoding="utf-8-sig", newline="") as f:
            return tuple(csv.DictReader(f, delimiter=";"))
    refs = {r["id"]: r for r in lire("references_legales.csv")}
    return refs, lire("regles_references.csv")


def bases_legales(d, r, ref):
    refs, liens = catalogue()
    c = r.carriere_id
    employe = d.est_employe
    enseignement = d.sous_groupe_id.endswith("_ENSEIGNEMENT")
    grades = {e.situation.grade for e in r.carriere}
    # Transitions parcourues, plus la première transition bloquée, le cas échéant.
    transitions = set()
    origine = ref.carrieres[c]["grade_computation"]
    for e in r.carriere:
        if e.nature in ("AVANCEMENT_GRADE", "PROMOTION"):
            transitions.add((origine, e.situation.grade))
            origine = e.situation.grade
    t = ref.transition(d, origine)
    if t and r.motif_fin != "PLAFOND_CARRIERE":
        transitions.add((origine, t.destination))

    def applicable(lien):
        scope = lien["carriere_id"]
        if scope not in {c, "E_*" if employe else ""} and not (enseignement and scope == d.sous_groupe_id):
            return False
        if enseignement and lien["reference_id"].startswith(("F_", "EC_", "CIRC")):
            return False
        if enseignement and lien["reference_id"] == "L1985_ART22":
            return False
        if lien["statut"] not in STATUTS or not lien["reference_id"]:
            return False
        g, dest = lien["grade_origine"], lien["grade_destination"]
        if dest and (g, dest) not in transitions:
            return False
        if g and not dest and g not in grades:
            return False
        # Art. 2 du RGD 14.08.2017 vise le changement de groupe en stage.
        # La réduction ordinaire est une donnée saisie, non une admissibilité calculée.
        if lien["reference_id"] == "R20170814_ART2":
            return False
        return True

    eligibles = [l for l in liens if applicable(l)]
    note_enseignement = ("Sous-groupe enseignement musical : professeur de conservatoire, "
                         "selon les art. 27 et 37 de la loi du 26.07.2023." if enseignement and not employe else
                         "Enseignement musical : classement selon l’art. 95 de la loi du 26.07.2023." if enseignement else "")
    rubriques = []

    def ajouter(titre, regles, note=""):
        groupes = {}
        for lien in eligibles:
            if lien["regle_id"] not in regles:
                continue
            rid = lien["reference_id"]
            source = refs[rid]
            url = source["url"]
            # Liens provenant du catalogue, non des données du formulaire.
            if urlparse(url).scheme != "https":
                continue
            libelle = next((v for k,v in SOURCES.items() if rid.startswith(k)),
                           source["intitule"])
            key = (libelle, source["intitule"], url)
            articles = groupes.setdefault(key, [])
            if source["article"] not in articles:
                articles.append(source["article"])
        references = tuple(Reference(k[0], k[1], tuple(v), k[2])
                           for k,v in groupes.items())
        if references:
            rubriques.append(Rubrique(titre, references, note))

    ajouter("Classement et grilles indiciaires",
            {"CHAMP_APPLICATION","CLASSIFICATION","STRUCTURE_CARRIERE","TRAITEMENT_BASE",
             "NIVEAUX","GRILLES","ALLONGEMENT"}, note_enseignement)
    ajouter("Période d’initiation et début de carrière" if employe else
            "Service provisoire et nomination définitive",
            {"DUREE_SERVICE_PROVISOIRE","ECHELON_SERVICE_PROVISOIRE",
             "NOMINATION_DEFINITIVE","CALCUL_NOMINATION_DEFINITIVE","REDUCTION_SERVICE_PROVISOIRE"},
            "Réduction saisie manuellement ; admissibilité individuelle non contrôlée.")
    ajouter("Bonification d’ancienneté et computation",
            {"BONIFICATION","BONIFICATION_REPORT","BONIFICATION_SERVICE_PROVISOIRE",
             "ECHELON_DEBUT","GRADE_COMPUTATION","TRAITEMENT_INITIAL"},
            "Début fictif : convention de calcul à partir du total des mois retenus.")
    ajouter("Avancements en échelon",
            {"ECHELON_PREMIER","ECHELON_PERIODIQUE"},
            "Cadence appliquée par assimilation au régime des fonctionnaires ; renvoi précis à confirmer."
            if employe and not enseignement else "")
    ajouter("Avancements en grade et classement",
            {"AVANCEMENT_GENERAL","PROMOTION_SUPERIEUR","DELAI_GENERAL_12_MOIS",
             "DELAI_MINIMAL_GRADE","ANNEES_GRADE","CLASSEMENT_GRADE","ANCIENNETE_ECHELON"},
            "Classement et simultanéité : méthode de calcul retenue pour la simulation." +
            (" Les grades 15 et 16 sont des avancements en traitement assimilés à des promotions "
             "pour l’art. 6bis du statut uniquement. Le délai minimal général de 12 mois "
             "entre avancements s’applique, sans délai supplémentaire de 36 mois." if enseignement and not employe else
             " Le délai minimal de 12 mois est conservé comme convention de simulation ; "
             "l’art. 77 (2) ne le prévoit pas expressément." if enseignement else ""))
    ajouter("Examens et formations",
            {"EXAMEN_PROMOTION","EXAMEN_CARRIERE","DISPENSE_EXAMEN_50",
             "DEUXIEME_EXAMEN","FORMATION"} if any(
                l["regle_id"] in {"EXAMEN_PROMOTION","EXAMEN_CARRIERE","DEUXIEME_EXAMEN"}
                and l["grade_destination"] for l in eligibles) else {"FORMATION"},
            ("Enseignement : 12 jours de formation continue, sans cycle de management public. "
             if enseignement and not employe else
             "Enseignement : aucun examen de carrière requis. " if enseignement else "") +
            "Les conditions présumées remplies ne sont pas vérifiées administrativement." +
            (" Rang utile présumé si deuxième examen renseigné." if c=="C2bis_TRANSPORT" else ""))
    ajouter("Report des dates",
            {"REPORT_DATE_CONDITION","DATE_DISPENSE_EXAMEN_50"},
            "Interprétation métier : premier du mois calendaire conservé, sinon mois suivant.")
    ajouter("Supplément personnel à 55 ans",
            {"SUPPLEMENT_55_ANS","SUPPLEMENT_EXAMEN","SUPPLEMENT_REPORT_55"},
            "La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen requis."
            if ref.examen_requis(d) else "")
    return tuple(rubriques)
