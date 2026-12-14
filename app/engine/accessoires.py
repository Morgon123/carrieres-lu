"""Supplément personnel à 55 ans (règles fournies par l'utilisateur).
Couche de présentation/calcul des accessoires; aucun changement au classement de base.
"""
from dataclasses import dataclass
from datetime import date, timedelta

from app.engine.calcul import Dossier, Evenement, Referentiel, Resultat, Situation, ajouter_mois, reporter


@dataclass(frozen=True)
class LigneTraitement:
    evenement: Evenement
    prime: int = 0


def ordre_grades(ref: Referentiel, c: str) -> list[str]:
    g = ref.carrieres[c]["grade_computation"]
    grades = [g]
    while (c, g) in ref.transitions:
        g = ref.transitions[c, g].destination
        grades.append(g)
    return grades


def supplement_55(d: Dossier, r: Resultat, ref: Referentiel):
    """Renvoie le tableau enrichi et les hypothèses propres au supplément."""
    c = r.carriere_id
    grades = ordre_grades(ref, c)
    age = ajouter_mois(d.naissance.replace(day=1), 55 * 12 + 1)
    douze_ans = ajouter_mois(r.nomination_definitive, 144)
    examen = reporter(d.examen) if d.examen else None
    formation = reporter(d.formation_12) if d.formation_12 else None
    extension_transport = date(2022, 5, 1)
    examen_requis = any(t.examen for (cid, _), t in ref.transitions.items() if cid == c)
    hypotheses = set()
    if d.est_employe:
        hypotheses.add("Supplément à 55 ans simulé selon les règles communes indiquées ; base conventionnelle propre aux employés à confirmer.")
    dispense = False

    def montant(s: Situation, jour: date) -> int:
        if jour < age or jour < r.nomination_definitive:
            return 0
        if examen_requis and not dispense:
            if d.examen_non_reussi or (examen and jour < examen):
                return 0
        if c == "C2bis_TRANSPORT" and s.grade == "7":
            if jour < max(douze_ans, extension_transport) or (formation and jour < formation):
                return 0
            cible = "7bis"
            if formation is None:
                hypotheses.add("Supplément 55 ans — formation de 12 jours supposée accomplie pour l'agent de transport.")
        elif s.grade == grades[-3]:
            cible = grades[-2]
        elif s.grade in grades[-2:]:
            cible = grades[-1]
        else:
            return 0
        points = max(0, ref.grilles[c, cible][-1] - s.points)
        if points and examen_requis and not dispense and examen is None:
            hypotheses.add("Supplément 55 ans — examen de promotion supposé réussi.")
        return points

    lignes = [LigneTraitement(e) for e in r.computation]
    par_date = {}
    for e in r.carriere:
        if e.nature not in ("NOMINATION_PROVISOIRE", "INITIATION_DEUXIEME_ANNEE"):
            par_date.setdefault(e.date, []).append(e)
    seuils = {age}
    if examen:
        seuils.add(examen)
    if c == "C2bis_TRANSPORT":
        seuils.update((douze_ans, extension_transport))
        if formation:
            seuils.add(formation)

    situation = None
    precedent = 0
    for jour in sorted(set(par_date) | seuils):
        evenements = par_date.get(jour, [])
        # Lors d'une coïncidence, montrer les classements dans l'ordre choisi
        # par le moteur, puis la prise d'effet indépendante du supplément.
        date_conditions = jour - timedelta(days=1) if jour in seuils else jour
        for e in evenements:
            situation = e.situation
            if "Dispense examen à 50 ans" in e.detail:
                dispense = True
            precedent = montant(situation, date_conditions)
            lignes.append(LigneTraitement(e, precedent))
        if situation is None or jour not in seuils:
            continue
        nouveau = montant(situation, jour)
        if nouveau != precedent:
            ordre = evenements[-1].ordre + 1 if evenements else 1
            nature = "SUPPLEMENT_55_ANS"
            detail = "55 ans" if jour == age else "Conditions du supplément remplies"
            lignes.append(LigneTraitement(Evenement(jour, ordre, nature, situation, detail), nouveau))
            precedent = nouveau
    return tuple(lignes), tuple(sorted(hypotheses))
