"""Interface web de Carrières LU. Aucune persistance des dossiers."""
from datetime import date
from dataclasses import replace
from pathlib import Path
import re
import os
import base64
import binascii
import logging
from uuid import uuid4
from secrets import compare_digest
from hashlib import sha256

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.engine.calcul import Dossier, ErreurCalcul, Periode, Referentiel, calculer, reporter

from app.engine.accessoires import supplement_55
from app.export_excel import exporter_fiche, remarques
from app.export_pdf import exporter_pdf
from app.terminologie import termes, libelles_fin, AVERTISSEMENT, cycle_management_public
from app.bases_legales import bases_legales, NOTE_BASES
from app.validation_formulaire import erreurs_formulaire
from app.securite import ENTETES, mode_acces, lire_formulaire_borne, RequeteInvalide, origine_privee_valide
from app.ressources import garde
from app.proxy import configuration_proxy, adresse_client, quotas_clients
from app.publication import requete_publique_valide
from app.notice import configuration_notice

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Carrières LU", debug=False, docs_url=None, redoc_url=None, openapi_url=None)
LOG = logging.getLogger("uvicorn.error")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")
ref = Referentiel()

NATURES = {
    "DEBUT_FICTIF": "Début fictif de la carrière",
    "ECHELON_FICTIF": "Avancement en échelon (fictif)",
    "NOMINATION_PROVISOIRE": "Nomination provisoire",
    "NOMINATION_DEFINITIVE": "Nomination définitive",
    "AVANCEMENT_ECHELON": "Avancement en échelon",
    "AVANCEMENT_GRADE": "Avancement en traitement",
    "PROMOTION": "Promotion",
    "SUPPLEMENT_55_ANS": "",
}
FINS = {
    "PLAFOND_CARRIERE": "Dernier échelon du dernier grade atteint.",
    "EXAMEN_PROMOTION_NON_REUSSI": "Progression bloquée : examen de promotion non réussi.",
    "DEUXIEME_EXAMEN_NON_REUSSI": "Progression bloquée : deuxième examen de promotion non renseigné.",
}
GROUPES = {}
GROUPES_STATUT = {"FONCTIONNAIRE": {}, "EMPLOYE": {}}
for ident, row in ref.sous_groupes.items():
    option = {"id": ident, "libelle": row["libelle"]}
    GROUPES.setdefault(row["groupe"], []).append(option)
    statut = "EMPLOYE" if ident.startswith("E_") else "FONCTIONNAIRE"
    GROUPES_STATUT[statut].setdefault(row["groupe"], []).append(option)


def date_fr(d):
    return d.strftime("%d/%m/%Y") if d else "—"


templates.env.filters["date_fr"] = date_fr
templates.env.globals["avertissement"] = AVERTISSEMENT
# Une nouvelle version du JS/CSS ne doit jamais réutiliser une ancienne URL.
templates.env.globals["version_static"] = {
    nom: sha256((ROOT / "static" / nom).read_bytes()).hexdigest()[:12]
    for nom in ("formulaire.js", "style.css", "exports_locaux.js", "vendor/pdf-lib.min.js", "vendor/fflate.min.js")
    if (ROOT / "static" / nom).is_file()
}


@app.middleware("http")
async def confidentialite(request, call_next):
    utilisateur = os.getenv("CARRIERES_USER", "")
    mot_de_passe = os.getenv("CARRIERES_PASSWORD", "")
    mode = mode_acces()
    if (mode == "ferme" or configuration_proxy(mode) == "invalide"
            or (mode == "private" and (not utilisateur or not mot_de_passe))):
        response = PlainTextResponse("Configuration d'accès manquante.", status_code=503)
    elif mode == "public-beta" and not requete_publique_valide(request):
        response = PlainTextResponse("Origine de la demande non autorisée.", status_code=403)
    elif mode == "private" and request.url.path != "/health":
        attente = garde.echecs_auth.attente()
        if attente:
            # Aucun essai de mot de passe pendant le refroidissement global.
            response = PlainTextResponse("Trop de tentatives. Réessayez ultérieurement.",
                status_code=429, headers={"Retry-After": str(attente)})
        else:
            attendu = (utilisateur + ":" + mot_de_passe).encode("utf-8")
            try:
                autorisations = request.headers.getlist("authorization")
                if len(autorisations) != 1 or len(autorisations[0]) > 4096:
                    raise ValueError()
                scheme, token = autorisations[0].split(" ", 1)
                valide = scheme.lower() == "basic" and compare_digest(
                    base64.b64decode(token, validate=True), attendu)
            except (ValueError, binascii.Error):
                valide = False
            if valide:
                response = await call_next(request)
            else:
                garde.echecs_auth.accepter()
                response = PlainTextResponse("Authentification requise.", status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Carrieres LU", charset="UTF-8"'})
    else:
        response = await call_next(request)
    for cle, valeur in ENTETES.items():
        response.headers[cle] = valeur
    return response


def valeur_initiale():
    return dict(statut="FONCTIONNAIRE", nom="", naissance="", nomination_provisoire="", groupe="",
                sous_groupe_id="", duree_service="24", reduction="0", examen="",
                examen_non_reussi=False, formation_12="", formation_30="", examen_2="",
                periodes=[])


def lire_date(v, libelle, obligatoire=False):
    if not v and not obligatoire:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ErreurCalcul(f"{libelle} : date obligatoire ou invalide.")
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ErreurCalcul(f"{libelle} : date invalide.") from None


def lire_entier(v, libelle, defaut=None):
    if not v and defaut is not None:
        return defaut
    if not re.fullmatch(r"[0-9]{1,3}", v):
        raise ErreurCalcul(f"{libelle} : nombre entier attendu.")
    return int(v)


def lire_reduction(v):
    try:
        n = lire_entier(v, "Réduction", 0)
    except ErreurCalcul:
        raise ErreurCalcul("La réduction doit être un nombre entier compris entre 0 et 12 mois.") from None
    if not 0 <= n <= 12:
        raise ErreurCalcul("La réduction doit être un nombre entier compris entre 0 et 12 mois.")
    return n


def construire_dossier(v):
    groupe = v["groupe"]
    sous_groupe = v["sous_groupe_id"]
    statut = v["statut"]
    t = termes(statut == "EMPLOYE")
    if statut not in GROUPES_STATUT:
        raise ErreurCalcul("Sélectionnez un statut valide.")
    if groupe not in GROUPES_STATUT[statut] or sous_groupe not in {o["id"] for o in GROUPES_STATUT[statut][groupe]}:
        raise ErreurCalcul("Le groupe et le sous-groupe doivent correspondre au statut sélectionné.")
    if groupe not in GROUPES or sous_groupe not in ref.sous_groupes:
        raise ErreurCalcul("Sélectionnez un groupe et un sous-groupe de traitement.")
    if ref.sous_groupes[sous_groupe]["groupe"] != groupe:
        raise ErreurCalcul("Le sous-groupe ne correspond pas au groupe de traitement.")
    periodes = []
    for i, p in enumerate(v["periodes"], 1):
        periodes.append(Periode(
            p["employeur"].strip() or f"Période {i}",
            lire_date(p["debut"], f"Période {i} — début", True),
            lire_date(p["fin"], f"Période {i} — fin", True),
        ))
    return Dossier(
        nom=v["nom"].strip() or "Simulation sans nom", naissance=lire_date(v["naissance"], "Date de naissance", True),
        nomination_provisoire=lire_date(v["nomination_provisoire"], t["entree"], True),
        sous_groupe_id=sous_groupe,
        duree_service=lire_entier(v["duree_service"], "Durée — " + t["periode"]),
        reduction=lire_reduction(v["reduction"]),
        periodes=tuple(periodes),
        examen=lire_date(v["examen"], t["examen"]),
        examen_non_reussi=v["examen_non_reussi"],
        formation_12=lire_date(v["formation_12"], "Formation 12 jours"),
        formation_30=lire_date(v["formation_30"], "Formation 30 jours"),
        examen_2=lire_date(v["examen_2"], "Deuxième examen"),
    )


def page(request, v=None, resultat=None, dossier=None, erreur=None, erreurs_champs=None):
    v = v if v is not None else valeur_initiale()
    t = termes(v["statut"] == "EMPLOYE", v["sous_groupe_id"])
    dates_conditions = []
    if dossier:
        for libelle, d in (
            (t["examen"], dossier.examen),
            ("Cycle de management public" if cycle_management_public(dossier.sous_groupe_id) else "Formation 12 jours",
             dossier.formation_12),
            ("Formation 30 jours", dossier.formation_30),
            ("Deuxième examen", dossier.examen_2),
        ):
            if d:
                dates_conditions.append((libelle, d, reporter(d)))
    developpement, hypotheses_accessoires = supplement_55(dossier, resultat, ref) if resultat else ((), ())
    return templates.TemplateResponse(
        request=request, name="index.html",
        context=dict(v=v, groupes=GROUPES, groupes_statut=GROUPES_STATUT, t=t, r=resultat, dossier=dossier, erreur=erreur, erreurs_champs=erreurs_champs or {},
                     natures=NATURES, fins=libelles_fin(FINS, v["statut"] == "EMPLOYE"), dates_conditions=dates_conditions,
                     sous_groupes=ref.sous_groupes, developpement=developpement,
                     hypotheses_accessoires=hypotheses_accessoires,
                     bases=bases_legales(dossier, resultat, ref) if resultat else (), note_bases=NOTE_BASES,
                     remarque=lambda e: remarques(e, resultat, ref, NATURES)),
        status_code=422 if erreur or erreurs_champs else 200,
    )


@app.get("/health", response_class=PlainTextResponse)
def health():
    return "OK"


@app.get("/conditions-utilisation", response_class=HTMLResponse)
def conditions_utilisation_page(request: Request):
    return templates.TemplateResponse(request=request, name="conditions_utilisation.html", context={"public": mode_acces() == "public-beta"})


@app.get("/confidentialite", response_class=HTMLResponse)
def confidentialite_page(request: Request):
    mode = mode_acces()
    apercu = mode == "private" and os.getenv("CARRIERES_PRIVACY_PREVIEW") == "yes"
    if mode == "public-beta" or apercu:
        notice = configuration_notice()
        if notice is not None:
            return templates.TemplateResponse(request=request, name="notice_publique.html",
                                              context={"notice": notice, "apercu": apercu})
        if mode == "public-beta":
            return PlainTextResponse("Configuration de confidentialité manquante.", status_code=503)
    return templates.TemplateResponse(request=request, name="confidentialite.html", context={})


@app.get("/", response_class=HTMLResponse)
def accueil(request: Request):
    return page(request)


@app.post("/imprimer")
@app.post("/exporter")
@app.post("/calculer", response_class=HTMLResponse)
async def calcul(request: Request):
    # Le mode local sert également aux tests de régression. Les limites de
    # taille, de durée et de concurrence restent actives dans tous les modes.
    mode = mode_acces()
    if mode in ("private", "local") and not origine_privee_valide(request):
        return demande_refusee(request, 403, "Origine non autorisée",
            "Ouvrez directement Carrières LU avant de soumettre un formulaire.")
    if configuration_proxy(mode) == "railway-edge":
        try:
            adresse = adresse_client(request.headers)
        except ValueError:
            return demande_refusee(request, 400, "Adresse client indisponible",
                "La demande ne peut pas être traitée. Contactez le responsable du service si le problème persiste.")
        attente = quotas_clients.accepter(adresse)
        if attente:
            return demande_refusee(request, 429, "Trop de demandes",
                "Le quota de demandes est temporairement atteint.", attente)
    if mode != "local":
        attente = garde.requetes.accepter()
        if attente:
            return demande_refusee(request, 429, "Trop de demandes",
                "Le quota de demandes est temporairement atteint.", attente)
    with garde.place(garde.lectures) as disponible:
        if not disponible:
            return service_occupe(request)
        try:
            form = await lire_formulaire_borne(request)
        except RequeteInvalide as exc:
            return demande_refusee(request, exc.statut, "Formulaire non traité", str(exc))
    try:
        response = await garde.executer(traiter_formulaire, request, form)
    except Exception:
        # Certaines exceptions des bibliothèques d'export incluent des valeurs
        # saisies. Ne jamais journaliser leur message, traceback ou repr.
        incident = uuid4().hex[:12]
        LOG.error("Échec du traitement — incident %s", incident)
        return demande_refusee(request, 500, "Erreur interne",
            f"Une erreur interne est survenue. Référence : {incident}.")
    return response if response is not None else service_occupe(request)


def demande_refusee(request, statut, titre, message, attente=None):
    """Réponse sans données du formulaire ; HTML pour navigation, texte sinon."""
    headers = {"Retry-After": str(attente)} if attente else {}
    if any(part.split(";", 1)[0].strip().lower() == "text/html"
           for part in request.headers.get("accept", "").split(",")):
        return templates.TemplateResponse(request=request, name="demande_refusee.html",
            context=dict(titre=titre, message=message, attente=attente),
            status_code=statut, headers=headers)
    return PlainTextResponse(message, status_code=statut, headers=headers)


def service_occupe(request):
    return demande_refusee(request, 503, "Service momentanément occupé",
        "Un autre calcul ou export est en cours. Votre demande n'a pas été traitée.", 2)


def traiter_formulaire(request, form):
    v = valeur_initiale()
    for cle in v:
        if cle not in ("nom", "periodes", "examen_non_reussi"):
            v[cle] = str(form.get(cle, "FONCTIONNAIRE" if cle == "statut" else ""))
    v["examen_non_reussi"] = form.get("examen_non_reussi") == "1"
    # Aucun examen de carrière applicable aux employés de l’enseignement.
    if v["statut"] == "EMPLOYE" and v["sous_groupe_id"] in {"E_A1_ENSEIGNEMENT", "E_A2_ENSEIGNEMENT", "E_B1_ENSEIGNEMENT"}:
        v["examen"] = ""
        v["examen_non_reussi"] = False
    employeurs = form.getlist("employeur")
    debuts = form.getlist("debut")
    fins = form.getlist("fin")
    if (employeurs and len(employeurs) != len(debuts)) or len(debuts) != len(fins):
        return page(request, v, erreur="Les champs des périodes sont incomplets.")
    v["periodes"] = [dict(employeur="", debut=str(a), fin=str(b))
                    for a, b in zip(debuts, fins)]
    incomplets = form.getlist("champ_incomplet")
    if v["statut"] == "EMPLOYE" and v["sous_groupe_id"].endswith("_ENSEIGNEMENT"):
        incomplets = [c for c in incomplets if c != "examen"]
    erreurs = erreurs_formulaire(v, GROUPES_STATUT, incomplets)
    if erreurs:
        return page(request, v, erreurs_champs=erreurs)
    try:
        dossier = construire_dossier(v)
        resultat = calculer(dossier, ref)
        t = termes(dossier.est_employe, dossier.sous_groupe_id)
        fins = libelles_fin(FINS, dossier.est_employe)
        if request.url.path == "/imprimer":
            fichier = exporter_pdf(replace(dossier, nom=v["nom"].strip()), resultat, ref, NATURES, fins)
            return Response(fichier, media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="{t["fichier"]}.pdf"'})
        if request.url.path == "/exporter":
            fichier = exporter_fiche(dossier, resultat, ref, NATURES, fins)
            return Response(fichier, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": f'attachment; filename="{t["fichier"]}.xlsx"'})
        return page(request, v, resultat, dossier)
    except ErreurCalcul as exc:
        return page(request, v, erreur=str(exc))
    except (OverflowError, ValueError):
        return page(request, v, erreur="Les dates saisies dépassent les limites du calcul.")
