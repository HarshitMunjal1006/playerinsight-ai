from types import SimpleNamespace

import pytest
from openai import OpenAIError
from streamlit.testing.v1 import AppTest

from playerinsight.config import Settings
from playerinsight.database import connect, init_db
from playerinsight.llm import LLMClient, LLMError

DEMO = Settings("", "m", "unused.db")
LIVE = Settings("fake-key", "m", "unused.db")


def fake_client(create):
    return SimpleNamespace(responses=SimpleNamespace(create=create))


def test_demo_reply_is_labelled():
    reply = LLMClient(DEMO).generate("x", "hello")
    assert reply.is_demo and "[DEMO]" in reply.text


def test_empty_prompt_rejected():
    with pytest.raises(ValueError):
        LLMClient(DEMO).generate("x", "  ")


def test_live_reply():
    client = fake_client(lambda **_: SimpleNamespace(output_text="ready"))
    assert LLMClient(LIVE, client).generate("x", "hi").text == "ready"


def test_api_failure_is_reported():
    def fail(**_):
        raise OpenAIError("boom")

    with pytest.raises(LLMError):
        LLMClient(LIVE, fake_client(fail)).generate("x", "hi")


def test_key_hidden_from_repr():
    assert "fake-key" not in repr(LIVE)


def test_database_init_is_repeatable(tmp_path):
    path = str(tmp_path / "t.db")
    init_db(path)
    init_db(path)
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM app_meta").fetchone()[0] == 1


def test_app_runs_in_demo_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "a.db"))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    assert "Demo mode" in app.warning[0].value
