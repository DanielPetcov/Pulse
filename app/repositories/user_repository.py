import sqlite3
from app.database.db import get_db
from app.models.users_models import UserCreate

def get_all():
    query = "SELECT id, username FROM users;"
    
    db = get_db()
    db.row_factory = sqlite3.Row
    cu = db.cursor()

    cu.execute(query)
    rows = cu.fetchall()

    cu.close()
    db.close()
    
    return [dict(row) for row in rows]

def create(user_data: UserCreate):
    query = "INSERT INTO users (username) VALUES (:username)"

    db = get_db()
    cu = db.cursor()

    cu.execute(query, user_data.model_dump())

    db.commit()

    id = cu.lastrowid

    cu.close()
    db.close()

    return id