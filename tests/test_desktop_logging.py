"""Every line in the desktop app's backend.log should have a date."""

import logging

import pytest
import uvicorn

from app import desktop


@pytest.fixture
def uvicorn_loggers():
    """Uvicorn changes its loggers when it starts, so put them back after the test."""
    loggers = [logging.getLogger(name) for name in ("uvicorn", "uvicorn.error", "uvicorn.access")]
    saved = [(log, log.handlers[:], log.propagate, log.level) for log in loggers]
    yield loggers
    for log, handlers, propagate, level in saved:
        log.handlers[:], log.propagate = handlers, propagate
        log.setLevel(level)


def test_uvicorn_uses_our_log_format(monkeypatch, uvicorn_loggers):
    # Config() sets up logging the same way as uvicorn.run(), but starts no server.
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: uvicorn.Config(app, **options))

    desktop.main()

    for log in uvicorn_loggers:
        assert log.handlers == []
        assert log.propagate
