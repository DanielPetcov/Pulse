from pulse.db import get_db

from .repository import ReadyzRepository


def get_one():
    repo = ReadyzRepository(get_db(2.0))
    target = repo.get_one()
    return target
