from flask import Blueprint

bp = Blueprint("target", __name__, url_prefix="/api")

from . import routes
