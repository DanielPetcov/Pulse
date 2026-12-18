import sqlite3
from flask import g, current_app
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

schema_path = BASE_DIR / "schema.sql"
sql_script = schema_path.read_text("utf-8")

def get_db() -> sqlite3.Connection:
    db = getattr(g, '_database', None)

    DATABASE = current_app.config['DATABASE_URI']

    if db is None:
        db = g._database = sqlite3.connect(DATABASE, timeout=10.0)
    return db

def close_db():
    db: sqlite3.Connection | None = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript(sql_script)
    close_db()
