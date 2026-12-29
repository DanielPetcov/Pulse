import os
import tempfile

bind = "0.0.0.0:8000"
worker_class = "gthread"
workers = 2
threads = 4
timeout = 60
graceful_timeout = 30

# Each gunicorn worker is a separate process with its own counters. With this
# directory set, prometheus_client shares them through files, so /metrics
# returns the totals and not the numbers of whichever worker answered.
# It must be set before the app is imported. A new directory on every start
# means no values are left over from the previous run.
os.environ.setdefault(
    "PROMETHEUS_MULTIPROC_DIR", tempfile.mkdtemp(prefix="pulse-metrics-")
)


def child_exit(server, worker):
    from prometheus_client import multiprocess

    multiprocess.mark_process_dead(worker.pid)
