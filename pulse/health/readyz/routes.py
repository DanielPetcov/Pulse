from flask import current_app, jsonify
from psycopg.errors import OperationalError
from psycopg_pool import PoolTimeout

from . import bp
from .service import get_one


@bp.errorhandler(OperationalError)
def handle_database_operational_error(err: OperationalError):
    return jsonify({"error": "Database operational error", "details": str(err)}), 503


@bp.errorhandler(PoolTimeout)
def handle_pool_timeout(err: PoolTimeout):
    return jsonify({"error": "Database PoolTimeout", "details": str(err)}), 503


@bp.errorhandler(Exception)
def handle_unexpected_error(err: Exception):
    current_app.logger.exception("Unhandled error in readyz blueprint")
    return jsonify({"error": "Internal server error"})


@bp.get("/")
def get_readyz():
    target = get_one()
    return jsonify(target), 200
