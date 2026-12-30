"""Measure the limits of Pulse. Needs Docker and openssl, nothing else.

    python performance/run.py api      requests per second of each endpoint
    python performance/run.py worker   how many sites can be checked on time
    python performance/run.py schedule how punctual the worker is with 2,100 sites
    python performance/run.py data     response time as the history grows

It uses its own containers and volumes (project "pulse-perf") and deletes them
at the end. Results are printed as JSON lines.
"""

import json
import os
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "performance" / ".work"
CONCURRENCY = int(os.environ.get("WORKER_CONCURRENCY", "50"))
BASE = "http://127.0.0.1:18000"
CHECKS_PER_TARGET = 20_160  # 7 days, one check every 30 seconds

ENV = {k: v for k, v in os.environ.items() if not k.startswith("POSTGRES_")}
ENV |= {
    "POSTGRES_USER": "pulse",
    "POSTGRES_PASSWORD": "perf",
    "POSTGRES_DB": "pulse",
    "API_TOKEN": "perf",
    "FLASK_ENV": "production",
    "WORKER_CONCURRENCY": str(CONCURRENCY),
}


def run(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        args, cwd=ROOT, env=ENV, input=stdin, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise SystemExit(f"{' '.join(args[:8])} failed:\n{result.stderr[-2000:]}")
    return result.stdout.strip()


def compose(*args: str, stdin: str | None = None) -> str:
    files = ("-f", "compose.yaml", "-f", "performance/compose.perf.yaml")
    return run("docker", "compose", *files, *args, stdin=stdin)


def sql(query: str) -> str:
    psql = ("psql", "-U", "pulse", "-d", "pulse", "-qAt", "-v", "ON_ERROR_STOP=1")
    return compose("exec", "-T", "db", *psql, stdin=query)


def report(**values) -> None:
    print(json.dumps(values), flush=True)


def wait_until_ready() -> None:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"{BASE}/readyz", timeout=2)
            return
        except OSError:
            time.sleep(0.5)
    raise SystemExit("Pulse did not become ready")


class CpuMonitor:
    """The highest CPU use of each container, where 100% is one CPU.

    It includes the fake site. If that is near its own maximum (400%), the test
    measures the fake site instead of Pulse.
    """

    def __enter__(self):
        self.peak: dict[str, float] = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._sample)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join()

    def _sample(self) -> None:
        line = "{{.Name}} {{.CPUPerc}}"
        while not self._stop.is_set():
            output = run("docker", "stats", "--no-stream", "--format", line)
            for name, percent in map(str.split, output.splitlines()):
                if not name.startswith("pulse-perf-"):
                    continue
                service = name.split("-")[2]
                value = float(percent.rstrip("%"))
                self.peak[service] = max(self.peak.get(service, 0), value)


def seed(targets: int) -> None:
    """Paused targets with a full week of history each."""
    sql(f"""
        TRUNCATE targets RESTART IDENTITY CASCADE;
        INSERT INTO targets (name, url, enabled)
        SELECT 'Site ' || i, 'https://site.test/' || i, FALSE
        FROM generate_series(1, {targets}) i;
        INSERT INTO check_results (target_id, checked_at, ok, status_code, latency_ms)
        SELECT t, NOW() - make_interval(secs => n * 30), random() > 0.01, 200,
               (50 + random() * 300)::int
        FROM generate_series(1, {CHECKS_PER_TARGET}) n,
             generate_series(1, {targets}) t;
        """)
    sql("VACUUM ANALYZE check_results")


def test_api() -> None:
    compose("up", "-d", "--build", "web")
    wait_until_ready()
    seed(50)
    levels = {
        "/healthz": "200,500,1000,1500,2000",
        "/api/targets": "100,300,500,700,900",
        "/api/targets/1/stats": "25,50,100,200,300",
        "/api/targets/stats": "2,5,10,20,40",
    }
    for path, rates in levels.items():
        with CpuMonitor() as cpu:
            output = run(
                *("docker", "run", "--rm", "--network=host", "--cpuset-cpus=8-11"),
                *("-v", f"{ROOT}/performance/api.js:/api.js:ro"),
                *("-e", f"RATES={rates}", "-e", f"URL={BASE}{path}"),
                *("grafana/k6:2.4.0", "run", "--quiet", "/api.js"),
            )
        for level in json.loads(output.splitlines()[-1]):
            report(path=path, **level)
        report(path=path, peak_cpu_percent=cpu.peak)


def test_worker() -> None:
    """Give the worker more than it can do and count what it finishes."""
    compose("up", "-d", "--build", "worker", "site")
    for kind, targets in (("fast", 80 * CONCURRENCY), ("dead", 6 * CONCURRENCY)):
        compose("stop", "worker")
        sql(f"""
            TRUNCATE targets RESTART IDENTITY CASCADE;
            INSERT INTO targets (name, url, interval_seconds)
            SELECT '{kind} ' || i, 'https://site.test/{kind}/' || i, 10
            FROM generate_series(1, {targets}) i;
            """)
        start = time.time()
        with CpuMonitor() as cpu:
            compose("start", "worker")
            # Every target is due at once, and one batch saves all the results
            while sql("SELECT COUNT(*) FROM check_results") == "0":
                if time.time() - start > 120:
                    raise SystemExit("The worker did not finish in 2 minutes")
                time.sleep(1)
        # The first CONCURRENCY checks start together, so they don't count
        row = sql(f"""
            SELECT json_build_object(
                'checks', COUNT(*),
                'as_expected', COUNT(*) FILTER (WHERE ok = (t.name LIKE 'fast%')),
                'checks_per_second', ROUND((
                    (COUNT(*) - {CONCURRENCY})
                    / EXTRACT(EPOCH FROM MAX(checked_at) - MIN(checked_at))
                )::numeric, 1),
                'median_latency_ms', PERCENTILE_CONT(0.5)
                    WITHIN GROUP (ORDER BY latency_ms),
                'errors', COUNT(DISTINCT c.error))
            FROM check_results c JOIN targets t ON t.id = c.target_id
            WHERE c.id <= {targets}  -- only the first batch
            """)
        values = json.loads(row) | {"peak_cpu_percent": cpu.peak}
        report(sites=kind, concurrency=CONCURRENCY, targets=targets, **values)


def test_schedule() -> None:
    """Check a realistic mix every 30 seconds and measure the real intervals."""
    compose("up", "-d", "--build", "site", "migrate")
    time.sleep(3)
    sql("""
        INSERT INTO targets (name, url, interval_seconds)
        SELECT 'fast ' || i, 'https://site.test/fast/' || i, 30
        FROM generate_series(1, 2000) i;
        INSERT INTO targets (name, url, interval_seconds)
        SELECT 'dead ' || i, 'https://site.test/dead/' || i, 30
        FROM generate_series(1, 100) i;
        """)
    with CpuMonitor() as cpu:
        compose("up", "-d", "worker")
        time.sleep(130)
    row = sql("""
        WITH gaps AS (
            SELECT EXTRACT(EPOCH FROM checked_at - LAG(checked_at)
                OVER (PARTITION BY target_id ORDER BY checked_at)) AS gap
            FROM check_results
        )
        SELECT json_build_object(
            'checks', (SELECT COUNT(*) FROM check_results),
            'median_interval_s', ROUND(PERCENTILE_CONT(0.5)
                WITHIN GROUP (ORDER BY gap)::numeric, 1),
            'p95_interval_s', ROUND(PERCENTILE_CONT(0.95)
                WITHIN GROUP (ORDER BY gap)::numeric, 1),
            'max_interval_s', ROUND(MAX(gap)::numeric, 1))
        FROM gaps WHERE gap IS NOT NULL
        """)
    report(healthy=2000, dead=100, **json.loads(row), peak_cpu_percent=cpu.peak)


def test_data() -> None:
    compose("up", "-d", "--build", "web")
    wait_until_ready()
    for targets in (5, 50, 250):
        seed(targets)
        size = sql("SELECT pg_size_pretty(pg_total_relation_size('check_results'))")
        row = {"targets": targets, "rows": targets * CHECKS_PER_TARGET, "size": size}
        for name, path in {
            "all_stats_ms": "/api/targets/stats",
            "one_stats_ms": "/api/targets/1/stats",
            "history_ms": "/api/targets/1/checks",
        }.items():
            times = []
            for _ in range(10):
                start = time.perf_counter()
                urllib.request.urlopen(BASE + path, timeout=60).read()
                times.append((time.perf_counter() - start) * 1000)
            row[name] = round(statistics.median(times), 1)
        report(**row)


def main() -> None:
    tests = {
        "api": test_api,
        "worker": test_worker,
        "schedule": test_schedule,
        "data": test_data,
    }
    if len(sys.argv) != 2 or sys.argv[1] not in tests:
        raise SystemExit(__doc__)

    WORK.mkdir(exist_ok=True)
    run(
        *("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30"),
        *("-subj", "/CN=site.test", "-addext", "subjectAltName=DNS:site.test"),
        *("-keyout", str(WORK / "key.pem"), "-out", str(WORK / "cert.pem")),
    )
    try:
        tests[sys.argv[1]]()
    finally:
        compose("down", "-v")


if __name__ == "__main__":
    main()
