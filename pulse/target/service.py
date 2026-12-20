from pydantic import TypeAdapter

from pulse.db import get_db
from . import repository
from .models.target_create_model import TargetCreateModel
from .models.target_return_model import TargetReturnModel

_targets_adapter = TypeAdapter(list[TargetReturnModel])


def get_targets() -> list[TargetReturnModel]:
    repo = repository.TargetRepository(get_db())
    targets = repo.get_active()
    return _targets_adapter.validate_python(targets)


def get_target(target_id: int) -> TargetReturnModel:
    repo = repository.TargetRepository(get_db())
    target = repo.get_one_active(target_id)
    if target is None:
        raise LookupError(f"Target {target_id} not found")

    return TargetReturnModel.model_validate(target)


def create_target(data: TargetCreateModel) -> TargetReturnModel:
    conn = get_db()
    repo = repository.TargetRepository(conn)
    target = repo.create(**data.model_dump())
    conn.commit()
    return TargetReturnModel.model_validate(target)


def delete_target(target_id: int) -> TargetReturnModel:
    conn = get_db()
    repo = repository.TargetRepository(conn)
    target = repo.delete(target_id)
    if target is None:
        raise LookupError(f"Target {target_id} not found")

    conn.commit()
    return TargetReturnModel.model_validate(target)
