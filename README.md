# Pulse

[![CI](https://github.com/DanielPetcov/Pulse/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/DanielPetcov/Pulse/actions/workflows/ci.yaml)

Pulse is a small uptime monitoring service. You register URLs, a worker checks them on a schedule, and the API reports uptime and latency. It is a DevOps portfolio project, so the app is small on purpose and most of the work is in how it is built, tested, deployed and monitored.

**Status:** the app, CI, monitoring and server setup work. The AWS part is written but was never applied, because of the cost; see [Infrastructure](#infrastructure).

## Architecture

```mermaid
flowchart LR
    client[Client] -->|HTTP| api[Pulse API<br/>Flask + gunicorn]
    api --> db[(Postgres)]
    worker[Worker] --> db
    worker -->|checks| sites[Monitored sites]
    prometheus[Prometheus] -->|scrapes /metrics| api
    prometheus -->|scrapes /metrics| worker
    grafana[Grafana] --> prometheus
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
| `GET` | `/api/targets/stats` | Uptime and latency of all targets |
| `GET` | `/api/targets/<id>/stats` | Uptime, average and p95 latency, last status |
| `GET` | `/api/targets/<id>/checks` | Latest checks, newest first (`?limit=50`, up to 500) |
| `GET` | `/healthz` | Liveness: the process is running |
| `GET` | `/readyz` | Readiness: the database is reachable |

Stats cover the last 24 hours. Use `?window=1h`, `24h` or `7d` to change that.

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

## Monitoring

`docker compose up` also starts Prometheus and Grafana. Both listen only on this machine.

- **Grafana**, <http://localhost:3000>: log in as `admin` with `GRAFANA_PASSWORD` from `.env`. The Pulse dashboard shows target status, uptime, latency, API traffic and errors, and worker activity.
- **Prometheus**, <http://localhost:9090>: the metrics and the state of the alerts.

| Alert | Fires when |
|---|---|
| `TargetDown` | A target has been down for 2 minutes |
| `PulseProcessDown` | Prometheus can't reach the API or the worker for 2 minutes |
| `WorkerStalled` | The worker runs but hasn't finished a loop for 2 minutes |

Alerts are visible in Prometheus and Grafana. They are not sent to a chat or by email. The rules have their own tests in `monitoring/prometheus/alerts_test.yml`, which run in CI.

## Infrastructure

The design is one AWS server: Terraform creates it, and Ansible sets it up.

**What was really tested:**

| Part | Tested how |
|---|---|
| Terraform | `validate` in CI, and `plan` against a real AWS account. **Never applied**, because the server would cost about $23 a month. |
| Ansible and `deploy.sh` | Run for real in CI on a temporary Ubuntu server in a container: installation, a second run without changes, a deployment and a reboot |
| Deploying from GitHub Actions | The AWS role for it is written, but there is no deploy job, because there is no server |

To repeat the server test, with any published version:

```bash
DEPLOY_TAG=sha-<commit> ./infra/ansible/test/run.sh
```

| Path | What it does |
|---|---|
| `infra/terraform/bootstrap` | State bucket and cost alert. Run once and keep. |
| `infra/terraform/server` | Network, firewall, server, and the role GitHub Actions uses to deploy |
| `infra/ansible` | Installs Docker, writes the settings, starts Pulse, schedules the cleanup |
| `scripts/deploy.sh` | Switches the server to another version, and back if it doesn't become ready |

You need Terraform, Ansible and an AWS login. In both Terraform folders, first copy each `.example` file to the same name without `.example` and fill it in.

```bash
terraform -chdir=infra/terraform/bootstrap init
terraform -chdir=infra/terraform/bootstrap apply

terraform -chdir=infra/terraform/server init -backend-config=backend.hcl
terraform -chdir=infra/terraform/server apply

cd infra/ansible
ansible-playbook -i "$(terraform -chdir=../terraform/server output -raw public_ip)," playbook.yml
```

The server costs money while it exists. This deletes it, **including its database**:

```bash
terraform -chdir=infra/terraform/server destroy
```

To go back to an earlier version, run this on the server. It also happens automatically when a new version doesn't become ready. Migrations are not undone, so each one must also work with the previous version.

```bash
sudo /opt/pulse/scripts/deploy.sh sha-<older commit>
```

Only one IP address can reach the server. Prometheus and Grafana are not public at all; open them through SSH:

```bash
ssh -L 3000:localhost:3000 -L 9090:localhost:9090 ubuntu@<server IP>
```

## Performance

Measured with 2 CPU threads, the size of the planned server, 50 targets and a week of history:

- The worker checked **2,100 sites every 30 seconds**, 100 of them dead, at most 4.4 seconds late.
- The stats behind the web page answer **20 requests per second in under 30 ms**, enough for about 200 open tabs. Before I found and fixed a slow query, they failed at 10.

[docs/performance.md](docs/performance.md) explains the method, the bottlenecks, the fixes and the remaining limits.
The same report with charts and diagrams is in [docs/performance.html](docs/performance.html): download it and open it in a browser.

## Data retention

`scripts/cleanup.sh` deletes check results older than 7 days. Set `RETENTION_DAYS` to change that, and run it daily from cron.

## CI

Every pull request runs lint and tests. When a change reaches `main`, CI also builds the image and pushes it to the GitHub Container Registry, tagged with the commit (`sha-<commit>`) and `latest`.
