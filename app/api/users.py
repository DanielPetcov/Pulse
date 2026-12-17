from . import bp
from flask import jsonify, request
from pydantic import ValidationError

from app.services import user_service
from app.models.users_models import UserCreate


@bp.get('/users')
def get_users():
    users = user_service.get_users()

    return jsonify(users), 200

@bp.post("/users")
def create_user():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON"}), 400

    try:
        user_data = UserCreate(**payload)
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 422

    user_id = user_service.create_user(user_data)
    return jsonify({"id": user_id}), 201