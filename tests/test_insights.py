from types import SimpleNamespace

import pytest
from openai import OpenAIError
from streamlit.testing.v1 import AppTest

from playerinsight import database
from playerinsight.config import Settings
from playerinsight.insights import Insights, analyse, validate
from playerinsight.llm import LLMClient, LLMError

ANSWERS = {"favourite_games": "Minecraft", "reasons": ["Creativity"]}


def setup(tmp_path, key="", parse=None):
    path = str(tmp_path / "t.db")
    database.init_db(path)
    fake = SimpleNamespace(responses=SimpleNamespace(parse=parse))
    client = LLMClient(Settings(key, "m", path), fake if key else None)
    return client, path, database.add_player(path, "Ace", ANSWERS)


def test_demo_insights_saved_and_labelled(tmp_path):
    client, path, pid = setup(tmp_path)
    analyse(client, path, pid, ANSWERS)
    player = database.list_players(path)[0]
    assert player["is_demo"] and "DEMO" in player["insights"]["summary"]


def test_live_insights_saved_without_nickname(tmp_path):
    seen = {}
    expected = Insights(summary="builder", motivations=["create"], interests=[],
                        frustrations=[], desired_experiences=[])

    def parse(**kwargs):
        seen.update(kwargs)
        return SimpleNamespace(output_parsed=expected)

    client, path, pid = setup(tmp_path, "k", parse)
    analyse(client, path, pid, ANSWERS)
    assert "Ace" not in seen["input"]
    assert database.list_players(path)[0]["insights"]["summary"] == "builder"


def test_failure_keeps_profile_without_insights(tmp_path):
    def parse(**_):
        raise OpenAIError("down")

    client, path, pid = setup(tmp_path, "k", parse)
    with pytest.raises(LLMError):
        analyse(client, path, pid, ANSWERS)
    assert database.list_players(path)[0]["insights"] is None


@pytest.mark.parametrize("name,answers", [
    ("", ANSWERS), ("Ace", {}), ("Ace", {"favourite_games": "x" * 1001})])
def test_invalid_input(name, answers):
    with pytest.raises(ValueError):
        validate(name, answers)


def test_onboarding_form(tmp_path, monkeypatch):
    path = str(tmp_path / "a.db")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("DATABASE_PATH", path)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.text_input[0].set_value("Ace")
    app.text_input[1].set_value("Minecraft")
    app.checkbox[0].check()
    app.button[0].click().run()
    assert not app.exception and len(database.list_players(path)) == 1
