from flask import Flask

from pulse.config import DevelopmentConfig
from pulse.db import init_db
from pulse.errors import register_error_handlers
from pulse.metrics import init_metrics


def create_app(config_class=DevelopmentConfig) -> Flask:
    app = Flask(
        __name__,
        template_folder="web/templates",
        static_folder="web/static",
    )
    app.config.from_object(config_class)

    init_db(app)
    register_error_handlers(app)
    init_metrics(app)

    from .web import bp as web_bp

    app.register_blueprint(web_bp)

    from .target import bp as target_bp

    app.register_blueprint(target_bp)

    from .checks import bp as checks_bp

    app.register_blueprint(checks_bp)

    from .health.healthz import bp as healthz_bp

    app.register_blueprint(healthz_bp)

    from .health.readyz import bp as readyz_bp

    app.register_blueprint(readyz_bp)

    return app
