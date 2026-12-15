"""Moteur de simulation statutaire, indépendant de l'interface et de l'export."""
from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from app.terminologie import cycle_management_public


class ErreurCalcul(ValueError):
    """Données invalides ou règle non applicable."""


def ajouter_mois(d: date, mois: int) -> date:
    if d.day != 1:
        raise ErreurCalcul("La date de référence doit être le premier du mois.")
    an, m = divmod(d.year * 12 + d.month - 1 + mois, 12)
    return date(an, m + 1, 1)


def reporter(d: date) -> date:
    premier = d.replace(day=1)
    return premier if d.day == 1 else ajouter_mois(premier, 1)


def duree_mois(debut: date, fin: date) -> int:
    if fin < debut:
        raise ErreurCalcul("La fin précède le début.")
    a, b = reporter(debut), reporter(fin)
    return (b.year - a.year) * 12 + b.month - a.month


@dataclass(frozen=True)
class Periode:
    employeur: str
    debut: date
    fin: date


@dataclass(frozen=True)
class PeriodeRetenue:
    periode: Periode
    debut_retenu: date
    fin_retenue: date
    mois: int
    automatique: bool = False


@dataclass(frozen=True)
class Dossier:
    nom: str
    naissance: date
    nomination_provisoire: date
    sous_groupe_id: str
    duree_service: int = 24
    reduction: int = 0
    periodes: tuple[Periode, ...] = ()
    examen: date | None = None
    examen_non_reussi: bool = False
    formation_12: date | None = None
    formation_30: date | None = None
    examen_2: date | None = None

    @property
    def est_employe(self) -> bool:
        return self.sous_groupe_id.startswith("E_")


@dataclass(frozen=True)
class Situation:
    grade: str
    echelon: int
    points: int


@dataclass(frozen=True)
class Evenement:
    date: date
    ordre: int
    nature: str
    situation: Situation
    detail: str = ""


@dataclass(frozen=True)
class Resultat:
    carriere_id: str
    sous_groupe_id: str
    nomination_definitive: date
    debut_fictif: date
    bonification_mois: int
    periodes: tuple[PeriodeRetenue, ...]
    computation: tuple[Evenement, ...]
    carriere: tuple[Evenement, ...]
    motif_fin: str
    hypotheses: tuple[str, ...]


@dataclass(frozen=True)
class Transition:
    destination: str
    nature: str
    mois_nomination: int | None
    mois_precedent: int | None
    formation: int | None
    examen: bool
    dispense_age: int | None
    examen_2: bool
    rang_utile: bool


class Referentiel:
    def __init__(self, dossier: Path | None = None):
        root = dossier or Path(__file__).resolve().parents[2] / "data"

        def lire(nom):
            with (root / nom).open(encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f, delimiter=";"))

        def entier(v):
            return int(v) if v else None

        def unique(rows, key):
            result = {}
            for row in rows:
                k = key(row)
                if k in result:
                    raise ErreurCalcul(f"Clé en double : {k}")
                result[k] = row
            return result

        self.carrieres = unique(lire("carrieres.csv"), lambda r: r["carriere_id"])
        self.sous_groupes = unique(lire("sous_groupes.csv"), lambda r: r["sous_groupe_id"])
        grades = unique(lire("grades.csv"), lambda r: (r["carriere_id"], r["grade"]))
        self.grilles = {}
        for (c, g), row in grades.items():
            if c not in self.carrieres:
                raise ErreurCalcul("Grade sans carrière.")
            self.grilles[c, g] = []
        for r in lire("echelons.csv"):
            self.grilles[r["carriere_id"], r["grade"]].append(
                (int(r["ordre"]), int(r["echelon"]), int(r["points_indiciaires"]))
            )
        for key, rows in self.grilles.items():
            rows.sort()
            if not rows or [x[0] for x in rows] != list(range(1, len(rows) + 1)):
                raise ErreurCalcul(f"Ordres d'échelon invalides : {key}")
            if [x[1] for x in rows] != list(range(1, len(rows) + 1)):
                raise ErreurCalcul(f"Numéros d'échelon invalides : {key}")
            points = tuple(x[2] for x in rows)
            if any(a >= b for a, b in zip(points, points[1:])):
                raise ErreurCalcul(f"Points non croissants : {key}")
            self.grilles[key] = points

        self.transitions = {}
        for r in lire("avancements.csv"):
            c, g, dest = r["carriere_id"], r["grade_origine"], r["grade_destination"]
            if (c, g) in self.transitions or (c, dest) not in grades or (c, g) not in grades:
                raise ErreurCalcul("Transition invalide ou dupliquée.")
            if int(grades[c, dest]["ordre"]) != int(grades[c, g]["ordre"]) + 1:
                raise ErreurCalcul("Transition non adjacente.")
            self.transitions[c, g] = Transition(
                dest, r["regle_id"], entier(r["mois_depuis_nomination"]),
                entier(r["mois_depuis_avancement_precedent"]),
                entier(r["jours_formation_min"]), r["examen_promotion_requis"] == "1",
                entier(r["age_dispense_examen_dernier_avancement"]),
                r["deuxieme_examen_requis"] == "1", r["rang_utile_requis"] == "1"
            )
        for c, params in self.carrieres.items():
            seq = sorted((int(row["ordre"]), g) for (cid, g), row in grades.items() if cid == c)
            if [o for o, _ in seq] != list(range(1, len(seq) + 1)) or not seq:
                raise ErreurCalcul(f"Ordres de grades invalides : {c}")
            if seq[0][1] != params["grade_computation"]:
                raise ErreurCalcul(f"Grade de computation invalide : {c}")
            for (_, g), (_, dest) in zip(seq, seq[1:]):
                if (c, g) not in self.transitions or self.transitions[c, g].destination != dest:
                    raise ErreurCalcul(f"Transition manquante : {c}/{g}")
            if (c, seq[-1][1]) in self.transitions:
                raise ErreurCalcul("Transition après le dernier grade.")
            for champ in ("echelon_service_provisoire", "echelon_base_traitement_initial"):
                self.situation(c, params["grade_computation"], int(params[champ]))
        for r in self.sous_groupes.values():
            if r["carriere_id"] not in self.carrieres or self.carrieres[r["carriere_id"]]["groupe"] != r["groupe"]:
                raise ErreurCalcul("Sous-groupe incohérent.")

    def transition(self, d, grade):
        """Transition effective, en tenant compte des exceptions de sous-groupe."""
        c = self.sous_groupes[d.sous_groupe_id]["carriere_id"]
        t = self.transitions.get((c, grade))
        if t and d.sous_groupe_id == "A1_ENSEIGNEMENT" and t.nature == "PROMOTION_SUPERIEUR":
            # Art. 37 : avancement en traitement, délai général de 12 mois.
            t = replace(t, nature="AVANCEMENT_GENERAL", mois_precedent=12)
        if t and d.est_employe and d.sous_groupe_id.endswith("_ENSEIGNEMENT"):
            # Art. 95 : avancements en grade, sans examen de carrière ni dispense à 50 ans.
            t = replace(t, nature="AVANCEMENT_GENERAL", examen=False, dispense_age=None)
        return t

    def examen_requis(self, d):
        c = self.sous_groupes[d.sous_groupe_id]["carriere_id"]
        return any(self.transition(d, g).examen for cid, g in self.transitions if cid == c)

    def situation(self, c, grade, echelon):
        grille = self.grilles[c, grade]
        if not 1 <= echelon <= len(grille):
            raise ErreurCalcul("Échelon inexistant.")
        return Situation(grade, echelon, grille[echelon - 1])

    def terminal(self, c, s):
        return s.echelon == len(self.grilles[c, s.grade])

    def echelon_suivant(self, c, s):
        return self.situation(c, s.grade, min(s.echelon + 1, len(self.grilles[c, s.grade])))

    def changement_grade(self, c, s, destination):
        terminal = self.terminal(c, s)
        seuil = s.points if terminal else self.echelon_suivant(c, s).points
        grille = self.grilles[c, destination]
        premier = next((i for i, p in enumerate(grille, 1) if p > seuil), None)
        if premier is None:
            raise ErreurCalcul("Aucun échelon strictement supérieur dans le grade de destination.")
        return self.situation(c, destination, min(premier + int(terminal), len(grille)))

    def simultane(self, c, s, destination):
        """Deux états successifs et ordre retenu. A prioritaire en cas d'égalité."""
        a1 = self.changement_grade(c, s, destination)
        a2 = self.echelon_suivant(c, a1)
        b1 = self.echelon_suivant(c, s)
        b2 = self.changement_grade(c, b1, destination)
        return ("GRADE_ECHELON", a1, a2) if a2.echelon >= b2.echelon else ("ECHELON_GRADE", b1, b2)


def valider(d: Dossier, ref: Referentiel) -> str:
    if not d.nom.strip():
        raise ErreurCalcul("Nom obligatoire.")
    entree = "l'engagement" if d.est_employe else "la nomination provisoire"
    if d.naissance >= d.nomination_provisoire:
        raise ErreurCalcul("L’engagement doit être strictement postérieur à la date de naissance." if d.est_employe else "La nomination provisoire doit être strictement postérieure à la date de naissance.")
    if d.nomination_provisoire.day != 1:
        raise ErreurCalcul(f"La date de {entree} doit être le premier du mois.")
    if type(d.duree_service) is not int or d.duree_service not in (24, 36):
        raise ErreurCalcul("Durée du service provisoire : 24 ou 36 mois.")
    if d.est_employe and d.duree_service != 24:
        raise ErreurCalcul("Durée normale de la période d’initiation : 24 mois.")
    if type(d.reduction) is not int or not 0 <= d.reduction <= 12:
        raise ErreurCalcul("La réduction doit être un nombre entier compris entre 0 et 12 mois.")
    if d.examen_non_reussi and d.examen is not None:
        raise ErreurCalcul("Examen non réussi et date de réussite incompatibles.")
    if d.sous_groupe_id not in ref.sous_groupes:
        raise ErreurCalcul("Sous-groupe inconnu.")
    c = ref.sous_groupes[d.sous_groupe_id]["carriere_id"]
    if d.examen_2 is not None and c != "C2bis_TRANSPORT":
        raise ErreurCalcul("Deuxième examen réservé aux agents de transport.")
    fin_precedente = None
    for p in sorted(d.periodes, key=lambda p: (p.debut, p.fin)):
        if not p.employeur.strip() or p.fin < p.debut:
            raise ErreurCalcul("Période incomplète ou dates inversées.")
        if p.fin > d.nomination_provisoire:
            raise ErreurCalcul(f"Période après {entree}.")
        # Intervalles semi-ouverts; un intervalle vide n'occupe aucune durée.
        if p.debut < p.fin:
            if fin_precedente is not None and p.debut < fin_precedente:
                raise ErreurCalcul("Chevauchement des périodes.")
            fin_precedente = p.fin
    return c


def bonification(d: Dossier):
    definitive = ajouter_mois(d.nomination_provisoire, d.duree_service - d.reduction)
    periodes = [(p, False) for p in sorted(d.periodes, key=lambda p: (p.debut, p.fin))]
    periodes.append((Periode("Période d’initiation" if d.est_employe else "Service provisoire", d.nomination_provisoire, definitive), True))
    retenues = tuple(PeriodeRetenue(p, reporter(p.debut), reporter(p.fin),
                                     duree_mois(p.debut, p.fin), auto)
                      for p, auto in periodes)
    total = sum(p.mois for p in retenues)
    return definitive, ajouter_mois(definitive, -total), total, retenues


def date_transition(t, d, definitive, precedent, dispense_utilisee):
    """Renvoie (date, justification) ou (None, cause du blocage)."""
    seuils = [definitive, precedent]
    if t.mois_nomination is not None:
        seuils.append(ajouter_mois(definitive, t.mois_nomination))
    if t.mois_precedent is not None:
        seuils.append(ajouter_mois(precedent, t.mois_precedent))
    base = max(seuils)
    notes = []
    examen = reporter(d.examen) if d.examen else None
    if t.dispense_age is not None:
        # Même report que les autres conditions : conserver le premier du mois.
        dispense = ajouter_mois(reporter(d.naissance), t.dispense_age * 12)
        if d.est_employe:
            dispense = max(dispense, ajouter_mois(definitive, 96))
        if d.examen_non_reussi or (examen is not None and max(base, dispense) < max(base, examen)):
            base = max(base, dispense)
            notes.append("Dispense examen à 50 ans")
        elif examen is not None:
            base = max(base, examen)
        else:
            notes.append("Examen de carrière supposé réussi" if d.est_employe
                         else "Examen de promotion supposé réussi")
    elif t.examen or dispense_utilisee:
        if d.examen_non_reussi:
            return None, "EXAMEN_PROMOTION_NON_REUSSI"
        if examen is not None:
            base = max(base, examen)
        else:
            notes.append("Examen de carrière supposé réussi" if d.est_employe
                         else "Examen de promotion supposé réussi")
    if t.formation:
        if t.formation not in (12, 30):
            raise ErreurCalcul("Condition de formation inconnue.")
        formation = d.formation_12 if t.formation == 12 else d.formation_30
        if formation:
            base = max(base, reporter(formation))
        else:
            notes.append("12 jours cycle de formation en management public supposés accomplis"
                         if t.formation == 12 and cycle_management_public(d.sous_groupe_id)
                         else f"{t.formation} jours de formation continue supposés accomplis")
    if t.examen_2 or t.rang_utile:
        if not d.examen_2:
            return None, "DEUXIEME_EXAMEN_NON_REUSSI"
        base = max(base, reporter(d.examen_2))
        if t.rang_utile:
            notes.append("Rang utile supposé satisfait")
    return base, "; ".join(notes)


def calculer(d: Dossier, ref: Referentiel | None = None) -> Resultat:
    ref = ref or Referentiel()
    c = valider(d, ref)
    definitive, fictif, total, periodes = bonification(d)
    params = ref.carrieres[c]
    grade = params["grade_computation"]
    s = ref.situation(c, grade, int(params["echelon_base_traitement_initial"]))
    computation, carriere = [], []

    def ajouter(liste, jour, nature, situation, detail=""):
        ordre = liste[-1].ordre + 1 if liste and liste[-1].date == jour else 1
        liste.append(Evenement(jour, ordre, nature, situation, detail))

    ajouter(computation, fictif, "DEBUT_FICTIF", s)
    prochain = None if ref.terminal(c, s) else ajouter_mois(fictif, 12)
    while prochain is not None and prochain < definitive:
        s = ref.echelon_suivant(c, s)
        ajouter(computation, prochain, "ECHELON_FICTIF", s)
        prochain = None if ref.terminal(c, s) else ajouter_mois(prochain, 24)

    provisoire = ref.situation(c, grade, int(params["echelon_service_provisoire"]))
    ajouter(carriere, d.nomination_provisoire, "NOMINATION_PROVISOIRE", provisoire)
    if d.est_employe and definitive > ajouter_mois(d.nomination_provisoire, 12):
        ajouter(carriere, ajouter_mois(d.nomination_provisoire, 12), "INITIATION_DEUXIEME_ANNEE", ref.situation(c, grade, 4))
    ajouter(carriere, definitive, "NOMINATION_DEFINITIVE", s)
    if prochain == definitive:
        s = ref.echelon_suivant(c, s)
        ajouter(carriere, definitive, "AVANCEMENT_ECHELON", s)
        prochain = None if ref.terminal(c, s) else ajouter_mois(definitive, 24)

    precedent = definitive
    dispense_utilisee = False
    motif = "PLAFOND_CARRIERE"
    hypotheses = []
    while True:
        t = ref.transition(d, s.grade)
        date_grade, detail = date_transition(t, d, definitive, precedent, dispense_utilisee) if t else (None, "")
        if prochain is None and date_grade is None:
            motif = detail if t else "PLAFOND_CARRIERE"
            break
        if prochain is not None and (date_grade is None or prochain < date_grade):
            jour = prochain
            s = ref.echelon_suivant(c, s)
            ajouter(carriere, jour, "AVANCEMENT_ECHELON", s)
            prochain = None if ref.terminal(c, s) else ajouter_mois(jour, 24)
            continue
        jour = date_grade
        nature = "AVANCEMENT_GRADE" if t.nature == "AVANCEMENT_GENERAL" else "PROMOTION"
        if detail:
            hypotheses.extend(n for n in detail.split("; ") if "supposé" in n)
        if "Dispense examen" in detail:
            dispense_utilisee = True
        if prochain == jour:
            ordre, inter, final = ref.simultane(c, s, t.destination)
            if ordre == "GRADE_ECHELON":
                ajouter(carriere, jour, nature, inter, detail)
                ajouter(carriere, jour, "AVANCEMENT_ECHELON", final,
                        "Sans effet — dernier échelon atteint" if inter == final else "")
            else:
                ajouter(carriere, jour, "AVANCEMENT_ECHELON", inter)
                ajouter(carriere, jour, nature, final, detail)
            s = final
            prochain = None if ref.terminal(c, s) else ajouter_mois(jour, 24)
        else:
            s = ref.changement_grade(c, s, t.destination)
            ajouter(carriere, jour, nature, s, detail)
            if ref.terminal(c, s):
                prochain = None
            elif prochain is None:
                prochain = ajouter_mois(jour, 24)
        precedent = jour
    return Resultat(c, d.sous_groupe_id, definitive, fictif, total, periodes,
                    tuple(computation), tuple(carriere), motif, tuple(dict.fromkeys(hypotheses)))
