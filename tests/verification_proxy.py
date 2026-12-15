"""Vérification limitée du quota et de la réécriture des en-têtes en préproduction.

Utiliser uniquement son propre déploiement Railway HTTPS, isolé et privé,
avec CARRIERES_PROXY=railway-edge. Aucun dossier réel, aucun IP réelle affichée.
"""
import argparse
from getpass import getpass
from time import perf_counter
from urllib.parse import urlsplit
import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--preproduction", action="store_true", required=True)
    args = parser.parse_args()
    u = urlsplit(args.url)
    if (u.scheme != "https" or not u.hostname or u.username or u.password
            or u.query or u.fragment or u.path not in ("", "/")):
        parser.error("Origine HTTPS de votre propre préproduction uniquement.")
    user = input("Identifiant de test : ")
    password = getpass("Mot de passe de test : ")
    with httpx.Client(base_url=args.url.rstrip("/"), auth=(user, password),
                      timeout=10, follow_redirects=False, trust_env=False) as c:
        if c.get("/health").status_code != 200 or c.get("/").status_code != 200:
            raise SystemExit("Service privé indisponible.")
        debut = perf_counter()
        codes = []
        for i in range(7):
            fake = f"192.0.2.{i+1}"
            headers = [("X-Real-IP", fake), ("X-Forwarded-For", fake),
                       ("CF-Connecting-IP", fake)]
            if i == 6:
                headers.append(("x-real-ip", "198.51.100.7"))
            r = c.post("/calculer", json={}, headers=headers)
            codes.append(r.status_code)
            print(f"Essai {i+1}: HTTP {r.status_code}")
            if r.status_code == 429 and not r.headers.get("retry-after"):
                raise SystemExit("Retry-After absent.")
            if r.headers.get("cache-control") != "no-store":
                raise SystemExit("Cache-Control absent.")
            if r.status_code not in (415, 429):
                raise SystemExit("Résultat inattendu : vérifier la chaîne proxy.")
        if perf_counter() - debut >= 5:
            raise SystemExit("Essai trop lent pour conclure (recharge du quota).")
        if codes != [415]*6 + [429]:
            raise SystemExit("Résultat non concluant : vérifier les quotas, attendre leur recharge et revoir le proxy.")
        print("Résultat attendu : les 7 requêtes partagent un quota malgré les en-têtes différents.")
        print("Vérifier séparément l'isolation réseau, l'IPv6 et un second accès internet.")


if __name__ == "__main__":
    main()
