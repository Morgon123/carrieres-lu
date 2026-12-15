"""Limites de ressources en mémoire, pour un unique processus Uvicorn.

Aucun identifiant de dossier ni adresse IP conservés. Le débit global constitue
un filet de sécurité derrière un proxy ; le filtrage par client doit être assuré
par un proxy de confiance avant l'ouverture publique.
"""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import asyncio
from threading import BoundedSemaphore, Lock
from time import monotonic
from math import ceil


class Budget:
    """Seau à jetons : rafale bornée, recharge continue, horloge monotone."""
    def __init__(self, par_minute, rafale, horloge=monotonic):
        self.rafale = rafale
        self.debit = par_minute / 60
        self.horloge = horloge
        self.jetons = float(rafale)
        self.dernier = horloge()
        self.verrou = Lock()

    def _recharger(self):
        maintenant = self.horloge()
        self.jetons = min(self.rafale,
                          self.jetons + max(0, maintenant - self.dernier) * self.debit)
        self.dernier = maintenant

    def attente(self):
        """Temps avant disponibilité, sans consommer de jeton."""
        with self.verrou:
            self._recharger()
            return 0 if self.jetons >= 1 else max(1, ceil((1 - self.jetons) / self.debit))

    def accepter(self):
        """0 si accepté, sinon nombre entier de secondes avant réessai."""
        with self.verrou:
            self._recharger()
            if self.jetons >= 1:
                self.jetons -= 1
                return 0
            return max(1, ceil((1 - self.jetons) / self.debit))


class GardeRessources:
    def __init__(self):
        # Tous les POST coûteux, même invalides, consomment un jeton.
        self.requetes = Budget(par_minute=60, rafale=12)
        self.echecs_auth = Budget(par_minute=20, rafale=10)
        # Au plus quatre lectures de formulaire, un seul calcul/export à la fois.
        # Pas de file d'attente et pas de création illimitée de threads.
        self.lectures = BoundedSemaphore(4)
        self.travaux = BoundedSemaphore(1)
        self.executeur = ThreadPoolExecutor(max_workers=1, thread_name_prefix='carrieres')

    async def executer(self, fonction, *args):
        if not self.travaux.acquire(blocking=False):
            return None
        try:
            futur = self.executeur.submit(fonction, *args)
        except BaseException:
            self.travaux.release()
            raise
        # Le créneau appartient au futur du thread, non à la requête ASGI.
        # Une déconnexion/annulation ne libère donc pas un travail encore actif.
        futur.add_done_callback(lambda _: self.travaux.release())
        return await asyncio.wrap_future(futur)

    @staticmethod
    @contextmanager
    def place(semaphore):
        acquis = semaphore.acquire(blocking=False)
        try:
            yield acquis
        finally:
            if acquis:
                semaphore.release()


garde = GardeRessources()
