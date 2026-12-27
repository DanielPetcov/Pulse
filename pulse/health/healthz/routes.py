from . import bp


@bp.get("/")
def get_health():
    return 200
