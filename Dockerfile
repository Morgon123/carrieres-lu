FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system carrieres \
    && useradd --system --gid carrieres --no-create-home carrieres
COPY app ./app
COPY data ./data
USER carrieres
EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --no-access-log --no-proxy-headers --workers 1 --limit-concurrency 32 --timeout-keep-alive 5"]
