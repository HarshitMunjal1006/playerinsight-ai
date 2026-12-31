"""Saves tester ratings and always records where they came from."""
import random

from .database import connect

RATINGS = ("creativity", "engagement", "originality", "interest")
SOURCES = ("real", "practice", "simulated")


def save(path, concept_id, tester, source, ratings, liked="", disliked="") -> None:
    tester = tester.strip()
    if not tester:
        raise ValueError("Enter a tester nickname.")
    if source not in SOURCES:
        raise ValueError("Say who is filling this in.")
    if any(ratings.get(name) not in (1, 2, 3, 4, 5) for name in RATINGS):
        raise ValueError("Give all four ratings, from 1 to 5.")
    if len(liked) > 1000 or len(disliked) > 1000:
        raise ValueError("Keep each comment under 1000 characters.")
    with connect(path) as db:
        if source == "real" and db.execute(
            "SELECT 1 FROM feedback WHERE concept_id = ? AND source = 'real'"
            " AND lower(tester) = lower(?)", (concept_id, tester),
        ).fetchone():
            raise ValueError("This tester has already rated this concept.")
        db.execute(
            "INSERT INTO feedback (concept_id, tester, source, creativity, engagement,"
            " originality, interest, liked, disliked) VALUES (?,?,?,?,?,?,?,?,?)",
            (concept_id, tester, source, *(ratings[n] for n in RATINGS),
             liked.strip(), disliked.strip()),
        )


def add_simulated(path, concept_id, count=5) -> None:
    """Random numbers for developing the app. They say nothing about the concept."""
    for number in range(1, count + 1):
        save(path, concept_id, f"SIM-{number}", "simulated",
             {name: random.randint(1, 5) for name in RATINGS},
             "[SIMULATED] sample praise", "[SIMULATED] sample complaint")


def list_feedback(path, concept_id) -> list[dict]:
    with connect(path) as db:
        rows = db.execute(
            "SELECT * FROM feedback WHERE concept_id = ? ORDER BY id", (concept_id,))
        return [dict(row) for row in rows]
