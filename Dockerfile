# Candidate Python 3.14.11 : image de base épinglée, runtime sans pip.
FROM python:3.14.11-alpine3.25@sha256:d7ffdb684990c390c2d3c08cbafabc1083317c7ceb441fb85766e511a0825e72 AS base
RUN apk upgrade --no-cache
FROM base AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --target /opt/site -r requirements.txt \
    && PYTHONPATH=/opt/site pip check
COPY app ./app
COPY scripts/preparer_exports_locaux.py ./scripts/preparer_exports_locaux.py
RUN python scripts/preparer_exports_locaux.py && rm -rf scripts
COPY data ./data
RUN chmod -R a-w /app /opt/site
FROM base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CARRIERES_MODE=private PYTHONPATH=/opt/site:/app
WORKDIR /app
COPY --from=build /opt/site /opt/site
COPY --from=build /app /app
# Le runtime n'installe aucun paquet Python. Supprimer le code des outils
# d'installation et leurs roues d'amorçage, pas seulement leurs métadonnées.
RUN python -c 'from pathlib import Path; import pip; p=Path(pip.__file__).parent / "_vendor" / "vendor.txt"; print("Inventaire pip:", [l for l in p.read_text().splitlines() if "setuptools" in l.lower()] if p.is_file() else "vendor.txt absent")' \
    && python -m pip uninstall -y setuptools pip \
    && rm -rf /usr/local/lib/python3.14/ensurepip \
    && python -c 'from importlib.util import find_spec; assert all(find_spec(n) is None for n in ("pip","setuptools","pkg_resources","ensurepip"))'
RUN addgroup -S carrieres && adduser -S -D -H -G carrieres carrieres \
    && find / -xdev -type f -perm /6000 -exec chmod a-s {} +
USER carrieres
EXPOSE 8000
CMD ["python", "-m", "app.lancement_conteneur"]
