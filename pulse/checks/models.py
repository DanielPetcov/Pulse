from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field

WINDOWS = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}


class StatsQuery(BaseModel):
    window: Literal["1h", "24h", "7d"] = "24h"


class ChecksQuery(BaseModel):
    limit: int = Field(default=50, ge=1, le=500)


class TargetStats(BaseModel):
    """Everything except target_id and checks is None without any checks."""

    target_id: int
    checks: int
    uptime_percent: float | None
    avg_latency_ms: int | None
    p95_latency_ms: int | None
    last_ok: bool | None
    last_status_code: int | None
    last_error: str | None
    last_checked_at: datetime | None


class Check(BaseModel):
    checked_at: datetime
    ok: bool
    status_code: int | None
    latency_ms: int | None
    error: str | None
