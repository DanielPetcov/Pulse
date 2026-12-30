# Pulse roadmap

Each step is small enough for one sitting. The owner implements every step first; Claude gives hints, reviews, and takes over only when asked (see `CLAUDE.md`).

Format: `- [ ] **ID**: task`, followed by **Done when**, the check that proves the step works. Tick the box and add a line to the [Done log](#done-log) when a step is finished.

Target weeks follow `plan.md`. The milestone that matters most is **M2 (end of Week 2): a green CI badge and a README, because that's when you start applying.**

---

## Already done (learning sandbox, before Pulse)

- Flask app factory, `web` and `api` blueprints, templates and static files
- Layered `users` feature: pydantic model → service → repository (SQLite, raw SQL)
- XSS-safe DOM rendering in `main.js` (`textContent` instead of `innerHTML`)
- Config class read from `.env`, git repository with 4 commits

Known problems carried over (fixed in Phase 0): `run.py` uses a relative import and doesn't start, repositories close the shared connection, no teardown, no `requirements.txt`.

---

## Phase 0: Restructure into a feature-based layout (Week 1, Dec 18–19)

Concepts: Python packages and imports, Flask blueprints per feature, app factory, psycopg 3, connection lifecycle.

- [x] **0.1**: Rename the package `app/` → `pulse/` and fix `run.py` (`from pulse import create_app`). Move `config.py` into `pulse/config.py`.
  - Done when: `python run.py` starts and `/` renders.
- [x] **0.2**: Create `requirements.txt` (flask, psycopg[binary], pydantic, python-dotenv), plus `.env.example` listing every variable without real values.
  - Done when: `pip install -r requirements.txt` in a fresh venv is enough to run the app.
- [x] **0.3**: Create feature folders `pulse/targets/` (routes, service, repository, schemas) and `pulse/web/`. Delete the `users` sandbox feature, or keep it in git history only.
  - Done when: the tree matches "Code layout" in `CLAUDE.md`, and each feature registers its own blueprint in `create_app()`.
- [x] **0.4**: Run Postgres locally in a single container for now: `docker run -d --name pulse-db -e POSTGRES_PASSWORD=... -p 5432:5432 -v pulse-pg:/var/lib/postgresql/data postgres:17`.
  - Done when: `psql -h localhost -U postgres` connects.
  - Interview check: in `-p 5432:5432`, which side is the host? And why the `-v`?
- [x] **0.5**: Rewrite `pulse/db.py` for psycopg 3:
  - `get_db()` stores the connection in `g` and uses `row_factory=dict_row`.
  - `close_db(e=None)` takes the connection out of `g` with `g.pop` and closes it.
  - Register it with `app.teardown_appcontext`. Read `DATABASE_URL` from config.
  - Done when: two queries in one request work, and repositories never call `.close()`.
- [x] **0.6**: Migrations: create `migrations/001_init.sql` (schema below) and a tiny `python -m pulse.migrate` (or `flask db-migrate`) command. It applies the files in order and records them in a `schema_migrations` table.
  - Done when: running it twice is harmless, and `\dt` shows `targets`, `check_results` and `schema_migrations`.

Schema for `001_init.sql`:

```sql
targets(id serial PK, name text not null, url text not null unique,
        interval_seconds int not null default 30, enabled bool not null default true,
        created_at timestamptz not null default now())
check_results(id bigserial PK, target_id int not null references targets(id) on delete cascade,
              checked_at timestamptz not null default now(), ok bool not null,
              status_code int null, latency_ms int null, error text null)
index on check_results (target_id, checked_at desc)
```

## Phase 1: Docker and Compose (Week 1, Dec 19–20)

Concepts: image layers and caching, multi-stage builds, non-root user, `.dockerignore`, compose networks and service DNS, volumes, healthchecks, `depends_on: condition`.

- [x] **1.1**: Write `.dockerignore` (`.venv`, `.env`, `__pycache__`, `.git`, `instance/`).
- [x] **1.2**: Write a multi-stage `Dockerfile`: a builder stage installs the dependencies, and a slim runtime stage runs as a non-root user with `gunicorn -b 0.0.0.0:8000 "pulse:create_app()"`.
  - Done when: `docker build -t pulse .` works and the image is under about 200 MB. Check with `docker images`.
- [x] **1.3**: Write `compose.yaml` with two services, `db` (postgres with a named volume and a `pg_isready` healthcheck) and `api` (built from `.`, `depends_on: db: condition: service_healthy`, env from `.env`, port `8000:8000`).
  - Done when: `docker compose up --build` gives a working `/`, and the data survives `docker compose down` (without `-v`).
  - Interview check: why does `api` reach the database at host `db` and not `localhost`?
- [x] **1.4**: Run migrations automatically. Pick one: an entrypoint script, or a one-shot `migrate` service in compose. Write down why you picked it.
  - Done when: a fresh `docker compose down -v && docker compose up` produces working tables.
- [x] **1.5**: First README: what Pulse is, the architecture diagram, how to run it with compose.
  - Done when: someone else could clone the repo and run it in 2 commands.

## Phase 2: Core API and tests (Week 2, Dec 21)

Concepts: REST design, status codes (201/400/404/409/422), validation, separation of layers, pytest fixtures, test database.

- [x] **2.1**: `POST /api/targets`: validate with pydantic (`HttpUrl`, name length, interval between 10 and 3600). Return 201 with the created target, and 409 for a duplicate URL (catch `psycopg.errors.UniqueViolation` in the service layer).
- [x] **2.2**: `GET /api/targets`, `GET /api/targets/<id>` (404 if missing), `DELETE /api/targets/<id>` (204), and `PATCH /api/targets/<id>` (enable/disable).
- [x] **2.3**: The `health` feature: `/healthz` always returns 200 (the process is alive), and `/readyz` runs `SELECT 1` (503 if the database is down).
  - Interview check: what's the difference between liveness and readiness, and who uses each one (Docker healthcheck, Kubernetes probes, load balancer)?
- [x] **2.4**: JSON error handlers for 404, 405 and 500, so the API never returns HTML errors.
- [x] **2.5**: Set up pytest: a `tests/conftest.py` with an app fixture pointed at a test database, and a fixture that cleans the tables. Test happy paths and one error case per endpoint.
  - Done when: `pytest` passes locally against the compose database.
- [x] **2.6**: Add `ruff` (lint and format) with its config in `pyproject.toml`.
  - Done when: `ruff check .` and `ruff format --check .` are clean.
- [x] **2.7**: Web UI: the index page lists the targets and has an add form, using `fetch` and the DOM API as in the sandbox.

## Phase 3: CI with GitHub Actions (Week 2, Dec 22)

Concepts: workflow triggers, jobs and steps, service containers, caching, secrets, image tags (commit SHA versus `latest`), registries.

- [x] **3.1**: Push the repository to GitHub and set up a branch workflow: work on feature branches and merge to `main` through pull requests.
- [x] **3.2**: `.github/workflows/ci.yml`, job `test`: checkout, setup-python with pip cache, ruff, then pytest against a `postgres` service container.
  - Done when: a PR shows a green check, and a deliberately failing test turns it red.
- [x] **3.3**: Job `build`, which runs on `main` only and needs `test`: build the image and push it to GHCR, tagged with `sha-<short>` and `latest`. Use the Docker layer cache.
- [x] **3.4**: Add the CI badge to the README. **→ Milestone M2 (with 5.x): start applying.**

## Phase 4: Worker (Week 2, Dec 23)

Concepts: separate processes versus threads, concurrency for I/O (thread pool or asyncio), timeouts, graceful shutdown (SIGTERM), idempotency.

- [x] **4.1**: `pulse/worker/checker.py`: `check(url) -> CheckResult` uses httpx with a 5 s timeout and measures latency with `time.perf_counter()`. Timeouts and DNS failures become `ok=False` plus an `error` instead of crashing.
  - Done when: unit tests cover a 200, a 500 and a timeout. Mock them with `respx` or a local test server.
- [x] **4.2**: `pulse/worker/__main__.py`, the loop: load enabled targets that are due, check them concurrently (`ThreadPoolExecutor`, capped at about 10), and batch-insert the results. Sleep until the next tick.
- [x] **4.3**: Graceful shutdown: catch SIGTERM and SIGINT, finish the current batch, then exit.
  - Done when: `docker stop` exits in under 2 s without a stack trace.
- [x] **4.4**: Add a `worker` service to compose (same image, `command: python -m pulse.worker`).
  - Done when: rows appear in `check_results` every 30 s for each target.

## Phase 5: Stats and SQL (Week 2, Dec 24)

Concepts: aggregation, `GROUP BY`, `FILTER`, `percentile_cont`, window functions, `EXPLAIN ANALYZE`, indexes, transactions.

- [x] **5.1**: `GET /api/targets/<id>/stats?window=24h`: uptime % (`avg(ok::int)`), average and p95 latency (`percentile_cont(0.95) within group`), check count, last status and last checked time. Use a single query.
- [x] **5.2**: `GET /api/targets/<id>/checks?limit=50`: the most recent results, newest first.
- [x] **5.3**: `GET /api/targets/stats`: a summary for all targets in one query (JOIN plus GROUP BY, without one query per target).
- [x] **5.4**: Run `EXPLAIN ANALYZE` on the stats query with and without the `(target_id, checked_at desc)` index, using about 100k fake rows (`generate_series`). Paste the numbers into `docs/notes.md`.
- [x] **5.5**: Retention: `migrations/` plus a `scripts/cleanup.sh` that deletes results older than 7 days, run from cron or a systemd timer. This ties into the Week 1 Linux practice.

## Phase 6: Manual AWS deployment (end of Week 2, Dec 24–27 light days)

Concepts: IAM users and roles, regions and AZs, VPC, subnets, internet gateway, security groups, EC2, SSH keys, budgets.

- [ ] **6.1**: Create the AWS account and lock it down: MFA on root, an IAM admin user, and a **billing budget alert at $5**.
- [ ] **6.2**: Click through the setup by hand once: launch a t3.micro EC2 instance in the default VPC, with a security group allowing 22 and the web port from your IP only. The IP is a variable, because it can change.
- [ ] **6.3**: SSH in, install Docker, copy `compose.yaml`, pull the image from GHCR, and run it.
  - Done when: Pulse responds on the instance's public IP.
- [ ] **6.4**: Write down every manual step in `docs/notes.md`. That list is what Terraform and Ansible will replace.
- [ ] **6.5**: Tear it all down by hand and check the billing page.

## Phase 7: Terraform (Week 3, Dec 28–30)

Concepts: providers, resources, data sources, variables and outputs, state (local versus an S3 backend), `plan`/`apply`/`destroy`, modules.

- [x] **7.1**: `infra/terraform/`: provider, VPC, public subnet, internet gateway, route table, security group, key pair and EC2 instance. Variables for region, instance type and your IP; outputs for the public IP.
- [ ] **7.2**: Remote state in an S3 bucket with state locking.
- [ ] **7.3**: `destroy` and `apply` twice, and confirm everything comes back identical.
  - Done when: one command creates the full infrastructure from nothing.
- [x] **7.4** (stretch): A CI job that runs `terraform fmt -check` and `terraform validate` on PRs.

## Phase 8: Ansible and continuous deployment (Week 3, Dec 31–Jan 2)

Concepts: inventory, playbooks, roles, idempotency, templates, secrets, SSH from CI, deployment strategies.

- [x] **8.1**: `infra/ansible/`: a playbook that installs Docker, creates the app user, templates `.env` and `compose.yaml`, and runs `docker compose up -d`.
  - Done when: running it twice reports `changed=0` the second time.
- [ ] **8.2**: A CD job in GitHub Actions: on `main` after `build`, SSH to the instance (key stored in secrets), pull the new image tag and restart. Check `/readyz` afterwards and fail the job if it isn't ready.
  - Done when: a push to `main` updates the live app with no manual step. **→ Milestone M3.**
- [x] **8.3**: Document rollback: how to redeploy the previous `sha-` tag.
- [ ] **8.4**: Draw the architecture diagram (app plus infrastructure plus pipeline) for the README.

## Phase 9: Observability (Week 4, Jan 4–5)

Concepts: metric types (counter, gauge, histogram), labels and cardinality, scraping, PromQL, RED and USE methods, alerting.

- [x] **9.1**: API metrics with `prometheus_client`: a request counter and a latency histogram labeled by endpoint and status. Expose them at `/metrics`.
- [x] **9.2**: Worker metrics on their own port: `pulse_probe_up{target}`, a `pulse_probe_latency_seconds{target}` histogram, a `pulse_checks_total{result}` counter, and a gauge for the last loop's duration.
  - Design note: the diagram has Prometheus scraping only the API. Scraping the worker as well avoids recomputing metrics from the database on every scrape.
- [x] **9.3**: Add `prometheus` (scrape config for api and worker) and `grafana` (provisioned datasource and dashboard JSON stored in the repository) to compose.
- [x] **9.4**: A dashboard showing uptime per target, latency p95, API request rate and error rate, and worker loop duration.
- [x] **9.5**: One alert rule, for example "target down for 2 minutes" or "worker hasn't checked in for 2 minutes", routed through Grafana alerting or Alertmanager.

## Phase 10: Kubernetes (cut from the Dec 30 scope, possible later addition)

Concepts: Pod, Deployment, Service, ConfigMap, Secret, probes, rolling update, `kubectl` debugging.

- [ ] **10.1**: Create a cluster with `kind`, and write `k8s/` manifests: Postgres (StatefulSet plus PVC, or keep it simple with a Deployment plus PVC), an api Deployment with a Service, and a worker Deployment.
- [ ] **10.2**: Liveness probe on `/healthz` and readiness probe on `/readyz`; configuration through a ConfigMap and the password through a Secret.
- [ ] **10.3**: Practice `kubectl logs`, `describe`, `rollout status`, `rollout undo`, and `port-forward`.
  - Done when: you can roll out a new image tag and roll it back.

## Phase 11: Polish and interview prep (Week 4, Jan 8–10)

- [ ] **11.1**: Troubleshooting drills: wrong port, bad image tag, database down, full disk, an expired SSH key in CI. Write the symptom → cause → fix for each in `docs/troubleshooting.md`.
- [ ] **11.2**: Final README: features, architecture diagram, how to run it locally, CI/CD flow, infrastructure, monitoring screenshots, design decisions and trade-offs, and a note on how AI was used.
- [ ] **11.3**: Practice explaining the project in 2 minutes and in 10 minutes.

## Phase 12: Performance and limits (replaces the AWS deployment)

Concepts: throughput versus latency, percentiles, saturation, bottlenecks, capacity planning.

- [x] **12.1**: API load test: find the request rate where latency or errors become unacceptable, with fixed CPU and memory limits, so the results can be repeated.
- [x] **12.2**: Worker capacity: how many targets can be checked on time, with fast targets and with targets that time out.
- [x] **12.3**: Database growth: how the stats query behaves with millions of check results.
- [x] **12.4**: Find the bottleneck of each limit, fix what is worth fixing, and measure again.
- [x] **12.5**: Write the method, results and limits in `docs/performance.md`.

## Stretch ideas (only if time allows)

- Several worker replicas without double-checking targets: `SELECT ... FOR UPDATE SKIP LOCKED`, a good system-design talking point.
- Per-target intervals, keyword checks (the page body contains X), TLS certificate expiry checks.
- Notifications (email or a webhook) when a target goes down and comes back up.
- A status page per target.

---

## Done log

<!-- Add a line when a step is finished: YYYY-MM-DD: ID: short note -->

- 2026-12-17: sandbox: Flask layered structure, users API, first 4 commits
- 2026-12-18: planning: CLAUDE.md and ROADMAP.md created
- 2026-12-27: 2.3, 2.4, 2.5 repaired after an audit: `/healthz` returned 500, API errors were HTML, static files were 404, disabled targets disappeared from the API, an empty PATCH returned 500, tests could truncate the dev database. Tests went from 6 to 17
- 2026-12-28: decisions: Kubernetes (Phase 10) cut to meet the Dec 30 deadline; public access limited to the owner's IP
- 2026-12-28: step 1 repairs committed, PR #1 opened
- 2026-12-28: 0.6, 1.3, 1.4, 1.5: numbered migrations with `python -m pulse.migrate`, run by a one-shot `migrate` service in compose. Chosen over an entrypoint script because it runs once instead of once per app container, and a failed migration stops the app from starting. First README
- 2026-12-28: 3.2, 3.3, 3.4: lint, test and image publishing written; tick them once they have run on GitHub
- 2026-12-28: 3.2, 3.3, 3.4: lint, test and build passed on `main`, image published to GHCR
- 2026-12-28: 4.1–4.4: worker with concurrent checks and graceful shutdown. Added beyond the plan: private and internal addresses are refused (SSRF), and writes need `API_TOKEN`
- 2026-12-29: 5.1–5.5, 2.7: stats and history endpoints, index measurements in `docs/notes.md`, `scripts/cleanup.sh` (scheduled later by Ansible), web page
- 2026-12-29: 9.1–9.4: API and worker metrics, Prometheus, Grafana dashboard. 9.5: three tested alert rules work, but notifications are not routed anywhere yet, so it stays open
- 2026-12-30: decision: no AWS, because the account has no free credits. Phase 6, 7.2, 7.3 and 8.2 are cut
- 2026-12-30: 7.1, 7.4, 8.1, 8.3: Terraform is written, validated in CI and planned against AWS, but never applied. Ansible, deployment, rollback and a reboot are tested on a temporary server in a container
- 2026-12-30: 12.1–12.5: load tests in `performance/`, results in `docs/performance.md`. The stats query was the bottleneck (4 → 20–33 requests/s), worker concurrency raised from 10 to 50, Postgres shared memory fixed
- 2026-12-30: 9.5: decision: alerts stay visible in Grafana and Prometheus only, without notifications
- 2026-12-30: visual version of the performance report in `docs/performance.html`
