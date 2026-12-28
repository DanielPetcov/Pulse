from flask import Blueprint

from pulse.auth import require_token_for_writes

bp = Blueprint("target", __name__, url_prefix="/api")
bp.before_request(require_token_for_writes)

from . import routes
