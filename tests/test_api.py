"""Tests for the Hello World API."""

import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.main import create_app, health_check, hello_endpoint


def test_create_app():
    app = create_app()
    assert app["name"] == "hello-world"
    assert app["status"] == "running"


def test_health_check():
    app = create_app()
    result = health_check(app)
    assert result["status"] == "ok"


def test_hello_endpoint():
    app = create_app()
    result = hello_endpoint(app)
    assert result["message"] == "Hello, World!"
    assert result["service"] == "eo-0001-readiness"
