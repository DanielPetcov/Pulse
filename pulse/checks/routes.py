from flask import jsonify, request

from . import bp, service
from .models import ChecksQuery, StatsQuery


@bp.get("/targets/stats")
def get_all_stats():
    query = StatsQuery.model_validate(request.args.to_dict())
    stats = service.get_all_stats(query)
    return jsonify([s.model_dump(mode="json") for s in stats]), 200


@bp.get("/targets/<int:target_id>/stats")
def get_target_stats(target_id: int):
    query = StatsQuery.model_validate(request.args.to_dict())
    stats = service.get_target_stats(target_id, query)
    return jsonify(stats.model_dump(mode="json")), 200


@bp.get("/targets/<int:target_id>/checks")
def get_recent_checks(target_id: int):
    query = ChecksQuery.model_validate(request.args.to_dict())
    checks = service.get_recent_checks(target_id, query)
    return jsonify([c.model_dump(mode="json") for c in checks]), 200
