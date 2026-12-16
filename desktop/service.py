"""Adaptateur de calcul local : indépendant de Qt, de SQLite et du web."""
from dataclasses import dataclass, asdict
from datetime import date
import re
from app.engine.calcul import Dossier, ErreurCalcul, Periode, Referentiel, calculer
from app.engine.accessoires import supplement_55
from app.validation_formulaire import erreurs_formulaire
from app.terminologie import termes, libelles_fin
from app.export_excel import exporter_fiche, remarques, ECHELONS
from app.export_pdf import exporter_pdf
from app.bases_legales import bases_legales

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

def groupes_statut(ref):
    groupes = {"FONCTIONNAIRE": {}, "EMPLOYE": {}}
    for ident, row in ref.sous_groupes.items():
        statut = "EMPLOYE" if ident.startswith("E_") else "FONCTIONNAIRE"
        groupes[statut].setdefault(row["groupe"], []).append(
            {"id": ident, "libelle": row["libelle"]})
    return groupes


def valeurs_initiales():
    return dict(statut="FONCTIONNAIRE", matricule="", nom="", prenom="", naissance="", nomination_provisoire="",
                groupe="", sous_groupe_id="", duree_service="24", reduction="0",
                examen="", examen_non_reussi=False, examen_2="", formation_12="",
                formation_30="", periodes=[])


def texte_local(s):
    if len(s) > 200 or re.search(r"[\x00-\x1f\x7f-\x9f\ufffe\uffff]", s):
        raise ErreurCalcul("Libellé invalide : 200 caractères maximum, sans caractères de contrôle.")
    return s.strip()


def identite_valide(v):
    matricule = v["matricule"]
    if not isinstance(matricule, str) or not re.fullmatch(r"[0-9]{13}", matricule):
        raise ErreurCalcul("Matricule : exactement 13 chiffres obligatoires.")
    nom, prenom = texte_local(v["nom"]), texte_local(v["prenom"])
    if not nom or not prenom or len(nom)>100 or len(prenom)>100 or len(nom)+len(prenom)>199:
        raise ErreurCalcul("Nom et prénom obligatoires (100 caractères maximum chacun, 199 au total).")
    return matricule, nom, prenom


def date_fr(d):
    return f"{d.day:02d}-{d.month:02d}-{d.year:04d}"


def resultat_serialise(r):
    # JSON typé par les champs du Resultat, aucune désérialisation exécutable.
    def convertir(x):
        if isinstance(x, date):
            return x.isoformat()
        if isinstance(x, dict):
            return {k: convertir(v) for k,v in x.items()}
        if isinstance(x, (tuple,list)):
            return [convertir(v) for v in x]
        return x
    return convertir(asdict(r))


@dataclass(frozen=True)
class Simulation:
    dossier: Dossier
    resultat: object
    ref: Referentiel

    def lignes(self):
        lignes, _ = supplement_55(self.dossier, self.resultat, self.ref)
        for ligne in lignes:
            e = ligne.evenement
            echelon = e.nature in ECHELONS
            jour = f"{e.date.day:02d}-{e.date.month:02d}-{e.date.year:04d}"
            yield ("" if echelon else jour, f"{e.situation.grade}/{e.situation.echelon}",
                   jour if echelon else "", str(e.situation.points),
                   str(ligne.prime or ""), remarques(e, self.resultat, self.ref, NATURES))

    def hypotheses(self):
        _, autres = supplement_55(self.dossier, self.resultat, self.ref)
        return tuple(dict.fromkeys(self.resultat.hypotheses + autres))

    def bases(self):
        return bases_legales(self.dossier, self.resultat, self.ref)

    def fin(self):
        return libelles_fin(FINS, self.dossier.est_employe)[self.resultat.motif_fin]

    def fiche(self):
        from app.bases_legales import NOTE_BASES
        d, r = self.dossier, self.resultat
        t = termes(d.est_employe, d.sous_groupe_id)
        texte = ["Conditions et hypothèses", *self.hypotheses(), t["reference_55"],
                 "Autres accessoires exclus.", "", "Bases légales", NOTE_BASES]
        rubriques = self.bases()
        for rubrique in rubriques:
            texte.append(rubrique.titre)
            for reference in rubrique.references:
                texte.append(f"{reference.libelle} — {reference.url}")
            if rubrique.note:
                texte.append(rubrique.note)
        return dict(format=1,
                    resume=f"{d.nom} — {t['fiche']}\n{t['debut']} : {date_fr(r.nomination_definitive)}  |  "
                    f"Bonification : {r.bonification_mois//12} a. {r.bonification_mois%12} m.  |  "
                    f"Départ fictif : {date_fr(r.debut_fictif)}\n{self.fin()}",
                    retenues=[[p.periode.employeur, date_fr(p.periode.debut), date_fr(p.debut_retenu),
                               date_fr(p.periode.fin), date_fr(p.fin_retenue), p.mois//12, p.mois%12] for p in r.periodes],
                    lignes=list(self.lignes()), conditions="\n".join(texte), fichier=t["fichier"],
                    conditions_structure=dict(hypotheses=list(self.hypotheses()),
                        notes=[t["reference_55"], "Autres accessoires exclus."], introduction=NOTE_BASES,
                        rubriques=[dict(titre=r.titre,note=r.note,
                            references=[dict(libelle=x.libelle,url=x.url) for x in r.references]) for r in rubriques]))


    def exporter(self, format):
        fins = libelles_fin(FINS, self.dossier.est_employe)
        if format == "pdf":
            return exporter_pdf(self.dossier, self.resultat, self.ref, NATURES, fins, champs_editables=False)
        if format == "xlsx":
            return exporter_fiche(self.dossier, self.resultat, self.ref, NATURES, fins)
        raise ValueError("Format inconnu.")


def simuler(v, ref):
    v = dict(v)
    _, nom, prenom = identite_valide(v)
    if len(v["periodes"]) > 100:
        raise ErreurCalcul("100 périodes au maximum.")
    if v["statut"] == "EMPLOYE" and v["sous_groupe_id"].endswith("_ENSEIGNEMENT"):
        v["examen"] = ""
        v["examen_non_reussi"] = False
    erreurs = erreurs_formulaire(v, groupes_statut(ref))
    if erreurs:
        raise ErreurCalcul("\n".join(m for messages in erreurs.values() for m in messages))
    def jour(valeur):
        return date.fromisoformat(valeur) if valeur else None
    d = Dossier(nom=f"{prenom} {nom}",
                naissance=jour(v["naissance"]), nomination_provisoire=jour(v["nomination_provisoire"]),
                sous_groupe_id=v["sous_groupe_id"], duree_service=int(v["duree_service"]),
                reduction=int(v["reduction"] or "0"), examen=jour(v["examen"]),
                examen_non_reussi=v["examen_non_reussi"], examen_2=jour(v["examen_2"]),
                formation_12=jour(v["formation_12"]), formation_30=jour(v["formation_30"]),
                periodes=tuple(Periode(texte_local(p["employeur"]) or f"Période {i}",
                                       jour(p["debut"]), jour(p["fin"]))
                               for i,p in enumerate(v["periodes"],1)))
    try:
        return Simulation(d, calculer(d, ref), ref)
    except (OverflowError, ValueError) as exc:
        if isinstance(exc, ErreurCalcul):
            raise
        raise ErreurCalcul("Les dates saisies dépassent les limites du calcul.") from None
