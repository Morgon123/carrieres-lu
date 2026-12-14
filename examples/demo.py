"""Exemple fictif : python -m examples.demo (depuis la racine du dépôt)."""
from datetime import date
from app.engine.calcul import Dossier, Periode, calculer

dossier = Dossier(
    nom="Cas fictif A1",
    naissance=date(1985, 6, 15),
    nomination_provisoire=date(2023, 1, 1),
    sous_groupe_id="A1_ADMIN",
    periodes=(Periode("Employeur fictif", date(2022, 1, 1), date(2023, 1, 1)),),
)
resultat = calculer(dossier)

print("Nomination définitive :", resultat.nomination_definitive)
print("Bonification (mois) :", resultat.bonification_mois)
print("Début fictif :", resultat.debut_fictif)
for titre, evenements in (("Computation fictive", resultat.computation),
                          ("Développement de la carrière", resultat.carriere)):
    print("\n" + titre)
    print("Date       Ordre Événement                       Grade Éch. Points")
    for e in evenements:
        s = e.situation
        print(f"{e.date} {e.ordre:>5} {e.nature:<32} {s.grade:>5} {s.echelon:>4} {s.points:>6}")
        if e.detail:
            print("  " + e.detail)
print("\nFin :", resultat.motif_fin)
for h in resultat.hypotheses:
    print("Hypothèse :", h)
