FROM python:3.12-slim
WORKDIR /srv
COPY services/ingestion/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY contracts /srv/contracts
COPY services/ingestion/app ./app
ENV CONTRACTS_DIR=/srv/contracts
EXPOSE 8200
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8200"]
