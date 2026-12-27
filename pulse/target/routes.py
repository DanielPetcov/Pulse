from flask import jsonify, request
from pydantic import ValidationError

from . import bp, service
from .errors import DuplicateTargetError, TargetNotFoundError
from .models.target_create_model import TargetCreateModel
from .models.target_update_model import TargetUpdateModel

# --- Error handlers for this blueprint (404/405/500 are in pulse/errors.py) ---


@bp.errorhandler(ValidationError)
def handle_validation_error(err: ValidationError):
    # The context can hold exception objects, which are not JSON serializable.
    details = err.errors(include_url=False, include_context=False)
    return jsonify({"error": "Validation failed", "details": details}), 422


@bp.errorhandler(DuplicateTargetError)
def handle_duplicate_target(err: DuplicateTargetError):
    return jsonify({"error": str(err)}), 409


@bp.errorhandler(TargetNotFoundError)
def handle_target_not_found(err: TargetNotFoundError):
    return jsonify({"error": str(err)}), 404


# --- Routes ---


@bp.get("/targets")
def get_targets():
    targets = service.get_targets()
    return jsonify([t.model_dump() for t in targets]), 200


@bp.get("/targets/<int:target_id>")
def get_target(target_id: int):
    target = service.get_target(target_id)
    return jsonify(target.model_dump()), 200


@bp.post("/targets")
def create_target():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    data = TargetCreateModel.model_validate(payload)
    new_target = service.create_target(data)
    return jsonify(new_target.model_dump()), 201


@bp.patch("/targets/<int:target_id>")
def update_target(target_id: int):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    data = TargetUpdateModel.model_validate(payload)
    updated_target = service.update_target(target_id, data)
    return jsonify(updated_target.model_dump()), 200


@bp.delete("/targets/<int:target_id>")
def delete_target(target_id: int):
    deleted_target = service.delete_target(target_id)
    return jsonify(deleted_target.model_dump()), 200
