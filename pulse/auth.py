import hmac

from flask import current_app, jsonify, request

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def require_token_for_writes():
    """Use as a blueprint's before_request: writes need the API token.

    Checking the method, instead of decorating each route, means a new write
    route is protected by default.
    """
    if request.method in SAFE_METHODS:
        return None

    expected = current_app.config.get("API_TOKEN")
    if not expected:
        return jsonify({"error": "API_TOKEN is not configured on the server"}), 503

    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    # compare_digest takes the same time wherever the first difference is, so
    # response times don't help anyone guess the token.
    if scheme.lower() != "bearer" or not hmac.compare_digest(
        token.encode(), expected.encode()
    ):
        response = jsonify({"error": "Missing or invalid API token"})
        response.headers["WWW-Authenticate"] = "Bearer"
        return response, 401
    return None
