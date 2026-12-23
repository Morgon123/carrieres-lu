"""Generate full expected Rust results from the unchanged desktop 0.3 Python engine."""
import json
import sys
from pathlib import Path
from datetime import date
from dataclasses import replace
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.engine.calcul import Referentiel, calculer
from desktop.service import Simulation, simuler, valeurs_initiales, resultat_serialise

def cases():
    ref = Referentiel()
    for ident, sg in ref.sous_groupes.items():
        emp = ident.startswith("E_")
        for i in range(11):
            v = valeurs_initiales()
            v.update(matricule="0000000000001", nom="Exemple", prenom="Élodie",
                     statut="EMPLOYE" if emp else "FONCTIONNAIRE", groupe=sg["groupe"], sous_groupe_id=ident,
                     naissance=["1970-03-17", "1965-01-01", "1980-12-31", "1959-06-05"][i%4],
                     nomination_provisoire=["1998-09-01","2005-01-01","2010-03-01"][i%3],
                     duree_service="36" if not emp and i%3==1 else "24",
                     reduction=str([0,5,12,1,6][i%5]))
            if i in (1,2,5,7,9):
                v["periodes"]=[dict(employeur="Employeur fictif 1",debut="1991-04-15",fin="1993-07-14"),
                               dict(employeur="",debut="1994-01-01",fin="1997-08-31")]
            if i == 10:
                # Q01: date de fin égale à la date d'entrée (34 sous-groupes).
                v["nomination_provisoire"] = "2026-09-01"
                v["duree_service"] = "24"
                v["periodes"] = [dict(employeur="Employeur fictif", debut="2026-07-01", fin="2026-09-01")]
            if i in (2,4,8): v["examen_non_reussi"]=True
            if i in (3,6,9): v["examen"]="2021-06-17"
            if i in (2,3,7): v.update(formation_12="2022-10-25",formation_30="2025-01-15")
            if ident=="C2bis_TRANSPORT" and i%2: v["examen_2"]="2023-02-02"
            if i == 10:
                # The historical desktop form rejects equality, but the
                # unchanged calculation engine accepts this half-open interval.
                earlier = dict(v, periodes=[dict(v["periodes"][0], fin="2026-08-31")])
                base = simuler(earlier, ref)
                d = replace(base.dossier, periodes=(replace(
                    base.dossier.periodes[0], fin=date(2026, 9, 1)),))
                s = Simulation(d, calculer(d, ref), ref)
            else:
                s=simuler(v,ref)
            yield dict(name=f"{ident}-{i}", input=v, result=resultat_serialise(s.resultat), fiche=s.fiche())

if __name__=="__main__":
    path=Path(sys.argv[1])
    path.write_text(json.dumps(list(cases()),ensure_ascii=False),encoding="utf-8")
    print(f"{len(list(cases()))} scénarios de référence")
