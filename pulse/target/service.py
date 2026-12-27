from psycopg.errors import UniqueViolation
from pydantic import TypeAdapter

from pulse.db import get_db

from .errors import DuplicateTargetError, TargetNotFoundError
from .models.target_create_model import TargetCreateModel
from .models.target_return_model import TargetReturnModel
from .models.target_update_model import TargetUpdateModel
from .repository import TargetRepository

_targets_adapter = TypeAdapter(list[TargetReturnModel])


def get_targets() -> list[TargetReturnModel]:
    repo = TargetRepository(get_db())
    targets = repo.get_all()
    return _targets_adapter.validate_python(targets)


def get_target(target_id: int) -> TargetReturnModel:
    repo = TargetRepository(get_db())
    target = repo.get_one(target_id)
    if target is None:
        raise TargetNotFoundError(target_id)

    return TargetReturnModel.model_validate(target)


def create_target(data: TargetCreateModel) -> TargetReturnModel:
    conn = get_db()
    repo = TargetRepository(conn)
    try:
        target = repo.create(**data.model_dump(mode="json"))
    except UniqueViolation as err:
        conn.rollback()
        raise DuplicateTargetError(str(data.url)) from err
    conn.commit()
    return TargetReturnModel.model_validate(target)


def update_target(target_id: int, data: TargetUpdateModel) -> TargetReturnModel:
    conn = get_db()
    repo = TargetRepository(conn)
    target = repo.update(target_id, **data.model_dump())
    if target is None:
        raise TargetNotFoundError(target_id)

    conn.commit()
    return TargetReturnModel.model_validate(target)


def delete_target(target_id: int) -> TargetReturnModel:
    conn = get_db()
    repo = TargetRepository(conn)
    target = repo.delete(target_id)
    if target is None:
        raise TargetNotFoundError(target_id)

    conn.commit()
    return TargetReturnModel.model_validate(target)
