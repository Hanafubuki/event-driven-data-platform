# Event-Driven Data Platform

A portfolio project: an event-driven data platform that ingests POS orders and
reservations (modelled on the Lightspeed/Kounta API) through FastAPI and Kafka
into a warehouse (Snowflake), with analytics APIs on top.

```
POS / Reservations -> FastAPI ingestion -> Kafka + Schema Registry (Avro)
  -> processing workers (idempotency, retries, DLQ) -> Snowflake -> Analytics API
```

## Status

- [x] Step 1: Docker Compose stack and mock Lightspeed source
- [ ] Step 2: FastAPI ingestion and Avro contracts
- [ ] Step 3: Workers and Snowflake load (dbt models)
- [ ] Step 4: Analytics API, observability, docs

## Run it

```bash
docker compose up --build
curl -H "Authorization: Bearer mock-token" "localhost:8100/v1/companies/me/orders?per_page=2"
curl -X POST -H "Authorization: Bearer mock-token" "localhost:8100/admin/emit?kind=booking&count=2"
```

Mock endpoints (bearer token `mock-token`): `/v1/companies/me/{sites,orders,bookings}`
with `page`, `per_page` and `updated_since`; `POST /admin/emit` generates new events
and pushes them to `WEBHOOK_TARGET_URL` when set. Data is deterministic (`MOCK_SEED`).

## Tests

```bash
cd services/mock_lightspeed && pip install -r requirements.txt && python -m pytest -q
```
