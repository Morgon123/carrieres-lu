"""Préparer les deux bundles UMD, sans installation npm ni scripts de paquet.

Téléchargement à la construction uniquement, archives épinglées SHA-512.
Ne jamais accepter une nouvelle empreinte automatiquement.
"""
from base64 import b64encode
from hashlib import sha512
from io import BytesIO
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "app" / "static" / "vendor"
PAQUETS = (
    ("pdf-lib", "1.17.1",
     "V/mpyJAoTsN4cnP31vc0wfNA1+p20evqqnap0KLoRUN0Yk/p3wN52DOEsL4oBFcLdb76hlpKPtzJIgo67j/XLw==",
     "dist/pdf-lib.min.js", "pdf-lib.min.js"),
    ("fflate", "0.8.4",
     "31zLjOeUJqsPvFbeH42HtJbWsD1yuoqmx8qkBr34rC7FbWbN8R8wdFydoXLcT2zM+LjOdXZxUQ6e7lcub5vuoQ==",
     "umd/index.js", "fflate.min.js"),
)
MAX_ARCHIVE = 16 * 1024 * 1024


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for nom, version, empreinte, membre, fichier in PAQUETS:
        url = f"https://registry.npmjs.org/{nom}/-/{nom}-{version}.tgz"
        with urlopen(url, timeout=30) as reponse:
            archive = reponse.read(MAX_ARCHIVE + 1)
        if len(archive) > MAX_ARCHIVE or b64encode(sha512(archive).digest()).decode() != empreinte:
            raise SystemExit(f"Archive non conforme : {nom}")
        with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as tgz:
            # Aucun extractall : seuls les fichiers attendus sont copiés.
            def lire(chemin):
                info = tgz.getmember("package/" + chemin)
                if not info.isfile() or info.size > MAX_ARCHIVE:
                    raise ValueError(f"Fichier inattendu : {chemin}")
                return tgz.extractfile(info).read()
            (DEST / fichier).write_bytes(lire(membre))
            licences = [m.name for m in tgz.getmembers()
                        if m.isfile() and m.name.lower() in (
                            "package/license", "package/license.md", "package/license.txt")]
            if not licences:
                raise ValueError(f"Licence absente : {nom}")
            (DEST / (nom + "-LICENSE.txt")).write_bytes(lire(licences[0].removeprefix("package/")))
        print(f"Bundle vérifié : {nom} {version}")


if __name__ == "__main__":
    main()
