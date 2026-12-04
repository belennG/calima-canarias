import asyncio
import os
import secrets

import pytest
import sentry_sdk
from fastapi import FastAPI
from sentry_sdk.transport import Transport

from calima_api.monitoring import init_sentry

VISITOR_IP = "203.0.113.7"


class InMemoryTransport(Transport):
    """Keeps every event the SDK would send, instead of sending it."""

    def __init__(self, options=None):
        super().__init__(options)
        self.payloads: list[str] = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            self.payloads.append(item.payload.get_bytes().decode())


@pytest.fixture
def sent_events(monkeypatch):
    monkeypatch.setenv("SENTRY_DSN", "https://public@example.invalid/1")
    transport = InMemoryTransport()
    assert init_sentry(transport=transport)
    yield transport.payloads
    sentry_sdk.get_client().close()


def test_init_sentry_does_nothing_without_a_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)

    assert init_sentry() is False
    assert not sentry_sdk.get_client().is_active()


def test_a_reported_error_leaves_out_secrets_held_in_local_variables(monkeypatch, sent_events):
    # Random values, read from the environment like the real credentials: a literal
    # would reach the event anyway, through the source lines Sentry sends around each
    # stack frame, and the test would prove nothing.
    string_password = secrets.token_hex(8)
    dict_password = secrets.token_hex(8)
    monkeypatch.setenv("TEST_CONNECTION_STRING", f"host=db user=calima password={string_password}")
    monkeypatch.setenv("TEST_DICT_PASSWORD", dict_password)

    def connect():
        connection_string = os.environ["TEST_CONNECTION_STRING"]
        parameters = {"user": "calima", "password": os.environ["TEST_DICT_PASSWORD"]}
        raise ConnectionError(f"could not connect as {parameters['user']} ({len(connection_string)})")

    with pytest.raises(ConnectionError):
        try:
            connect()
        except ConnectionError as error:
            sentry_sdk.capture_exception(error)
            raise
    sentry_sdk.flush()

    everything_sent = "\n".join(sent_events)
    assert "could not connect as calima" in everything_sent
    assert string_password not in everything_sent
    assert dict_password not in everything_sent


def test_a_failed_api_request_is_reported_without_the_visitors_ip(sent_events):
    app = FastAPI()

    @app.get("/fails")
    def fails():
        raise ValueError("request failed")

    # Behind Caddy, the visitor's IP arrives as X-Forwarded-For.
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "https",
        "path": "/fails",
        "raw_path": b"/fails",
        "query_string": b"",
        "root_path": "",
        "server": ("api.estudiombg.es", 443),
        "client": (VISITOR_IP, 51000),
        "headers": [(b"host", b"api.estudiombg.es"), (b"x-forwarded-for", VISITOR_IP.encode())],
    }

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        pass

    with pytest.raises(ValueError):
        asyncio.run(app(scope, receive, send))
    sentry_sdk.flush()

    everything_sent = "\n".join(sent_events)
    assert "request failed" in everything_sent
    assert VISITOR_IP not in everything_sent
