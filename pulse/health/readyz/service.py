from pulse.db import get_db

from .repository import ReadyzRepository


def check_database() -> None:
    ReadyzRepository(get_db(timeout=2.0)).ping()
