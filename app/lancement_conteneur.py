"""Lancement Linux du conteneur, sans possibilité d'acquérir de nouveaux privilèges."""
import ctypes
import os
import sys


def main():
    if os.geteuid() == 0:
        raise SystemExit("Le service ne doit pas fonctionner en root.")
    # PR_SET_NO_NEW_PRIVS : hérité par les threads et conservé après exec.
    libc = ctypes.CDLL(None, use_errno=True)
    prctl = libc.prctl
    prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                      ctypes.c_ulong, ctypes.c_ulong]
    prctl.restype = ctypes.c_int
    if prctl(38, 1, 0, 0, 0) != 0:
        raise SystemExit("Impossible d'activer no_new_privs.")
    # PR_GET_NO_NEW_PRIVS : ne pas démarrer si la protection n'est pas effective.
    if prctl(39, 0, 0, 0, 0) != 1:
        raise SystemExit("Protection no_new_privs non confirmée.")
    args = [sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "0.0.0.0", "--port", os.getenv("PORT", "8000"),
            "--no-access-log", "--no-proxy-headers", "--workers", "1",
            "--limit-concurrency", "32", "--timeout-keep-alive", "5"]
    os.execv(sys.executable, args)


if __name__ == "__main__":
    main()
