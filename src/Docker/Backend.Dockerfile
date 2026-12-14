FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
COPY Apps/Backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY Config/backend.yaml /Config/backend.yaml
COPY Apps/ServidorModbus/Contracts/Modbus/map.v2.json /Config/map.v2.json
COPY Apps/Backend/ .
ENV TQ_DB_PATH=/Data/database.db PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
