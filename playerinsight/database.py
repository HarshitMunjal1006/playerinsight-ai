"""SQLite setup. Each later phase adds its own tables to SCHEMA."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY, nickname TEXT NOT NULL, answers TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS insights (
    id INTEGER PRIMARY KEY, player_id INTEGER NOT NULL REFERENCES players(id),
    data TEXT NOT NULL, is_demo INTEGER NOT NULL, model TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS concepts (
    id INTEGER PRIMARY KEY, player_id INTEGER NOT NULL REFERENCES players(id),
    data TEXT NOT NULL, is_demo INTEGER NOT NULL, model TEXT NOT NULL,
    prompt_version TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY, concept_id INTEGER NOT NULL REFERENCES concepts(id),
    tester TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('real', 'practice', 'simulated')),
    creativity INTEGER NOT NULL CHECK (creativity BETWEEN 1 AND 5),
    engagement INTEGER NOT NULL CHECK (engagement BETWEEN 1 AND 5),
    originality INTEGER NOT NULL CHECK (originality BETWEEN 1 AND 5),
    interest INTEGER NOT NULL CHECK (interest BETWEEN 1 AND 5),
    liked TEXT NOT NULL, disliked TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY, base_id INTEGER NOT NULL REFERENCES concepts(id),
    new_id INTEGER NOT NULL REFERENCES concepts(id), guidance TEXT NOT NULL,
    reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
INSERT OR IGNORE INTO app_meta VALUES ('schema_version', '1');
"""


@contextmanager
def connect(path: str):
    """Open a connection, save on success, undo on error, always close."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db(path: str) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)


def add_player(path: str, nickname: str, answers: dict) -> int:
    with connect(path) as db:
        return db.execute(
            "INSERT INTO players (nickname, answers) VALUES (?, ?)",
            (nickname, json.dumps(answers)),
        ).lastrowid


def add_insights(path: str, player_id: int, data: dict, is_demo: bool, model: str) -> None:
    with connect(path) as db:
        db.execute(
            "INSERT INTO insights (player_id, data, is_demo, model) VALUES (?, ?, ?, ?)",
            (player_id, json.dumps(data), int(is_demo), model),
        )


def list_players(path: str) -> list[dict]:
    """Every player with their newest insights (None if there are none yet)."""
    with connect(path) as db:
        rows = db.execute(
            """SELECT p.id, p.nickname, p.answers, i.data, i.is_demo FROM players p
               LEFT JOIN insights i ON i.id =
                 (SELECT MAX(id) FROM insights WHERE player_id = p.id)
               ORDER BY p.id DESC"""
        ).fetchall()
    return [
        {
            "id": r["id"],
            "nickname": r["nickname"],
            "answers": json.loads(r["answers"]),
            "insights": json.loads(r["data"]) if r["data"] else None,
            "is_demo": bool(r["is_demo"]),
        }
        for r in rows
    ]


def add_concept(path, player_id, data, is_demo, model, prompt_version) -> None:
    with connect(path) as db:
        db.execute(
            "INSERT INTO concepts (player_id, data, is_demo, model, prompt_version)"
            " VALUES (?, ?, ?, ?, ?)",
            (player_id, json.dumps(data), int(is_demo), model, prompt_version),
        )


def list_concepts(path: str, player_id: int) -> list[dict]:
    """Oldest first."""
    with connect(path) as db:
        rows = db.execute(
            "SELECT * FROM concepts WHERE player_id = ? ORDER BY id", (player_id,)
        ).fetchall()
    return [{**dict(r), "data": json.loads(r["data"])} for r in rows]


def list_all_concepts(path: str) -> list[dict]:
    """Newest first."""
    with connect(path) as db:
        rows = db.execute("SELECT * FROM concepts ORDER BY id DESC").fetchall()
    return [{**dict(r), "data": json.loads(r["data"])} for r in rows]


def add_experiment(path, base_id, new_id, guidance, reason) -> None:
    with connect(path) as db:
        db.execute("INSERT INTO experiments (base_id, new_id, guidance, reason)"
                   " VALUES (?,?,?,?)", (base_id, new_id, guidance, reason))


def list_experiments(path) -> list[dict]:
    with connect(path) as db:
        return [dict(r) for r in db.execute("SELECT * FROM experiments ORDER BY id")]


def set_status(path, experiment_id, status) -> None:
    with connect(path) as db:
        db.execute("UPDATE experiments SET status = ? WHERE id = ?",
                   (status, experiment_id))


def active_guidance(path) -> str:
    """Guidance from the latest accepted experiment. Rejected ones are never used."""
    accepted = [e for e in list_experiments(path) if e["status"] == "accepted"]
    return accepted[-1]["guidance"] if accepted else ""
