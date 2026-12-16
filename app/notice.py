"""Paramètres de la notice : aucun contact réel dans le dépôt.

Les valeurs sont du texte brut, jamais du HTML. Une configuration complète
ne prouve pas la conformité : l'exploitant doit valider les informations.
"""
from datetime import date
import os
import re
import unicodedata

CHAMPS = {
    "responsable": ("CARRIERES_PRIVACY_CONTROLLER", 200),
    "contact": ("CARRIERES_PRIVACY_EMAIL", 254),
    "destinataires": ("CARRIERES_PRIVACY_RECIPIENTS", 2000),
    "transferts": ("CARRIERES_PRIVACY_TRANSFERS", 2000),
    "journaux": ("CARRIERES_PRIVACY_RETENTION", 2000),
    "conservation_droits": ("CARRIERES_PRIVACY_RIGHTS_RETENTION", 1000),
    "date": ("CARRIERES_PRIVACY_DATE", 10),
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}\Z")


def texte_valide(valeur, limite):
    return bool(valeur and len(valeur) <= limite
                and all(unicodedata.category(c) not in ("Cc", "Cf", "Cs")
                        for c in valeur)
                and "<" not in valeur and ">" not in valeur
                and valeur.casefold() not in ("à confirmer", "à compléter", "todo", "tbd"))


def configuration_notice():
    notice = {}
    for cle, (variable, limite) in CHAMPS.items():
        valeur = os.getenv(variable, "").strip()
        if not texte_valide(valeur, limite):
            return None
        notice[cle] = valeur
    if not EMAIL.fullmatch(notice["contact"]):
        return None
    try:
        if date.fromisoformat(notice["date"]).isoformat() != notice["date"]:
            return None
    except ValueError:
        return None
    # Si un DPO est requis/désigné, renseigner ses coordonnées validées.
    dpo = os.getenv("CARRIERES_PRIVACY_DPO", "").strip()
    if dpo and not texte_valide(dpo, 500):
        return None
    notice["dpo"] = dpo
    return notice


def notice_approuvee():
    return (os.getenv("CARRIERES_PRIVACY_APPROVED") == "yes"
            and configuration_notice() is not None)
