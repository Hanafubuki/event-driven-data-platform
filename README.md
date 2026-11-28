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
- [x] Step 2: FastAPI ingestion and Avro contracts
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

## Ingestion (step 2)

`services/ingestion` (port 8200) validates Lightspeed payloads with Pydantic and publishes
them to Kafka as Avro, registering schemas in the Schema Registry. Contracts live in
`contracts/*.avsc` (topics `pos.orders.v1`, `reservations.bookings.v1`; keyed by source id).
Each event carries a deterministic `event_id` (uuid5 of source id + `updated_at`) that
downstream workers use for idempotency. Invalid payloads get a 422 and never reach Kafka.

```bash
# push events: mock -> webhook -> ingestion -> Kafka
curl -X POST -H "Authorization: Bearer mock-token" "localhost:8100/admin/emit?kind=order&count=3"
# pull everything from the mock API instead
curl -X POST -H "X-Webhook-Token: dev-webhook-token" "localhost:8200/sync?kind=bookings"
# inspect
curl localhost:8081/subjects
```

## Tests

```bash
pip install -r services/ingestion/requirements.txt -r services/mock_lightspeed/requirements.txt
(cd services/mock_lightspeed && python -m pytest -q)
(cd services/ingestion && python -m pytest -q)
```
