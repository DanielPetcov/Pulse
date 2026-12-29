from datetime import UTC, datetime

import pytest
from prometheus_client import REGISTRY

from pulse.worker import metrics
from pulse.worker.checker import CheckResult

TARGET = {"id": 1, "name": "Site"}
LABELS = {"target_id": "1", "target": "Site"}


@pytest.fixture(autouse=True)
def clean_metrics():
    yield
    metrics.forget_missing([])


def result(ok, latency_ms=None):
    return CheckResult(datetime.now(UTC), ok=ok, latency_ms=latency_ms)


def value(name, labels=LABELS):
    return REGISTRY.get_sample_value(name, labels)


def test_record_check():
    checks_down = value("pulse_checks_total", {"result": "down"})

    metrics.record_check(TARGET, result(True, latency_ms=250))
    assert value("pulse_probe_up") == 1

    metrics.record_check(TARGET, result(False))
    assert value("pulse_probe_up") == 0
    assert value("pulse_checks_total", {"result": "down"}) == checks_down + 1
    # The failed check has no latency, so only the first one is counted
    assert value("pulse_probe_latency_seconds_count") == 1
    assert value("pulse_probe_latency_seconds_sum") == 0.25


def test_paused_deleted_and_renamed_targets_disappear():
    metrics.record_check(TARGET, result(False))

    metrics.forget_missing([TARGET])
    assert value("pulse_probe_up") == 0

    metrics.forget_missing([{"id": 1, "name": "New name"}])
    assert value("pulse_probe_up") is None
    assert value("pulse_probe_latency_seconds_count") is None
