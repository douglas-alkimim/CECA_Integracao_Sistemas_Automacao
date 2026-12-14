FROM python:3.12.13-slim@sha256:229a2c5bfa27522db7815ea81f9bed70af17ccb9de9fc7ad142b1877b5830d36 AS dependencias
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TQ_MODBUS_HOST=0.0.0.0 TQ_MODBUS_PORT=1502
WORKDIR /app
COPY Apps/ServidorModbus/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
FROM dependencias
COPY Config/planta.yaml /Config/planta.yaml
COPY Apps/ServidorModbus/ .
EXPOSE 1502
CMD ["python", "main.py"]
