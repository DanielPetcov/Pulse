from pathlib import Path

import psycopg
from flask import Flask, current_app, g
from psycopg_pool import ConnectionPool

SCHEMA_PATH = Path(__file__).resolve().parent / "database" / "schema.pgsql"


def init_db(app: Flask) -> None:
    dsn = app.config.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")

    pool = ConnectionPool(
        conninfo=dsn,
        min_size=1,
        max_size=10,
        open=True,
        # Replace connections that died, for example after a Postgres restart.
        check=ConnectionPool.check_connection,
    )
    app.extensions["db_pool"] = pool
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        init_schema(app)
        print("Database schema initialized.")


def init_schema(app: Flask) -> None:
    pool: ConnectionPool = app.extensions["db_pool"]
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with pool.connection() as conn:
        conn.execute(sql)
        conn.commit()


def get_db(timeout: float | None = None) -> psycopg.Connection:
    if "db" not in g:
        pool: ConnectionPool = current_app.extensions["db_pool"]
        g.db = pool.getconn(timeout)
    return g.db


def close_db(exc: BaseException | None = None) -> None:
    conn: psycopg.Connection | None = g.pop("db", None)
    if conn is not None:
        if exc is not None:
            conn.rollback()
        pool: ConnectionPool = current_app.extensions["db_pool"]
        pool.putconn(conn)
