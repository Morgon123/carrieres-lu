# Candidate Alpine : uniquement sur la branche expérimentale jusqu'à validation.
FROM python:3.12.16-alpine3.25@sha256:7e8fa302a22b218fe786f6ec9eb7c04398282d58c6b95cc43147aad869d295b5 AS base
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
RUN addgroup -S carrieres && adduser -S -D -H -G carrieres carrieres \
    && find / -xdev -type f -perm /6000 -exec chmod a-s {} +
USER carrieres
EXPOSE 8000
CMD ["python", "-m", "app.lancement_conteneur"]
