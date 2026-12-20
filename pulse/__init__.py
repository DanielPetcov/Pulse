from flask import Flask
from dotenv import load_dotenv

from pulse.config import DevelopmentConfig
from pulse.db import init_db, init_schema

def create_app(config_class=DevelopmentConfig) -> Flask:
    load_dotenv()

    app = Flask(__name__, template_folder="web/templates")
    app.config.from_object(config_class)

    init_db(app)
    init_schema(app)

    from .web import bp as web_bp
    app.register_blueprint(web_bp)

    from .target import bp as target_bp
    app.register_blueprint(target_bp)

    return app