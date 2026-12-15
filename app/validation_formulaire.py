"""Contrôles du formulaire : toutes les erreurs de saisie en une seule passe.

Les dates comparées sont les dates civiles saisies, avant report mensuel.
Le moteur conserve ses propres contrôles de cohérence.
"""
from datetime import date
import re
from app.engine.calcul import ajouter_mois
from app.terminologie import termes, cycle_management_public

MESSAGE_REDUCTION = "La réduction doit être un nombre entier compris entre 0 et 12 mois."


def erreurs_formulaire(v, groupes_statut, incomplets=()):
    erreurs = {}
    employe = v["statut"] == "EMPLOYE"
    t = termes(employe)
    entree = "l’engagement" if employe else "la nomination provisoire"
    definitive = "au début de carrière" if employe else "à la nomination définitive"
    formation12 = ("Cycle de management public" if cycle_management_public(v["sous_groupe_id"])
                   else "Formation 12 jours")
    incomplets = set(incomplets)

    def ajouter(champ, message):
        erreurs.setdefault(champ, [])
        if message not in erreurs[champ]:
            erreurs[champ].append(message)

    def lire_date(champ, valeur, libelle, obligatoire=False):
        if not valeur and not obligatoire and champ not in incomplets:
            return None
        try:
            if champ in incomplets or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valeur):
                raise ValueError()
            return date.fromisoformat(valeur)
        except ValueError:
            ajouter(champ, f"{libelle} : saisissez une date complète et valide.")
            return None

    if not v["nom"].strip():
        ajouter("nom", "Nom et prénom : champ obligatoire.")
    groupes = groupes_statut.get(v["statut"], {})
    if v["statut"] not in groupes_statut:
        ajouter("statut", "Sélectionnez un statut valide.")
    if v["groupe"] not in groupes:
        ajouter("groupe", "Sélectionnez un groupe correspondant au statut.")
    elif v["sous_groupe_id"] not in {o["id"] for o in groupes[v["groupe"]]}:
        ajouter("sous_groupe_id", "Sélectionnez un sous-groupe correspondant au groupe et au statut.")

    naissance = lire_date("naissance", v["naissance"], "Date de naissance", True)
    provisoire = lire_date("nomination_provisoire", v["nomination_provisoire"], t["entree"], True)
    if naissance and provisoire and provisoire <= naissance:
        ajouter("nomination_provisoire", (
            "L’engagement doit être strictement postérieur à la date de naissance." if employe else
            "La nomination provisoire doit être strictement postérieure à la date de naissance."))
    if provisoire and provisoire.day != 1:
        ajouter("nomination_provisoire", f"{t['entree']} : la date doit être le premier jour du mois.")

    duree = int(v["duree_service"]) if v["duree_service"] in ("24","36") else None
    if duree is None or (employe and duree != 24):
        ajouter("duree_service", "Durée : 24 mois." if employe else "Durée : 24 ou 36 mois.")
    red = v["reduction"]
    reduction = int(red or "0") if re.fullmatch(r"[0-9]{0,3}",red) else None
    if "reduction" in incomplets or reduction is None or not 0 <= reduction <= 12:
        ajouter("reduction", MESSAGE_REDUCTION)
        reduction = None

    debut_carriere = None
    if provisoire and provisoire.day == 1 and duree is not None and reduction is not None:
        try:
            debut_carriere = ajouter_mois(provisoire, duree-reduction)
        except (OverflowError, ValueError):
            ajouter("nomination_provisoire", "La date calculée dépasse les limites du calcul.")

    dates = {}
    for champ, libelle in (
        ("examen",t["examen"]), ("examen_2","Deuxième examen de promotion"),
        ("formation_12",formation12), ("formation_30","Formation 30 jours"),
    ):
        jour = lire_date(champ,v[champ],libelle)
        dates[champ] = jour
        if jour and debut_carriere and jour <= debut_carriere:
            ajouter(champ, f"{libelle} : la date doit être strictement postérieure {definitive}.")
    if v["examen_non_reussi"] and dates["examen"]:
        ajouter("examen", "Examen non réussi et date de réussite incompatibles.")
    if dates["examen_2"] and v["sous_groupe_id"] != "C2bis_TRANSPORT":
        ajouter("examen_2","Deuxième examen réservé aux agents de transport.")
    if dates["examen_2"] and dates["examen"] and dates["examen_2"] <= dates["examen"]:
        ajouter("examen_2","Deuxième examen de promotion : la date doit être strictement postérieure au premier examen de promotion.")
    if dates["formation_30"] and dates["formation_12"] and dates["formation_30"] <= dates["formation_12"]:
        ajouter("formation_30",f"Formation 30 jours : la date doit être strictement postérieure à la date d’accomplissement ({formation12}).")

    periodes = []
    for i, p in enumerate(v["periodes"],1):
        a,b = f"debut_{i}",f"fin_{i}"
        if not p["employeur"].strip():
            ajouter(f"employeur_{i}", f"Période {i} — employeur : champ obligatoire.")
        debut = lire_date(a,p["debut"],f"Période {i} — début",True)
        fin = lire_date(b,p["fin"],f"Période {i} — fin",True)
        if debut and naissance and debut <= naissance:
            ajouter(a,f"Période {i} — début : la date doit être strictement postérieure à la date de naissance.")
        if debut and provisoire and debut >= provisoire:
            ajouter(a,f"Période {i} — début : la date doit être strictement antérieure à {entree}.")
        if fin and provisoire and fin >= provisoire:
            ajouter(b,f"Période {i} — fin : la date doit être strictement antérieure à {entree}.")
        if debut and fin:
            if fin < debut:
                ajouter(b,f"Période {i} — fin : la fin ne peut pas précéder le début.")
            elif debut < fin:
                periodes.append((debut,fin,i))
    # Même règle d'intervalles semi-ouverts que le moteur, sans tenir compte
    # de l'ordre de saisie. Les intervalles de durée nulle ne se chevauchent pas.
    fin_precedente = None
    i_precedent = None
    for debut,fin,i in sorted(periodes):
        if fin_precedente and debut < fin_precedente:
            ajouter(f"debut_{i}",f"Période {i} — chevauchement avec la période {i_precedent}.")
        if fin_precedente is None or fin > fin_precedente:
            fin_precedente,i_precedent = fin,i
    return erreurs
