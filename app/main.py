"""Interface web de Carrières LU. Aucune persistance des dossiers."""
from datetime import date
from pathlib import Path
import re
import os
import base64
import binascii
from secrets import compare_digest

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.engine.calcul import Dossier, ErreurCalcul, Periode, Referentiel, ajouter_mois, calculer, reporter, valider

from app.engine.accessoires import supplement_55
from app.export_excel import exporter_fiche, remarques
from app.export_pdf import exporter_pdf
from app.terminologie import termes, libelles_fin, AVERTISSEMENT
from app.bases_legales import bases_legales, NOTE_BASES

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Carrières LU", docs_url=None, redoc_url=None, openapi_url=None)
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


@app.middleware("http")
async def confidentialite(request, call_next):
    utilisateur = os.getenv("CARRIERES_USER", "")
    mot_de_passe = os.getenv("CARRIERES_PASSWORD", "")
    railway = bool(os.getenv("RAILWAY_PROJECT_ID") or os.getenv("RAILWAY_ENVIRONMENT_ID"))
    protection = bool(railway or utilisateur or mot_de_passe)
    if protection and (not utilisateur or not mot_de_passe):
        response = PlainTextResponse("Configuration d'accès manquante.", status_code=503)
    elif protection and request.url.path != "/health":
        attendu = (utilisateur + ":" + mot_de_passe).encode("utf-8")
        try:
            scheme, token = request.headers.get("authorization", "").split(" ", 1)
            valide = scheme.lower() == "basic" and compare_digest(
                base64.b64decode(token, validate=True), attendu)
        except (ValueError, binascii.Error):
            valide = False
        if valide:
            response = await call_next(request)
        else:
            response = PlainTextResponse("Authentification requise.", status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Carrieres LU", charset="UTF-8"'})
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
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
            p["employeur"].strip(),
            lire_date(p["debut"], f"Période {i} — début", True),
            lire_date(p["fin"], f"Période {i} — fin", True),
        ))
    return Dossier(
        nom=v["nom"].strip(), naissance=lire_date(v["naissance"], "Date de naissance", True),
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


def valider_dates_formulaire(d):
    """Contrôles de saisie supplémentaires, sur les dates originales."""
    # Valider d'abord les paramètres nécessaires au calcul de la date de début.
    valider(d, ref)
    t = termes(d.est_employe)
    definitive = ajouter_mois(d.nomination_provisoire, d.duree_service - d.reduction)
    debut_carriere = "au début de carrière" if d.est_employe else "à la nomination définitive"
    entree = "l’engagement" if d.est_employe else "la nomination provisoire"
    formation12 = ("Cycle de management public" if not d.est_employe
                   and d.sous_groupe_id.startswith("A1_") else "Formation 12 jours")
    for libelle, jour in (
        (t["examen"], d.examen), (formation12, d.formation_12),
        ("Formation 30 jours", d.formation_30),
        ("Deuxième examen de promotion", d.examen_2),
    ):
        if jour is not None and jour <= definitive:
            raise ErreurCalcul(f"{libelle} : la date doit être strictement postérieure {debut_carriere}.")
    if d.examen_2 is not None and d.examen is not None and d.examen_2 <= d.examen:
        raise ErreurCalcul("Deuxième examen de promotion : la date doit être strictement postérieure au premier examen de promotion.")
    if d.formation_30 is not None and d.formation_12 is not None and d.formation_30 <= d.formation_12:
        raise ErreurCalcul(f"Formation 30 jours : la date doit être strictement postérieure à la date d’accomplissement ({formation12}).")
    for i, p in enumerate(d.periodes, 1):
        if p.debut <= d.naissance:
            raise ErreurCalcul(f"Période {i} — début : la date doit être strictement postérieure à la date de naissance.")
        if p.fin >= d.nomination_provisoire:
            raise ErreurCalcul(f"Période {i} — fin : la date doit être strictement antérieure à {entree}.")


def page(request, v=None, resultat=None, dossier=None, erreur=None):
    v = v if v is not None else valeur_initiale()
    t = termes(v["statut"] == "EMPLOYE")
    dates_conditions = []
    if dossier:
        for libelle, d in (
            (t["examen"], dossier.examen),
            ("Cycle de management public" if resultat.carriere_id == "A1" else "Formation 12 jours",
             dossier.formation_12),
            ("Formation 30 jours", dossier.formation_30),
            ("Deuxième examen", dossier.examen_2),
        ):
            if d:
                dates_conditions.append((libelle, d, reporter(d)))
    developpement, hypotheses_accessoires = supplement_55(dossier, resultat, ref) if resultat else ((), ())
    return templates.TemplateResponse(
        request=request, name="index.html",
        context=dict(v=v, groupes=GROUPES, groupes_statut=GROUPES_STATUT, t=t, r=resultat, dossier=dossier, erreur=erreur,
                     natures=NATURES, fins=libelles_fin(FINS, v["statut"] == "EMPLOYE"), dates_conditions=dates_conditions,
                     sous_groupes=ref.sous_groupes, developpement=developpement,
                     hypotheses_accessoires=hypotheses_accessoires,
                     bases=bases_legales(dossier, resultat, ref) if resultat else (), note_bases=NOTE_BASES,
                     remarque=lambda e: remarques(e, resultat, ref, NATURES)),
        status_code=422 if erreur else 200,
    )


@app.get("/health", response_class=PlainTextResponse)
def health():
    return "OK"


@app.get("/", response_class=HTMLResponse)
def accueil(request: Request):
    return page(request)


@app.post("/imprimer")
@app.post("/exporter")
@app.post("/calculer", response_class=HTMLResponse)
async def calcul(request: Request):
    form = await request.form()
    v = valeur_initiale()
    for cle in v:
        if cle not in ("periodes", "examen_non_reussi"):
            v[cle] = str(form.get(cle, "FONCTIONNAIRE" if cle == "statut" else ""))
    v["examen_non_reussi"] = form.get("examen_non_reussi") == "1"
    employeurs = form.getlist("employeur")
    debuts = form.getlist("debut")
    fins = form.getlist("fin")
    if len(employeurs) != len(debuts) or len(debuts) != len(fins):
        return page(request, v, erreur="Les champs des périodes sont incomplets.")
    v["periodes"] = [dict(employeur=str(e), debut=str(a), fin=str(b))
                    for e, a, b in zip(employeurs, debuts, fins)]
    try:
        dossier = construire_dossier(v)
        valider_dates_formulaire(dossier)
        resultat = calculer(dossier, ref)
        t = termes(dossier.est_employe)
        fins = libelles_fin(FINS, dossier.est_employe)
        if request.url.path == "/imprimer":
            fichier = exporter_pdf(dossier, resultat, ref, NATURES, fins)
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
