"""Adaptateur local : aucune dépendance HTTP, aucun serveur, aucune persistance."""
from dataclasses import dataclass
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
    return dict(statut="FONCTIONNAIRE", nom="", naissance="", nomination_provisoire="",
                groupe="", sous_groupe_id="", duree_service="24", reduction="0",
                examen="", examen_non_reussi=False, examen_2="", formation_12="",
                formation_30="", periodes=[])


def texte_local(s):
    if len(s) > 200 or re.search(r"[\x00-\x1f\x7f-\x9f\ufffe\uffff]", s):
        raise ErreurCalcul("Libellé invalide : 200 caractères maximum, sans caractères de contrôle.")
    return s.strip()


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

    def exporter(self, format):
        fins = libelles_fin(FINS, self.dossier.est_employe)
        if format == "pdf":
            return exporter_pdf(self.dossier, self.resultat, self.ref, NATURES, fins, champs_editables=False)
        if format == "xlsx":
            return exporter_fiche(self.dossier, self.resultat, self.ref, NATURES, fins)
        raise ValueError("Format inconnu.")


def simuler(v, ref):
    v = dict(v)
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
    d = Dossier(nom=texte_local(v["nom"]) or "Simulation sans nom",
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
