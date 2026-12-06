import pytest


@pytest.fixture(autouse=True)
def _fixed_salt(monkeypatch):
    """Tests never touch ~/.maskpipe."""
    monkeypatch.setenv("MASKPIPE_SALT", "test-salt")