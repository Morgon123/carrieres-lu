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
    vingt_ans = ajouter_mois(r.nomination_definitive, 240) if d.est_employe else None
    examen = reporter(d.examen) if d.examen else None
    formation = reporter(d.formation_12) if d.formation_12 else None
    extension_transport = date(2022, 5, 1)
    examen_requis = any(t.examen for (cid, _), t in ref.transitions.items() if cid == c)
    hypotheses = set()
    grade_dispense = next((t.destination for (cid, _), t in ref.transitions.items()
                          if cid == c and t.dispense_age is not None), None)
    dispense = False

    def montant(s: Situation, jour: date) -> int:
        if jour < age or jour < r.nomination_definitive:
            return 0
        if examen_requis and not dispense:
            if d.examen_non_reussi or (examen and jour < examen):
                return 0
        if d.est_employe:
            if jour < vingt_ans:
                return 0
            # Le dernier grade accessible dépend de la réussite effective
            # de l'examen à cette date, non d'une réussite future.
            examen_acquis = not examen_requis or (
                not d.examen_non_reussi and (examen is None or jour >= examen))
            if examen_acquis:
                cible = grades[-1]
            elif dispense and grade_dispense:
                cible = grade_dispense
            else:
                return 0
            if s.grade != cible:
                return 0
        elif c == "C2bis_TRANSPORT" and s.grade == "7":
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
            hypotheses.add("Supplément 55 ans — examen de carrière supposé réussi." if d.est_employe
                           else "Supplément 55 ans — examen de promotion supposé réussi.")
        return points

    lignes = [LigneTraitement(e) for e in r.computation]
    par_date = {}
    for e in r.carriere:
        if e.nature not in ("NOMINATION_PROVISOIRE", "INITIATION_DEUXIEME_ANNEE"):
            par_date.setdefault(e.date, []).append(e)
    seuils = {age}
    if vingt_ans is not None:
        seuils.add(vingt_ans)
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
            if nouveau == 0:
                detail = "Fin du supplément à 55 ans"
            elif jour == age:
                detail = "55 ans"
            elif jour == vingt_ans:
                detail = "20 ans de service — supplément à 55 ans"
            else:
                detail = "Conditions du supplément remplies"
            lignes.append(LigneTraitement(Evenement(jour, ordre, nature, situation, detail), nouveau))
            precedent = nouveau
    return tuple(lignes), tuple(sorted(hypotheses))
