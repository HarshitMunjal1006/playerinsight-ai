from types import SimpleNamespace

from openai import OpenAI
from pydantic import BaseModel

from playerinsight.config import Settings, load_settings
from playerinsight.llm import LLMClient


class Shape(BaseModel):
    title: str


def test_gemini_key_selects_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    settings = load_settings()
    assert settings.provider == "gemini" and not settings.demo_mode
    assert "googleapis" in str(LLMClient(settings)._client.base_url)


def test_gemini_structured_reply():
    message = SimpleNamespace(parsed=Shape(title="Game"))
    reply = SimpleNamespace(choices=[SimpleNamespace(message=message)])
    fake = SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(parse=lambda **_: reply)))
    client = LLMClient(Settings("k", "m", "x.db", "gemini"), fake)
    assert client.extract("i", "p", Shape).title == "Game"


def test_installed_library_supports_parse():
    assert hasattr(OpenAI(api_key="fake").chat.completions, "parse")
