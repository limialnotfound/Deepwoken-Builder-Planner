from __future__ import annotations

from .database import Repository
from .ingestion import walk
from .models import Entity

TAG_WEIGHTS = {"hp": ("+Health", "+HP", "Temporary Health", "Sustain"),
               "damage": ("Damage Buff", "True Damage", "Weapon Attack", "Mantra"),
               "pen": ("+PEN", "PEN", "Chip Damage"),
               "resistance": ("Damage Resistance", "Posture Resistance"),
               "mobility": ("Mobility", "+Passive Agility", "Speed Boost")}


def relevance(item: Entity, weights: dict[str, int], kind: str) -> int:
    if item.fields.get("effect_status") == "bugged" or (kind == "pvp" and item.fields.get("gameplay") == "pve"):
        return 0
    tags = {tag.casefold() for tag in item.tags}
    return sum(weights.get(goal, 0) for goal, options in TAG_WEIGHTS.items()
               if tags.intersection(option.casefold() for option in options))


def dependencies(repo: Repository, entity: Entity) -> dict:
    nodes: dict[str, dict] = {}
    cycles: list[list[str]] = []
    unresolved: set[str] = set()

    def visit(item: Entity, path: list[str]) -> None:
        if item.id in path:
            cycles.append(path[path.index(item.id):] + [item.id])
            return
        if item.id in nodes:
            return
        nodes[item.id] = {"name": item.name, "requirements": item.requirements.model_dump(),
                          "source": item.source.model_dump(), "incompatible": item.incompatible}
        for node in walk(item.requirements.expr):
            if node.op != "entity":
                continue
            target = repo.get(node.key)
            if target:
                visit(target, path + [item.id])
            else:
                unresolved.add(node.key)

    visit(entity, [])
    return {"root": entity.id, "nodes": nodes, "cycles": cycles, "unresolved": sorted(unresolved)}


def synergies(repo: Repository, entity: Entity, limit: int = 10) -> list[dict]:
    results = []
    for candidate in repo.iter_category("talent"):
        if candidate.id == entity.id:
            continue
        if candidate.id in entity.incompatible or entity.id in candidate.incompatible:
            results.append((100, candidate, "documented", "Incompatibilidade estruturada na base."))
            continue
        refs = {node.key for node in walk(candidate.requirements.expr) if node.op == "entity"}
        if entity.id in refs:
            results.append((90, candidate, "documented", "O requisito estruturado referencia a entidade."))
            continue
        stats = {node.key for node in walk(entity.requirements.expr) if node.op == "min"}
        shared = stats & {node.key for node in walk(candidate.requirements.expr) if node.op == "min"}
        shared_tags = set(entity.tags) & set(candidate.tags) & {tag for tags in TAG_WEIGHTS.values() for tag in tags}
        if shared and shared_tags:
            reason = f"Investimento compartilhado em {', '.join(sorted(shared))} e efeitos em {', '.join(sorted(shared_tags))}."
            results.append((len(shared) + len(shared_tags), candidate, "inferred", reason))
    return [{"id": item.id, "name": item.name, "evidence": evidence, "reason": reason,
             "source": item.source.model_dump()} for _, item, evidence, reason in
            sorted(results, key=lambda row: (-row[0], row[1].id))[:limit]]
