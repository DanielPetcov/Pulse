import pytest
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool

from pulse import config, create_app
from pulse.db import get_db

load_dotenv(".env.test", override=True)


@pytest.fixture
def app():
    app = create_app(config.TestingConfig)
    yield app
    pool: ConnectionPool = app.extensions["db_pool"]
    pool.close()


@pytest.fixture
def client(app):
    app.testing = True
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_db(app):
    yield
    with app.app_context():
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE targets RESTART IDENTITY CASCADE;")
        conn.commit()
