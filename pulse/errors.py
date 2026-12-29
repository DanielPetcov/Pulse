from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from pulse.target.errors import TargetNotFoundError


def register_error_handlers(app: Flask) -> None:
    # Flask logs unhandled exceptions and wraps them in InternalServerError,
    # which is an HTTPException too, so this one handler covers 404, 405 and 500.
    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.name}), err.code

    @app.errorhandler(TargetNotFoundError)
    def handle_target_not_found(err: TargetNotFoundError):
        return jsonify({"error": str(err)}), 404

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        # The context can hold exception objects, which are not JSON serializable.
        details = err.errors(include_url=False, include_context=False)
        return jsonify({"error": "Validation failed", "details": details}), 422
