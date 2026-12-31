import pytest
from streamlit.testing.v1 import AppTest

from playerinsight import database, evaluation, feedback, improvement


def rate(path, concept_id, score, source="real"):
    for number in range(3):
        feedback.save(path, concept_id, f"T{number}", source,
                      dict.fromkeys(feedback.RATINGS, score), "fun", "slow")


def setup(tmp_path, demo=False):
    path = str(tmp_path / "t.db")
    database.init_db(path)
    pid = database.add_player(path, "Ace", {})
    for title in ("Old", "New"):
        database.add_concept(path, pid, {"title": title}, demo, "m", "v1")
    database.add_experiment(path, 1, 2, "be faster", "slow")
    return path


@pytest.mark.parametrize("old,new,expected", [
    (3, 4, "accepted"), (4, 3, "rejected"), (4, 4, "rejected")])
def test_decision(tmp_path, old, new, expected):
    path = setup(tmp_path)
    rate(path, 1, old)
    rate(path, 2, new)
    assert improvement.decide(path, database.list_experiments(path)[0]) == expected
    assert database.active_guidance(path) == ("be faster" if expected == "accepted" else "")


@pytest.mark.parametrize("demo,source", [(False, "simulated"), (True, "real")])
def test_weak_evidence_stays_pending(tmp_path, demo, source):
    path = setup(tmp_path, demo)
    rate(path, 1, 1, source)
    rate(path, 2, 5, source)
    assert improvement.decide(path, database.list_experiments(path)[0]) == "pending"


def test_metrics():
    row = dict.fromkeys(feedback.RATINGS, 4)
    assert evaluation.metrics([row])["acceptance"] == 1
    assert evaluation.metrics([]) is None


def test_whole_app_with_data(tmp_path, monkeypatch):
    path = setup(tmp_path, demo=True)
    database.add_concept(path, 1, {"title": "X"}, True, "demo", "v1")
    feedback.add_simulated(path, 3)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("DATABASE_PATH", path)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Summarise feedback").click().run()
    assert not app.exception
