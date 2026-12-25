"""Pytest configuration for SwarmMind tests. The tests need no services and no internet."""

import os
import socket

import pytest

# Set before the backend reads its settings, so a real key in .env is never used
os.environ["LLM_API_KEY"] = "test-key"

_real_getaddrinfo = socket.getaddrinfo


def _local_only(host, *args, **kwargs):
    if host not in (None, "", "localhost", "127.0.0.1", "::1", "test"):
        raise OSError(f"Tests are offline; blocked a connection to {host}")
    return _real_getaddrinfo(host, *args, **kwargs)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", _local_only)
