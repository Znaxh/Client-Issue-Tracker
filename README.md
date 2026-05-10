# Client Issue Tracker & SLA Analytics Platform

Production-style backend + analytics platform for support operations teams to track ticket lifecycle, measure SLA compliance, detect breach risk, and expose weekly performance insights.

## Business Overview

This project simulates how a Business Technology Solutions team can help client operations leaders:
- reduce SLA penalties and escalations with proactive breach-risk visibility,
- improve delivery quality by trending root causes and reopen rates,
- optimize staffing with assignee/team workload and aging insights,
- convert operational data into executive-ready weekly KPI dashboards.

## Architecture

```text
              +---------------------------+
              |    Streamlit Dashboard    |
              |       (Port 8501)         |
              +-------------+-------------+
                            |
                         HTTP/JSON
                            |
              +-------------v-------------+
              |        FastAPI API        |
              |        (Port 8000)        |
              +-------------+-------------+
                            |
             +--------------+--------------+
             | Services / Repositories     |
             | SQLAlchemy 2.0 + SQL CTEs   |
             +--------------+--------------+
                            |
              +-------------v-------------+
              |       PostgreSQL 16       |
              |         (Port 5432)       |
              +-------------+-------------+
                            ^
                            |
         Alembic migrations + seed data script
```

## ER Diagram

```mermaid
erDiagram
    clients ||--o{ tickets : has
    users ||--o{ tickets : assigned
    tickets ||--o{ ticket_events : creates
    tickets ||--o{ ticket_root_causes : tagged_with
    root_causes ||--o{ ticket_root_causes : maps
    users ||--o{ ticket_events : acts_in
    sla_policies ||--o{ tickets : drives_priority_sla
```

## SLA Rules

| Priority | Response Target | Resolution Target |
|---|---:|---:|
| P1 | 15 min | 4 hr |
| P2 | 1 hr | 8 hr |
| P3 | 4 hr | 24 hr |
| P4 | 8 hr | 72 hr |

Calendar-time SLA is implemented in v1 with an extension point for future business-hours mode.

## API Summary

- `GET /health`
- `POST /clients`, `GET /clients`, `GET /clients/{id}`
- `POST /users`, `GET /users`, `GET /users/{id}`
- `POST /tickets`, `GET /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`
- `POST /tickets/{id}/status`, `/respond`, `/resolve`, `/close`, `/reopen`
- `POST /tickets/{id}/root-causes`, `GET /tickets/{id}/timeline`
- `GET /analytics/kpis`
- `GET /analytics/weekly-volume`
- `GET /analytics/sla-compliance`
- `GET /analytics/mtta-mttr`
- `GET /analytics/breach-breakdown`
- `GET /analytics/root-causes`
- `GET /analytics/aging`
- `GET /analytics/high-risk-open-tickets`

All analytics endpoints accept `date_from`, `date_to`, optional `client_id`, optional `priority`.

## Metrics Definitions

- **MTTA**: average minutes from `opened_at` to `first_response_at`
- **MTTR**: average minutes from `opened_at` to `resolved_at`
- **Breach rate**: share of tickets with `response_breached OR resolution_breached`
- **Reopen rate**: share of resolved/closed tickets that have a `REOPENED` event
- **Aging buckets**: open tickets grouped by elapsed age (0-1d, 1-3d, 3-7d, >7d)

## Local Setup (uv)

```bash
uv venv
uv sync
cp .env.example .env
```

Run migrations:

```bash
uv run alembic upgrade head
```

Seed realistic data:

```bash
uv run python scripts/seed_data.py --reset --tickets 1200
```

Run API:

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Run dashboard:

```bash
uv run streamlit run dashboard/streamlit_app.py
```

Run tests:

```bash
uv run pytest -q
```

## Docker Setup

```bash
docker compose up -d db db_test
docker compose up --build
```

Ports:
- API: `http://localhost:8000`
- Dashboard: `http://localhost:8501`
- Postgres: `localhost:5432`

## Make Targets

- `make setup`
- `make migrate`
- `make seed`
- `make test`
- `make run-api`
- `make run-dashboard`
- `make run-all`

## Sample curl Commands

Create a client:

```bash
curl -X POST http://localhost:8000/clients \
  -H "Content-Type: application/json" \
  -d '{"name":"Northwind Group","industry":"Retail","tier":"PREMIUM","timezone":"UTC"}'
```

Create a ticket:

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{"client_id":"<client_uuid>","title":"Checkout timeout","description":"P95 latency spike","category":"INCIDENT","priority":"P2"}'
```

Fetch KPIs:

```bash
curl "http://localhost:8000/analytics/kpis?date_from=2026-01-01T00:00:00Z&date_to=2026-12-31T23:59:59Z"
```

## Testing Notes

- Dedicated test database runs in Docker service `db_test` on port `5433`.
- `tests/conftest.py` points `DATABASE_URL` to `TEST_DATABASE_URL`.
- Alembic migration is applied to test DB before tests.
- Tables are truncated between tests for deterministic isolation.

## Why this fits a Consulting / BTS role

- Demonstrates translating business SLA policy into resilient backend logic.
- Connects operations telemetry to executive KPI reporting and root-cause analysis.
- Shows SQL depth (CTEs, windows, filtered aggregates, median percentile).
- Implements production disciplines: migrations, testing, containerization, typed services.
- Supports client-facing storytelling through dashboard metrics and trend views.

## Known Limitations

- No authentication/RBAC yet.
- Business-hours SLA not implemented yet (calendar-time only).
- No asynchronous alerting/notification engine.
- No external ticketing integrations (Jira/ServiceNow/Zendesk).

## V2 Improvements

- Business-hours and holiday-aware SLA engine.
- Auth + RBAC + audit policy controls.
- SLA breach alerting and escalation workflows.
- Team-level forecasting and staffing optimization.
- Incremental ingestion from external support systems.
