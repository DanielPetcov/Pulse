from flask import Flask
from config import DevelopmentConfig

def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    from .database import db
    with app.app_context():
        db.init_db()

    from .web import bp as web_bp
    app.register_blueprint(web_bp)

    from .api import bp as api_bp
    app.register_blueprint(api_bp)

    return app