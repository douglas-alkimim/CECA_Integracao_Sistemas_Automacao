FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
COPY Apps/Backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY Apps/Backend/ .
ENV TQ_API_HOST=0.0.0.0 TQ_API_PORT=8000 TQ_DB_PATH=/dados/planta_nivel.db PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "Boundaries.Http.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
