import pytest


@pytest.fixture(autouse=True)
def no_real_keys(monkeypatch):
    """Tests must never use a real key from .env or spend your quota."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
