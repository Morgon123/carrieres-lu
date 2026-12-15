"""Libellés propres aux deux statuts (les codes internes restent stables)."""

AVERTISSEMENT = (
    "Toutes les carrières sont établies selon les dispositions légales et réglementaires "
    "applicables au 1er août 2026, quelles que soient les dates saisies. "
    "Carrières LU n’est pas un programme officiel et est destiné exclusivement "
    "à des fins pédagogiques et de test."
)


def cycle_management_public(sous_groupe_id):
    """Le sous-groupe Enseignement suit la formation continue ordinaire."""
    return sous_groupe_id.startswith("A1_") and sous_groupe_id != "A1_ENSEIGNEMENT"


def termes(employe=False, sous_groupe_id=None):
    if employe:
        return {
            "statut": "Employé communal",
            "entree": "Engagement",
            "periode": "Période d’initiation",
            "debut": "Début de carrière",
            "groupe": "Groupe d’indemnité",
            "sous_groupe": "Sous-groupe d’indemnité",
            "examen": "Examen de carrière",
            "fiche": "Fiche d’indemnité",
            "initial": "de l’indemnité initiale",
            "avant_entree": "l’engagement",
            "avant_debut": "le début de carrière",
            "fichier": "Fiche_indemnite",
            "reference_55": ("Base : loi du 26.07.2023 relative à l’enseignement musical, art. 90. Dernier grade, 20 ans depuis le début de carrière et âge de 55 ans."
                             if sous_groupe_id and sous_groupe_id.endswith("_ENSEIGNEMENT") else
                             "Base : RGD du 28.07.2017 relatif aux employés communaux, art. 35. Dernier grade accessible, 20 ans depuis le début de carrière et âge de 55 ans. La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen de carrière."),
        }
    return {
        "statut": "Fonctionnaire communal",
        "entree": "Nomination provisoire",
        "periode": "Service provisoire",
        "debut": "Nomination définitive",
        "groupe": "Groupe de traitement",
        "sous_groupe": "Sous-groupe de traitement",
        "examen": "Examen de promotion",
        "fiche": "Fiche de traitement",
        "initial": "du traitement initial",
        "avant_entree": "la nomination provisoire",
        "avant_debut": "la nomination définitive",
        "fichier": "Fiche_de_traitement",
        "reference_55": ("Base : loi du 26.07.2023 relative à l’enseignement musical, art. 47 (6)."
                         if sous_groupe_id == "A1_ENSEIGNEMENT" else
                         "Base indiquée : RGD du 28.07.2017, art. 26 (8), et RGD du 25.03.2022 pour l'extension aux agents de transport. La dispense du second avancement à 50 ans ne vaut pas réussite de l’examen de promotion."),
    }


def libelles_evenements(natures, employe=False):
    if not employe:
        return natures
    return {**natures, "NOMINATION_PROVISOIRE": "Engagement",
            "INITIATION_DEUXIEME_ANNEE": "Deuxième année d’initiation",
            "NOMINATION_DEFINITIVE": "Début de carrière",
            "AVANCEMENT_GRADE": "Avancement", "PROMOTION": "Avancement"}


def libelles_fin(fins, employe=False):
    if not employe:
        return fins
    return {**fins, "EXAMEN_PROMOTION_NON_REUSSI":
            "Progression bloquée : examen de carrière non réussi."}
