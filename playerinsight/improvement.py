"""Try a guideline, measure it, and keep it only if real testers score it higher."""
from . import database, evaluation
from .ideas import generate


def propose(client, path: str, player: dict, base: dict, change: str, reason: str) -> None:
    if not change.strip():
        raise ValueError("Write the change you want to try.")
    guidance = f"{database.active_guidance(path)}\n{change.strip()}".strip()
    generate(client, path, player, guidance)
    new = database.list_concepts(path, player["id"])[-1]
    database.add_experiment(path, base["id"], new["id"], guidance, reason)


def decide(path: str, experiment: dict) -> str:
    """Accept or reject once both versions have enough evidence. Final either way."""
    if experiment["status"] != "pending":
        return experiment["status"]
    concepts = {c["id"]: c for c in database.list_all_concepts(path)}
    base, new = (
        evaluation.metrics(evaluation.evidence(path, concepts[experiment[key]]))
        for key in ("base_id", "new_id")
    )
    status = evaluation.compare(base, new)
    if status != "pending":
        database.set_status(path, experiment["id"], status)
    return status
