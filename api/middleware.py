"""API Middleware for Request ID propagation, structured access logging, and standard envelopes."""

import time
import uuid
import logging
from flask import Flask, request, g, jsonify

logger = logging.getLogger("api_access")


def init_middleware(app: Flask) -> None:
    """Attaches request ID correlation and response headers to Flask app."""

    @app.before_request
    def before_request_func():
        # Correlation ID from client or generate new UUID
        request_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4()}"
        g.request_id = request_id
        g.start_time = time.time()

    @app.after_request
    def after_request_func(response):
        request_id = getattr(g, "request_id", None)
        if request_id:
            response.headers["X-Request-ID"] = request_id

        # Access logging
        duration_ms = round((time.time() - getattr(g, "start_time", time.time())) * 1000, 2)
        logger.info(
            "[%s] %s %s %s %sms",
            request_id,
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response

    @app.errorhandler(404)
    def not_found_handler(error):
        request_id = getattr(g, "request_id", f"req_{uuid.uuid4()}")
        return (
            jsonify(
                {
                    "success": False,
                    "data": None,
                    "error": {"code": "NOT_FOUND", "message": "The requested resource was not found."},
                    "request_id": request_id,
                }
            ),
            404,
        )

    @app.errorhandler(500)
    def internal_error_handler(error):
        request_id = getattr(g, "request_id", f"req_{uuid.uuid4()}")
        return (
            jsonify(
                {
                    "success": False,
                    "data": None,
                    "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected server error occurred."},
                    "request_id": request_id,
                }
            ),
            500,
        )
