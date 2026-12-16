"""Vérifier les correctifs publiés par Alpine, indépendamment de Trivy.

Contrôle conservateur : une version installée antérieure à une version de
correction est signalée pour examen. SecDB ne couvre pas tous les avis non
corrigés ni les bibliothèques embarquées hors APK. Aucune exclusion de CVE.
Exécuter dans une image de test Alpine, jamais lors d'une requête utilisateur.
"""
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.request import urlopen


def comparer(installee, corrigee):
    resultat = subprocess.run(["apk", "version", "-t", installee, corrigee],
                              check=True, capture_output=True, text=True,
                              timeout=5).stdout.strip()
    if resultat not in ("<", "=", ">"):
        raise ValueError("Comparaison APK inattendue")
    return resultat


def inventaire(texte):
    paquets = []
    for bloc in texte.strip().split("\n\n"):
        champs = dict(ligne.split(":", 1) for ligne in bloc.splitlines()
                       if len(ligne) > 2 and ligne[1] == ":")
        if "P" in champs:
            paquets.append((champs["P"], champs["V"], champs.get("o") or champs["P"]))
    if not paquets or len({p[0] for p in paquets}) != len(paquets):
        raise ValueError("Inventaire APK vide ou ambigu")
    return sorted(paquets)


def verifier(paquets, bases):
    sources = {}
    for base in bases:
        for entree in base["packages"]:
            p = entree["pkg"]
            for version, avis in p.get("secfixes", {}).items():
                sources.setdefault(p["name"], {}).setdefault(version, set()).update(avis)
    alertes = set()
    correspondances = set()
    controles = 0
    for nom, version, origine in paquets:
        for source in {nom, origine}:
            if source not in sources:
                continue
            correspondances.add(nom)
            for fixe, avis in sources[source].items():
                # Version 0 = déclarée non affectée ; pas de correctif à installer.
                if fixe == "0":
                    continue
                controles += 1
                if comparer(version, fixe) == "<":
                    alertes.add((nom, version, source, fixe, ", ".join(sorted(avis))))
    return correspondances, controles, sorted(alertes)


def main():
    # Autocontrôle : le comparateur doit repérer une version plus ancienne.
    assert comparer("1.2.3-r0", "1.2.3-r1") == "<"
    assert comparer("1.2.3-r1", "1.2.3-r0") == ">"
    assert comparer("1.2.3-r1", "1.2.3-r1") == "="
    assert verifier([("lib-test", "1.0-r0", "test")],
                    [{"packages":[{"pkg":{"name":"test","secfixes":{"1.0-r1":["TEST"]}}}]}])[2]
    version = Path("/etc/alpine-release").read_text().strip()
    branche = "v" + ".".join(version.split(".")[:2])
    if branche != "v3.25":
        raise SystemExit("Branche Alpine inattendue : " + branche)
    paquets = inventaire(Path("/lib/apk/db/installed").read_text())
    print("Alpine :", version, "; paquets installés :", len(paquets))
    for nom, ver, origine in paquets:
        print(f"APK {nom} {ver} (source {origine})")
    bases = []
    for depot in ("main", "community"):
        url = f"https://secdb.alpinelinux.org/{branche}/{depot}.json"
        with urlopen(url, timeout=30) as reponse:
            brut = reponse.read(8 * 1024 * 1024 + 1)
            date = reponse.headers.get("Last-Modified", "non fournie")
        if len(brut) > 8 * 1024 * 1024:
            raise ValueError("Flux trop volumineux")
        base = json.loads(brut)
        if str(base["distroversion"]).lstrip("v") != branche[1:] or base["reponame"] != depot:
            raise ValueError("Mauvaise branche ou dépôt dans SecDB")
        if len(base["packages"]) < 10:
            raise ValueError("Flux SecDB anormalement vide")
        print(f"SecDB {depot}: {len(base['packages'])} sources, {date}, SHA256 {hashlib.sha256(brut).hexdigest()}")
        bases.append(base)
    correspondances, controles, alertes = verifier(paquets, bases)
    if len(correspondances) < 5 or controles < 10:
        raise ValueError("Couverture SecDB insuffisante")
    print(f"SecDB : {len(correspondances)}/{len(paquets)} paquets avec historique de correctifs ; {controles} comparaisons")
    print("Paquets sans historique dans les flux :", ", ".join(p[0] for p in paquets if p[0] not in correspondances))
    for alerte in alertes:
        print("Correctif potentiellement manquant :", *alerte)
    print(f"SecDB : {len(alertes)} alertes de correctifs publiés")
    if alertes:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
