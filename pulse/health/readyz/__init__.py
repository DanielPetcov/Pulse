from flask import Blueprint

bp = Blueprint("readyz", __name__, url_prefix="/readyz")

from . import routes
