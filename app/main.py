"""EO-0001 Readiness Test — Hello World API"""

import json


def create_app():
    """Create a minimal Flask-style app (no dependencies needed)."""
    return {"name": "hello-world", "status": "running"}


def health_check(app):
    return {"status": "ok"}


def hello_endpoint(app):
    return {"message": "Hello, World!", "service": "eo-0001-readiness"}
