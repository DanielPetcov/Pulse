"""Request metrics of the API. The worker has its own in pulse/worker/metrics.py."""

import os
import time

from flask import Flask, Response, g, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from prometheus_client.multiprocess import MultiProcessCollector

REQUESTS = Counter(
    "pulse_http_requests_total",
    "HTTP requests handled by the API",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "pulse_http_request_duration_seconds",
    "Time to handle an HTTP request",
    ["method", "endpoint"],
)


def init_metrics(app: Flask) -> None:
    @app.before_request
    def start_timer():
        g.request_start = time.perf_counter()

    @app.after_request
    def record_request(response: Response) -> Response:
        # Label with the route (/api/targets/<int:target_id>), never the real
        # path: every distinct label value is a new time series, so scanners
        # asking for random paths could create millions of them.
        if request.url_rule is None:
            method, endpoint = "other", "unmatched"
        else:
            method, endpoint = request.method, request.url_rule.rule

        REQUESTS.labels(method, endpoint, response.status_code).inc()
        LATENCY.labels(method, endpoint).observe(time.perf_counter() - g.request_start)
        return response

    @app.get("/metrics")
    def metrics() -> Response:
        registry = REGISTRY
        if "PROMETHEUS_MULTIPROC_DIR" in os.environ:  # set in gunicorn.conf.py
            registry = CollectorRegistry()
            MultiProcessCollector(registry)
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)
