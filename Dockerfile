FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CARRIERES_MODE=private
WORKDIR /app
COPY requirements.txt .
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --no-deps -r requirements.txt \
    && pip check \
    && groupadd --system carrieres \
    && useradd --system --gid carrieres --no-create-home carrieres \
    && find / -xdev -type f -perm /6000 -exec chmod a-s {} +
COPY app ./app
COPY scripts/preparer_exports_locaux.py ./scripts/preparer_exports_locaux.py
RUN python scripts/preparer_exports_locaux.py && rm -rf scripts
COPY data ./data
RUN chmod -R a-w /app
USER carrieres
EXPOSE 8000
CMD ["python", "-m", "app.lancement_conteneur"]
