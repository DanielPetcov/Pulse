import psycopg
from flask import current_app, jsonify

from . import bp, service


# PoolTimeout and PoolClosed are both subclasses of OperationalError.
@bp.errorhandler(psycopg.OperationalError)
def handle_database_unavailable(err: psycopg.OperationalError):
    current_app.logger.warning("Readiness check failed: %s", err)
    return jsonify({"status": "unavailable"}), 503


@bp.get("")
def get_readyz():
    service.check_database()
    return jsonify({"status": "ready"}), 200
