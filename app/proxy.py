"""Quota expérimental par client, derrière l'edge HTTP Railway uniquement.

Le réseau de l'environnement entier est la frontière de confiance. Jamais
d'activation implicite, jamais de repli sur X-Forwarded-For ou le socket.
"""
from collections import OrderedDict
from hashlib import sha256
from hmac import digest
from ipaddress import ip_address, ip_network
from secrets import token_bytes
from threading import Lock
from time import monotonic
import os

from app.ressources import Budget


def configuration_proxy(mode):
    """off par défaut ; toute configuration inattendue est fermée."""
    choix = os.getenv("CARRIERES_PROXY", "off")
    if choix == "off":
        return choix if mode != "public-beta" else "invalide"
    if (choix == "railway-edge" and mode in ("private", "public-beta")
            and os.getenv("RAILWAY_PROJECT_ID") and os.getenv("RAILWAY_ENVIRONMENT_ID")):
        return choix
    return "invalide"


def adresse_client(entetes):
    """Une seule adresse IP valide, sans port, liste ni identifiant de zone."""
    valeurs = entetes.getlist("x-real-ip")
    if len(valeurs) != 1 or len(valeurs[0]) > 45 or "%" in valeurs[0]:
        raise ValueError("Adresse client invalide")
    ip = ip_address(valeurs[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    # Une rotation des adresses temporaires IPv6 dans le même /64 ne
    # réinitialise pas le budget. Plusieurs utilisateurs peuvent le partager.
    if ip.version == 6:
        return ip_network((ip, 64), strict=False).network_address.packed
    return ip.packed


class QuotasClients:
    """Table bornée, clés HMAC éphémères, aucune IP brute conservée."""
    def __init__(self, par_minute=12, rafale=6, maximum=2048, ttl=300,
                 horloge=monotonic):
        self.par_minute = par_minute
        self.rafale = rafale
        self.maximum = maximum
        self.ttl = ttl
        self.horloge = horloge
        self.secret = token_bytes(32)
        self.entrees = OrderedDict()
        self.verrou = Lock()

    def accepter(self, adresse):
        cle = digest(self.secret, adresse, sha256)
        with self.verrou:
            maintenant = self.horloge()
            while self.entrees:
                premier = next(iter(self.entrees))
                if maintenant - self.entrees[premier][0] < self.ttl:
                    break
                self.entrees.popitem(last=False)
            entree = self.entrees.get(cle)
            if entree is None:
                # Ne pas expulser un quota actif : une rotation d'IP ne
                # doit pas réinitialiser le budget d'un autre client.
                if len(self.entrees) >= self.maximum:
                    return 5
                budget = Budget(self.par_minute, self.rafale, self.horloge)
            else:
                budget = entree[1]
            self.entrees[cle] = (maintenant, budget)
            self.entrees.move_to_end(cle)
            return budget.accepter()


quotas_clients = QuotasClients()
