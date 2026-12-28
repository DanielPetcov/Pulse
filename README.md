# Pulse

[![CI](https://github.com/DanielPetcov/Pulse/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/DanielPetcov/Pulse/actions/workflows/ci.yaml)

Pulse is a small uptime monitoring service. You register URLs, a worker checks them on a schedule, and the API reports uptime and latency. It is a DevOps portfolio project, so the app is small on purpose and most of the work is in how it is built, tested, deployed and monitored.

**Status:** the targets API, the worker, migrations and CI work. Stats, monitoring and AWS deployment are in progress; see the [roadmap](docs/ROADMAP.md).

## Architecture

```mermaid
flowchart LR
    client[Client] -->|HTTP| api[Pulse API<br/>Flask + gunicorn]
    api --> db[(Postgres)]
    worker[Worker] --> db
    worker -->|checks| sites[Monitored sites]
    prometheus[Prometheus<br/><i>planned</i>] -.->|scrapes| api
    prometheus -.->|scrapes| worker
    grafana[Grafana<br/><i>planned</i>] -.-> prometheus
```

## Run it

You need Docker with Compose.

```bash
cp .env.example .env
docker compose up --build
```

Then open <http://localhost:8000>. Migrations run automatically before the app starts.

The worker checks every enabled target at its own interval. It follows redirects, gives up after 5 seconds, and refuses private and internal addresses, so Pulse can't be used to reach its own network.

## API

Reading is open. Adding, changing and deleting targets needs the `API_TOKEN` from `.env`.

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/targets` | List all targets |
| `POST` | `/api/targets` | Add a target |
| `GET` | `/api/targets/<id>` | Get one target |
| `PATCH` | `/api/targets/<id>` | Change the name, interval or enabled state |
| `DELETE` | `/api/targets/<id>` | Delete a target |
| `GET` | `/healthz` | Liveness: the process is running |
| `GET` | `/readyz` | Readiness: the database is reachable |

```bash
curl -X POST http://localhost:8000/api/targets \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name": "Example", "url": "https://example.com", "interval_seconds": 60}'
```

## Development

```bash
# tests, in a container with a temporary database
docker compose --profile test run --rm --build web-test

# lint and format
ruff check .
ruff format .
```

To change the database schema, add the next numbered file to `migrations/`, for example `002_add_column.sql`. Never edit a migration that has already been applied.

## CI

Every pull request runs lint and tests. When a change reaches `main`, CI also builds the image and pushes it to the GitHub Container Registry, tagged with the commit (`sha-<commit>`) and `latest`.
