from types import SimpleNamespace

import pytest

from playerinsight import database
from playerinsight.config import Settings
from playerinsight.ideas import demo_concept, generate
from playerinsight.llm import LLMClient, LLMError

INSIGHTS = {"interests": ["Puzzle"], "motivations": ["Story"]}


def setup(tmp_path, key="", reply=None, demo_insights=False):
    path = str(tmp_path / "t.db")
    database.init_db(path)
    pid = database.add_player(path, "Ace", {})
    fake = SimpleNamespace(responses=SimpleNamespace(
        parse=lambda **_: SimpleNamespace(output_parsed=reply)))
    client = LLMClient(Settings(key, "m", path), fake if key else None)
    player = {"id": pid, "insights": INSIGHTS, "answers": {}, "is_demo": demo_insights}
    return client, path, player


def test_demo_idea_saved_and_labelled(tmp_path):
    client, path, player = setup(tmp_path)
    generate(client, path, player)
    saved = database.list_concepts(path, player["id"])[0]
    assert saved["is_demo"] and saved["data"]["title"].startswith("DEMO")


def test_repeat_idea_is_rejected(tmp_path):
    client, path, player = setup(tmp_path, "k", demo_concept(INSIGHTS, 1))
    generate(client, path, player)
    with pytest.raises(LLMError):
        generate(client, path, player)
    assert len(database.list_concepts(path, player["id"])) == 1


def test_live_mode_refuses_demo_insights(tmp_path):
    client, path, player = setup(tmp_path, "k", demo_insights=True)
    with pytest.raises(ValueError):
        generate(client, path, player)


def test_missing_insights(tmp_path):
    client, path, player = setup(tmp_path)
    with pytest.raises(ValueError):
        generate(client, path, {**player, "insights": None})


def test_prompt_lists_other_players_current_ideas(tmp_path):
    client, path, player = setup(tmp_path, "k", demo_concept(INSIGHTS, 1))
    other = database.add_player(path, "Bo", {})
    for title, version in (("OldOne", "v1"), ("NewOne", "v2")):
        data = {**demo_concept(INSIGHTS, 2).model_dump(), "title": title}
        database.add_concept(path, other, data, False, "m", version)
    seen = {}

    def parse(**kwargs):
        seen.update(kwargs)
        return SimpleNamespace(output_parsed=demo_concept(INSIGHTS, 1))

    client._client.responses.parse = parse
    generate(client, path, player)
    assert "NewOne" in seen["input"] and "OldOne" not in seen["input"]
