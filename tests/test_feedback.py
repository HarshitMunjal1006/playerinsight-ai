import pytest

from playerinsight import database, feedback

GOOD = dict.fromkeys(feedback.RATINGS, 4)


@pytest.fixture
def saved_concept(tmp_path):
    path = str(tmp_path / "t.db")
    database.init_db(path)
    pid = database.add_player(path, "Ace", {})
    database.add_concept(path, pid, {"title": "T"}, True, "demo", "v1")
    return path, database.list_concepts(path, pid)[0]["id"]


def test_real_feedback_saved_once(saved_concept):
    path, cid = saved_concept
    feedback.save(path, cid, "Sam", "real", GOOD)
    with pytest.raises(ValueError):
        feedback.save(path, cid, "sam", "real", GOOD)
    assert len(feedback.list_feedback(path, cid)) == 1


def test_simulated_is_labelled(saved_concept):
    path, cid = saved_concept
    feedback.add_simulated(path, cid)
    rows = feedback.list_feedback(path, cid)
    assert len(rows) == 5 and {r["source"] for r in rows} == {"simulated"}


@pytest.mark.parametrize("tester,source,ratings", [
    ("", "real", GOOD), ("Sam", None, GOOD), ("Sam", "real", {**GOOD, "interest": 6}),
    ("Sam", "real", {})])
def test_invalid_feedback(saved_concept, tester, source, ratings):
    path, cid = saved_concept
    with pytest.raises(ValueError):
        feedback.save(path, cid, tester, source, ratings)
