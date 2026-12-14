FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /ihm
COPY Apps/IhmStreamlit/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY Config/streamlit.yaml /Config/streamlit.yaml
COPY Apps/IhmStreamlit/ .
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "main.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
