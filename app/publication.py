"""Préparation de la bêta publique : verrou de publication dans le code."""
import os
import re
from app.notice import notice_approuvee

# Ne jamais changer ce verrou sans revue explicite de la sécurité,
# de la notice de confidentialité et des contrôles Railway.
PUBLICATION_AUTORISEE = False

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_DOMAINE = re.compile(rf"{_LABEL}(?:\.{_LABEL})+\Z")


def domaine_public():
    domaine = os.getenv("CARRIERES_PUBLIC_HOST", "")
    if len(domaine) <= 253 and _DOMAINE.fullmatch(domaine):
        return domaine
    return None


def configuration_publique_valide():
    """Un service distinct, sans identifiants hérités et avec quota obligatoire."""
    environnement = os.getenv("RAILWAY_ENVIRONMENT_ID", "")
    service = os.getenv("RAILWAY_SERVICE_ID", "")
    return bool(
        PUBLICATION_AUTORISEE
        and os.getenv("CARRIERES_MODE") == "public-beta"
        and os.getenv("RAILWAY_PROJECT_ID")
        and environnement and service
        and environnement == os.getenv("CARRIERES_PUBLIC_ENVIRONMENT_ID")
        and service == os.getenv("CARRIERES_PUBLIC_SERVICE_ID")
        and os.getenv("CARRIERES_PROXY") == "railway-edge"
        and not os.getenv("CARRIERES_USER")
        and not os.getenv("CARRIERES_PASSWORD")
        and domaine_public()
        and notice_approuvee()
    )


def requete_publique_valide(request):
    """Limiter l'origine des POST navigateur, sans prétendre authentifier le proxy."""
    domaine = domaine_public()
    # Railway healthcheck utilise un Host distinct. Ne pas traiter de dossier.
    if request.method == "GET" and request.url.path == "/health":
        return True
    if not domaine or request.headers.getlist("host") != [domaine]:
        return False
    if request.method == "POST":
        origines = request.headers.getlist("origin")
        sites = request.headers.getlist("sec-fetch-site")
        if sites and sites != ["same-origin"]:
            return False
        # Referrer-Policy: no-referrer peut produire Origin: null pour
        # un formulaire natif. Exiger alors la preuve navigateur same-origin.
        if origines != ["https://" + domaine] and not (
                origines in ([], ["null"]) and sites == ["same-origin"]):
            return False
    return True
