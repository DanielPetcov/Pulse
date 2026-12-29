from pulse.db import get_db
from pulse.target.errors import TargetNotFoundError
from pulse.target.service import get_target

from .models import WINDOWS, Check, ChecksQuery, StatsQuery, TargetStats
from .repository import CheckRepository


def get_all_stats(query: StatsQuery) -> list[TargetStats]:
    rows = CheckRepository(get_db()).get_stats(WINDOWS[query.window])
    return [TargetStats.model_validate(row) for row in rows]


def get_target_stats(target_id: int, query: StatsQuery) -> TargetStats:
    rows = CheckRepository(get_db()).get_stats(WINDOWS[query.window], target_id)
    if not rows:
        raise TargetNotFoundError(target_id)
    return TargetStats.model_validate(rows[0])


def get_recent_checks(target_id: int, query: ChecksQuery) -> list[Check]:
    get_target(target_id)  # raises TargetNotFoundError
    rows = CheckRepository(get_db()).get_recent(target_id, query.limit)
    return [Check.model_validate(row) for row in rows]
