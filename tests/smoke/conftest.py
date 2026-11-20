"""Smoke fixtures: a client for the running compose stack."""

from __future__ import annotations

import os
import time

import httpx
import pytest


@pytest.fixture(scope="session")
def api() -> httpx.Client:
    """Return a client for the api, waiting up to 60 s for the stack to come up."""
    url = os.environ.get("ORION_API_URL", "http://localhost:8000")
    client = httpx.Client(base_url=url, timeout=10)
    deadline = time.monotonic() + 60
    while True:
        try:
            client.get("/transcripts")
            return client
        except httpx.TransportError:
            if time.monotonic() > deadline:
                raise
            time.sleep(1)
