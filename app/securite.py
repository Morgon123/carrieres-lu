"""Première étape de durcissement avant la publication.

Le mode public reste volontairement fermé jusqu'à la validation des autres
mesures (limitation de débit, concurrence, confidentialité et déploiement).
"""
import os
import asyncio
import re
from collections import Counter
from urllib.parse import parse_qsl
from starlette.datastructures import FormData
from starlette.requests import ClientDisconnect
from fastapi.responses import PlainTextResponse
from app.publication import configuration_publique_valide

MAX_CORPS = 64 * 1024
MAX_CHAMPS = 600
MAX_PERIODES = 100
MAX_TEXTE = 200
DELAI_LECTURE = 5
CHAMPS_UNIQUES = frozenset({
    "statut", "nom", "naissance", "nomination_provisoire", "groupe",
    "sous_groupe_id", "duree_service", "reduction", "examen",
    "examen_non_reussi", "formation_12", "formation_30", "examen_2",
})
CHAMPS_REPETABLES = frozenset({"employeur", "debut", "fin", "champ_incomplet"})
# Caractères de contrôle et non-caractères XML qui peuvent faire échouer XLSX/PDF.
CONTROLES = re.compile(r"[\x00-\x1f\x7f-\x9f\ufffe\uffff]")
POURCENT_INVALIDE = re.compile(rb"%(?![0-9a-fA-F]{2})")


def origine_privee_valide(request):
    """Refuser les POST intersites du navigateur, sans casser les clients HTTP."""
    sites = request.headers.getlist("sec-fetch-site")
    origines = request.headers.getlist("origin")
    if sites and sites != ["same-origin"]:
        return False
    if not origines:
        return True
    if origines == ["null"]:
        return sites == ["same-origin"]
    # Uvicorn ne fait pas confiance aux en-têtes proxy. En hébergement Railway,
    # le navigateur accède au domaine via HTTPS, même si le lien interne est HTTP.
    scheme = "https" if (os.getenv("RAILWAY_PROJECT_ID") or os.getenv("RAILWAY_ENVIRONMENT_ID")) else request.url.scheme
    hosts = request.headers.getlist("host")
    return len(hosts) == 1 and origines == [scheme + "://" + hosts[0]]


ENTETES = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        "img-src 'self'; font-src 'self'; connect-src 'self'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'"
    ),
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    "X-Robots-Tag": "noindex, nofollow",
}


def mode_acces():
    """Conserver les déploiements privés existants ; ne jamais ouvrir Railway par défaut."""
    heberge = bool(os.getenv("RAILWAY_PROJECT_ID") or os.getenv("RAILWAY_ENVIRONMENT_ID"))
    identifiants = bool(os.getenv("CARRIERES_USER") or os.getenv("CARRIERES_PASSWORD"))
    mode = os.getenv("CARRIERES_MODE", "private" if heberge or identifiants else "local")
    if mode == "private":
        return mode
    if mode == "local" and not heberge and not identifiants:
        return mode
    if mode == "public-beta" and configuration_publique_valide():
        return mode
    # Inconnu, local sur Railway, ou public encore non autorisé.
    return "ferme"


class RequeteInvalide(ValueError):
    def __init__(self, statut, message):
        super().__init__(message)
        self.statut = statut


async def lire_formulaire_borne(request):
    """Limiter la durée totale de lecture, pas seulement les intervalles entre blocs."""
    try:
        return await asyncio.wait_for(_lire_formulaire(request), timeout=DELAI_LECTURE)
    except asyncio.TimeoutError:
        raise RequeteInvalide(408, "Délai de réception du formulaire dépassé.") from None


async def _lire_formulaire(request):
    """Accepter uniquement les formulaires URL-encodés, sans fichiers ni corps illimité."""
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/x-www-form-urlencoded":
        raise RequeteInvalide(415, "Format de formulaire non accepté.")
    taille = request.headers.get("content-length")
    if taille is not None:
        try:
            n = int(taille)
            if n < 0:
                raise ValueError()
        except ValueError:
            raise RequeteInvalide(400, "Taille de requête invalide.") from None
        if n > MAX_CORPS:
            raise RequeteInvalide(413, "Le formulaire dépasse la taille maximale autorisée.")
    corps = bytearray()
    try:
        async for bloc in request.stream():
            if len(corps) + len(bloc) > MAX_CORPS:
                raise RequeteInvalide(413, "Le formulaire dépasse la taille maximale autorisée.")
            corps.extend(bloc)
    except ClientDisconnect:
        raise RequeteInvalide(400, "Requête interrompue.") from None
    try:
        if POURCENT_INVALIDE.search(corps):
            raise ValueError()
        champs = parse_qsl(corps.decode("utf-8"), keep_blank_values=True,
                           max_num_fields=MAX_CHAMPS, errors="strict")
    except (UnicodeError, ValueError):
        raise RequeteInvalide(400, "Formulaire invalide ou trop de champs.") from None
    if any(len(cle) > 80 or len(valeur) > MAX_TEXTE for cle, valeur in champs):
        raise RequeteInvalide(422, "Un champ dépasse la longueur maximale autorisée.")
    comptes = Counter(cle for cle, _ in champs)
    if any(cle not in CHAMPS_UNIQUES | CHAMPS_REPETABLES for cle in comptes):
        raise RequeteInvalide(400, "Champ de formulaire inconnu.")
    if any(comptes[cle] > 1 for cle in CHAMPS_UNIQUES):
        raise RequeteInvalide(400, "Champ de formulaire en double.")
    if any(CONTROLES.search(valeur) for _, valeur in champs):
        raise RequeteInvalide(422, "Un champ contient des caractères de contrôle non acceptés.")
    # Les anciens clients peuvent encore transmettre des champs vides.
    # Aucun identifiant non vide n'est accepté, même en mode local/privé.
    if any(cle in ("nom", "employeur") and valeur.strip() for cle, valeur in champs):
        raise RequeteInvalide(422, "Les noms et employeurs doivent rester sur votre appareil.")
    formulaire = FormData(champs)
    if any(len(formulaire.getlist(cle)) > MAX_PERIODES for cle in ("employeur", "debut", "fin")):
        raise RequeteInvalide(422, f"Le nombre de périodes est limité à {MAX_PERIODES}.")
    return formulaire
