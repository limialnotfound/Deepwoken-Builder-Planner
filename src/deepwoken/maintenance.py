from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path

from .database import Repository, import_wiki, write_json
from .ingestion import git_revision
from .models import Build
from .validator import validate


def git(root: Path, *args: str) -> str:
    command = ["git", "-C", str(root), *args]
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        raise ValueError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


def update(source: Path, db: Path, data: Path, reports: Path, builds: Path, revalidate: bool) -> dict:
    before = git_revision(source)
    if not before:
        raise ValueError("a atualização precisa do clone Git do espelho")
    if git(source, "status", "--porcelain"):
        raise ValueError("o espelho contém mudanças locais. Preserve-as antes da atualização.")
    git(source, "pull", "--ff-only")
    return refresh(source, db, data, reports, builds, revalidate, before)


def refresh(source: Path, db: Path, data: Path, reports: Path, builds: Path,
            revalidate: bool, before: str | None = None) -> dict:
    audit = import_wiki(source, db, data, reports)
    changed_pages = set(audit["page_changes"]["modified"]) | set(audit["page_changes"]["removed"])
    changed_entities = set(audit["entity_changes"]["modified"]) | set(audit["entity_changes"]["removed"])
    affected = []
    issues = []
    with Repository(db) as repo:
        for path in sorted(builds.rglob("*.json")):
            if path.name.endswith(".validation.json"):
                continue
            try:
                build = Build.model_validate_json(path.read_bytes())
            except (ValueError, OSError) as exc:
                issues.append({"path": str(path), "error": str(exc)})
                continue
            reasons = {ref.path for ref in build.references if ref.path in changed_pages}
            for category, choices in build.selections().items():
                for choice in choices:
                    try:
                        item = repo.resolve(category, choice)
                        if item.id in changed_entities:
                            reasons.add(item.id)
                    except ValueError:
                        reasons.add(f"entidade indisponível: {category}:{choice}")
            if not reasons:
                continue
            record = {"path": str(path), "reasons": sorted(reasons)}
            if revalidate:
                report = validate(repo, build)
                record["validation"] = report.state
                target = reports / "revalidation" / build.kind / f"{path.stem}-{report.knowledge_version}.json"
                write_json(target, report.model_dump())
                record["report"] = str(target)
            affected.append(record)
    result = {"previous_commit": before, "metadata": audit["metadata"], "pages": audit["page_changes"],
              "entities": audit["entity_changes"], "affected_builds": affected, "build_read_errors": issues}
    write_json(reports / "update.json", result)
    return result


def doctor(source: Path, db: Path) -> dict:
    from importlib.util import find_spec

    with sqlite3.connect(":memory:") as con:
        try:
            con.execute("CREATE VIRTUAL TABLE search_test USING fts5(text)")
            fts = True
        except sqlite3.OperationalError:
            fts = False
    metadata = None
    database_error = None
    try:
        with Repository(db) as repo:
            metadata = repo.metadata
    except (ValueError, sqlite3.Error) as exc:
        database_error = str(exc)
    return {"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version, "fts5": fts,
            "pydantic": find_spec("pydantic") is not None, "ortools": find_spec("ortools") is not None,
            "source": str(source), "source_exists": (source / "index").is_dir(),
            "source_commit": git_revision(source), "database": metadata, "database_error": database_error}
