"""Construire un dossier autonome, sans données individuelles ni dépendances web."""
from pathlib import Path
import importlib.metadata as md
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "CarrieresLU"
PAQUETS = ("PySide6-Essentials", "shiboken6", "openpyxl", "et-xmlfile",
           "reportlab", "pillow", "charset-normalizer")
DONNEES = ("carrieres.csv", "sous_groupes.csv", "grades.csv", "echelons.csv",
           "avancements.csv", "references_legales.csv", "regles_references.csv")


def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def construire():
    # PyInstaller résout les chemins par rapport à ce répertoire.
    dist = ROOT / "dist"
    build = ROOT / "build"
    dist.mkdir(exist_ok=True)
    build.mkdir(exist_ok=True)
    data = build / "catalogue-desktop"
    data.mkdir(exist_ok=True)
    for nom in DONNEES:
        shutil.copyfile(ROOT / "data" / nom, data / nom)
    commande = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                "--onedir", "--windowed", "--noupx", "--name", NAME,
                "--distpath", str(dist), "--workpath", str(build / "pyinstaller"),
                "--specpath", str(build), "--paths", str(ROOT),
                "--add-data", str(data) + ":data",
                "--collect-data", "reportlab", "--hidden-import", "reportlab.pdfbase._fontdata",
                "--exclude-module", "fastapi", "--exclude-module", "uvicorn",
                "--exclude-module", "PySide6.QtWebEngineWidgets", "--exclude-module", "PySide6.QtWebEngineCore",
                str(ROOT / "desktop" / "lanceur.py")]
    subprocess.run(commande, cwd=ROOT, check=True)
    dossier = dist / NAME
    exe = dossier / (NAME + ".exe" if sys.platform == "win32" else NAME)
    if not exe.is_file():
        raise RuntimeError("Exécutable introuvable.")
    # Reprendre les notices disponibles dans les distributions installées.
    notices = dossier / "LICENSES"
    notices.mkdir(exist_ok=True)
    inventaire = {}
    for nom in PAQUETS + ("PyInstaller",):
        distribution = md.distribution(nom)
        inventaire[nom] = distribution.version
        for relatif in distribution.files or ():
            r = str(relatif).replace("\\", "/")
            if ".dist-info/" not in r:
                continue
            base = r.split(".dist-info/", 1)[1]
            if not (base.lower().startswith("licenses/") or
                    base.lower().startswith(("license", "copying", "notice", "copyright"))):
                continue
            source = Path(distribution.locate_file(relatif))
            if source.is_file():
                cible = notices / nom / base
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, cible)
    # Licence de l'interpréteur Python.
    for source in (Path(sys.base_prefix) / "LICENSE.txt",
                   Path(sys.base_prefix) / "LICENSE",
                   Path(sys.base_prefix) / "lib" / ("python" + str(sys.version_info.major) + "." + str(sys.version_info.minor)) / "LICENSE.txt"):
        if source.is_file():
            shutil.copyfile(source, notices / "Python-LICENSE.txt")
            break
    shutil.copyfile(ROOT / "docs" / "desktop_portable.md", dossier / "LISEZ-MOI.md")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    manifeste = {"version": "0.2.1-prototype", "commit": commit,
                 "plateforme": sys.platform, "python": sys.version.split()[0],
                 "dependances": inventaire,
                 "catalogue": {nom: sha256(data / nom) for nom in DONNEES}}
    (dossier / "BUILD.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Construit :", exe, flush=True)


if __name__ == "__main__":
    construire()
