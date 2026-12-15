"""Essai HTTP limité pour un conteneur local ou une préproduction autorisée.

10 POST au maximum, 4 en parallèle, dossiers fictifs, aucun export écrit sur disque.
Ne jamais utiliser contre un service tiers ou la production.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
import os
from statistics import median
from time import perf_counter
from urllib.parse import urlsplit

import httpx

DONNEES = dict(nom="", statut="FONCTIONNAIRE", naissance="1990-06-15",
               nomination_provisoire="2023-01-01", groupe="B1",
               sous_groupe_id="B1_ADMIN", duree_service="24", reduction="0",
               employeur=[""], debut=["2015-01-01"], fin=["2020-01-01"])
DATES = [f"{2008+i//12:04d}-{i%12+1:02d}-01" for i in range(85)]
LONG = dict(DONNEES, employeur=[""]*84, debut=DATES[:-1], fin=DATES[1:])
ROUTES = ("/calculer", "/exporter", "/imprimer")


def tester(url, identifiants):
    with httpx.Client(base_url=url, auth=identifiants, timeout=20,
                      follow_redirects=False, trust_env=False,
                      limits=httpx.Limits(max_connections=5)) as client:
        def demander(route, donnees, saturation=False):
            debut = perf_counter()
            r = client.post(route, data=donnees)
            duree = perf_counter()-debut
            print(f"{route}: HTTP {r.status_code}, {duree:.3f}s, {len(r.content)} octets", flush=True)
            if saturation and r.status_code in (429, 503):
                if not r.headers.get("retry-after"):
                    raise RuntimeError("Réponse de saturation sans Retry-After")
                return None
            if r.status_code != 200:
                raise RuntimeError(f"Réponse inattendue : {r.status_code}")
            if r.headers.get("cache-control") != "no-store":
                raise RuntimeError("Cache-Control manquant")
            signature = {"/imprimer":b"%PDF-", "/exporter":b"PK\x03\x04",
                         "/calculer":b'id="table-carriere"'}[route]
            if signature not in r.content:
                raise RuntimeError("Résultat absent ou export invalide")
            return duree

        if client.get("/health").status_code != 200:
            raise RuntimeError("Healthcheck indisponible")
        mesures = {route: [demander(route,DONNEES)] for route in ROUTES}
        with ThreadPoolExecutor(max_workers=4) as pool:
            travaux = [pool.submit(demander,"/imprimer",LONG,True) for _ in range(4)]
            if client.get("/health").status_code != 200:
                raise RuntimeError("Healthcheck indisponible pendant les exports")
            resultats = [t.result() for t in travaux]
        if all(r is None for r in resultats):
            raise RuntimeError("Aucun export simultané n'a abouti")
        for route in ROUTES:
            mesures[route].append(demander(route,DONNEES))
        for route, valeurs in mesures.items():
            print(f"{route} — médiane de 2 essais séquentiels : {median(valeurs):.3f}s")
        print(f"Rafale : {sum(r is not None for r in resultats)}/4 exports réussis ; service disponible ensuite.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8081")
    parser.add_argument("--preproduction", action="store_true",
                        help="Confirme que l'URL HTTPS est celle de votre propre préproduction.")
    args = parser.parse_args()
    u = urlsplit(args.url)
    if (u.username or u.password or u.query or u.fragment or u.path not in ("", "/")
            or not u.hostname):
        parser.error("Indiquer uniquement l'origine, sans identifiants ni paramètres.")
    local = u.hostname in ("127.0.0.1","localhost","::1")
    if not ((local and u.scheme == "http") or
            (u.scheme == "https" and args.preproduction)):
        parser.error("Hors boucle locale, HTTPS et --preproduction obligatoires.")
    user = os.getenv("CARRIERES_TEST_USER") or input("Identifiant de test : ")
    password = os.getenv("CARRIERES_TEST_PASSWORD") or getpass("Mot de passe de test : ")
    tester(args.url.rstrip("/"), (user,password))


if __name__ == "__main__":
    main()
