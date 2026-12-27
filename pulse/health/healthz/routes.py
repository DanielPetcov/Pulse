from flask import jsonify

from . import bp


@bp.get("")
def get_health():
    return jsonify({"status": "ok"}), 200
