from flask import current_app, jsonify, request
from psycopg.errors import UniqueViolation
from pydantic import ValidationError

from . import bp, service
from .models.target_create_model import TargetCreateModel
from .models.target_update_model import TargetUpdateModel

# --- Centralized Error Handlers for This Blueprint ---


@bp.errorhandler(ValidationError)
def handle_validation_error(err: ValidationError):
    return jsonify({"error": "Validation failed", "details": err.errors()}), 422


@bp.errorhandler(UniqueViolation)
def handle_unique_violation(err: UniqueViolation):
    return jsonify({"error": "URL dublication", "details": str(err)}), 409


@bp.errorhandler(LookupError)  # Or a custom NotFoundError raised by your service
def handle_not_found(err: LookupError):
    return jsonify({"error": str(err) or "Target not found"}), 404


@bp.errorhandler(ValueError)  # e.g., duplicate target / business rule violation
def handle_value_error(err: ValueError):
    return jsonify({"error": str(err)}), 400


@bp.errorhandler(Exception)
def handle_unexpected_error(err: Exception):
    current_app.logger.exception("Unhandled error in targets blueprint")
    return jsonify({"error": "Internal server error"}), 500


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
