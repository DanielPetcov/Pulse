from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException


def register_error_handlers(app: Flask) -> None:
    # Flask logs unhandled exceptions and wraps them in InternalServerError,
    # which is an HTTPException too, so this one handler covers 404, 405 and 500.
    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.name}), err.code
