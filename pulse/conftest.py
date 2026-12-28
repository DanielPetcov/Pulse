import pytest
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import ConnectionPool

from pulse import config, create_app
from pulse.db import get_db
from pulse.migrate import migrate


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """The tests truncate tables, so never let them touch a real database."""
    dsn = config.TestingConfig.DATABASE_URL
    if not dsn:
        pytest.exit("TEST_DATABASE_URL is not set", returncode=2)
    dbname = str(conninfo_to_dict(dsn).get("dbname") or "")
    if not dbname.endswith("_test"):
        pytest.exit(
            f"Refusing to run: database '{dbname}' must end in '_test'", returncode=2
        )
    migrate(dsn)


@pytest.fixture
def app():
    app = create_app(config.TestingConfig)
    yield app
    pool: ConnectionPool = app.extensions["db_pool"]
    pool.close()


@pytest.fixture
def client(app):
    """A client that sends the API token with every request."""
    client = app.test_client()
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {app.config['API_TOKEN']}"
    return client


@pytest.fixture
def anonymous_client(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_db(app):
    yield
    with app.app_context():
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE targets RESTART IDENTITY CASCADE;")
        conn.commit()
