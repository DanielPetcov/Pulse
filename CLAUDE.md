# Pulse: uptime monitoring app

Pulse is a small uptime monitoring service and the owner's DevOps portfolio project. Users register target URLs. A worker checks each target every 30 s and stores the status code, latency and timestamp in Postgres. The API serves per-target stats, and Prometheus and Grafana watch both Pulse itself and the targets.

The app is deliberately small: the real point is the **DevOps and system-design work around it** (Docker, CI/CD, AWS, Terraform, Ansible, monitoring, Kubernetes). It is also practice for Python, SQL and project structure.

- Step-by-step plan and progress: `docs/ROADMAP.md` (the source of truth for what's done and what's next)
- Original architecture sketch: `pulse_diagram.png`
- Personal 4-week learning schedule: `plan.md`

## How to work with the owner (important)

The owner is learning, and wants to take part in **every** step.

1. At the start of a session, read `docs/ROADMAP.md` and find the first unchecked step.
2. By default, **explain the step and give hints, but don't write the code**: name the concepts, files and functions involved, and point to docs. Let the owner implement it.
3. Write the code only when the owner asks ("do it", "I'm stuck", "finish this part"). When you do, explain the key decisions afterwards.
4. Review the owner's code when asked: point out bugs, security problems and design issues, ordered by importance.
5. When a step is done, tick it in `docs/ROADMAP.md` and add a line to its "Done log" section. Commit only when asked.
6. Keep explanations practical and tie them to interview talking points where relevant (why this design, which trade-offs).

## Architecture

```
client ──HTTP──▶ pulse-api (Flask + gunicorn) ──▶ Postgres ◀── pulse-worker ──HTTP GET every 30s──▶ target sites
                      │ /metrics                                    │ /metrics
                      └──────────────── Prometheus ◀────────────────┘
                                          ▲
                                       Grafana
```

- **pulse-api**: REST API (targets CRUD, stats), a small web UI, `/healthz`, `/readyz`, `/metrics`.
- **pulse-worker**: a separate process (`python -m pulse.worker`) from the same codebase and image. It loads enabled targets, checks them concurrently, writes the results and exposes probe metrics.
- **Postgres**: the source of truth for targets and check results. Prometheus keeps its own time-series data (the "TSDB" box in the diagram).

## Code layout (feature-based)

The code is grouped by **feature**, not by layer: each feature folder holds its own routes, service and repository.

```
pulse/
  __init__.py        # create_app(): config, db, blueprint registration
  config.py          # settings from env vars
  db.py              # psycopg connection per request, teardown
  targets/           # feature: monitored URLs
    routes.py        # Blueprint, HTTP only (parse request, call service, return JSON)
    service.py       # rules/validation, no Flask imports
    repository.py    # raw SQL only
    schemas.py       # pydantic models
  checks/            # feature: check results + stats queries
  health/            # /healthz, /readyz
  web/               # HTML pages, templates/, static/
  worker/            # __main__.py, checker.py, metrics.py
migrations/          # numbered .sql files
tests/
```

Rules:
- Routes never contain SQL, and services never import `flask.request` or `jsonify`.
- Use **raw SQL with psycopg 3** and always parameterize queries (`%(name)s`); never build SQL with f-strings.
- Repositories don't open or close connections themselves: they take one from `pulse.db.get_db()`, and the app's teardown closes it.
- Use absolute imports across features (`from pulse.targets import service`) and `from . import bp` inside a feature.
- Configuration comes only from env vars (`.env` locally, never committed; `.env.example` documents them).

## Tech stack

Python 3.14 · Flask · psycopg 3 · pydantic · httpx (worker) · prometheus_client · gunicorn · pytest · ruff · Docker / Compose · GitHub Actions · AWS (EC2, VPC, ECR) · Terraform · Ansible · Prometheus · Grafana · kind (Kubernetes).

## Commands

These get filled in as the roadmap adds them.

```bash
# local dev (once Phase 1 is done)
docker compose up --build
# tests / lint (once Phase 2 is done)
pytest
ruff check .
```
