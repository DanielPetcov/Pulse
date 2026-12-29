from prometheus_client import Counter, Gauge, Histogram

from .checker import CheckResult

PORT = 8001

PROBE_LABELS = ["target_id", "target"]

PROBE_UP = Gauge(
    "pulse_probe_up", "1 if the last check succeeded, otherwise 0", PROBE_LABELS
)
PROBE_LATENCY = Histogram(
    "pulse_probe_latency_seconds",
    "Response time of the targets",
    PROBE_LABELS,
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 3, 5),
)
CHECKS = Counter("pulse_checks_total", "Checks by result", ["result"])
LOOP_DURATION = Gauge(
    "pulse_worker_loop_duration_seconds", "Duration of the last batch of checks"
)
LAST_LOOP = Gauge(
    "pulse_worker_last_loop_timestamp_seconds",
    "Unix time of the last loop that finished without a database error",
)

# Create both, so they start at 0 instead of being missing until the first one.
CHECKS.labels("up")
CHECKS.labels("down")

_exported: set[tuple[str, str]] = set()


def _labels(target: dict) -> tuple[str, str]:
    return str(target["id"]), target["name"]


def record_check(target: dict, result: CheckResult) -> None:
    labels = _labels(target)
    _exported.add(labels)
    PROBE_UP.labels(*labels).set(result.ok)
    CHECKS.labels("up" if result.ok else "down").inc()
    latency = PROBE_LATENCY.labels(*labels)
    if result.latency_ms is not None:
        latency.observe(result.latency_ms / 1000)


def forget_missing(enabled_targets: list[dict]) -> None:
    """Drop the metrics of deleted, paused and renamed targets.

    Otherwise a deleted target that was down would keep its alert firing.
    """
    for labels in _exported - {_labels(target) for target in enabled_targets}:
        PROBE_UP.remove(*labels)
        PROBE_LATENCY.remove(*labels)
        _exported.discard(labels)
