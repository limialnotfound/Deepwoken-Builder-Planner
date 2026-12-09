from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .ingestion import load_corpus, walk
from .models import Entity, Source

SCHEMA = 1
SYNONYMS = {"hp": "health", "vida": "health", "penetracao": "pen", "penetração": "pen",
            "resistência": "resistance", "dano": "damage", "mobilidade": "mobility"}
DDL = """
CREATE TABLE IF NOT EXISTS pages(path TEXT PRIMARY KEY, revision INTEGER, digest TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY, name TEXT, category TEXT, status TEXT,
                                   signature TEXT, path TEXT REFERENCES pages(path), payload TEXT);
CREATE INDEX IF NOT EXISTS entity_category ON entities(category, status, name);
CREATE TABLE IF NOT EXISTS names(name TEXT, id TEXT REFERENCES entities(id), PRIMARY KEY(name,id));
CREATE INDEX IF NOT EXISTS names_entity ON names(id);
CREATE TABLE IF NOT EXISTS relations(origin TEXT REFERENCES entities(id), target TEXT,
                                      relation TEXT, PRIMARY KEY(origin,target,relation));
CREATE INDEX IF NOT EXISTS reverse_relation ON relations(target,relation);
CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS entity_changes(version TEXT, id TEXT, change TEXT,
                                           PRIMARY KEY(version,id,change));
"""


def json_text(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent,
                                     delete=False) as temp:
        temp.write(value)
    try:
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def write_json(path: Path, obj) -> None:
    write_text(path, json_text(obj))


def make_index(con: sqlite3.Connection) -> bool:
    try:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search_idx USING fts5(id UNINDEXED, name, text)")
        return True
    except sqlite3.OperationalError as exc:
        if "no such module" not in str(exc):
            raise
        return False


def diff(before: dict, after: dict) -> dict[str, list[str]]:
    return {"added": sorted(after.keys() - before.keys()),
            "modified": sorted(key for key in before.keys() & after.keys() if before[key] != after[key]),
            "removed": sorted(before.keys() - after.keys())}


def import_wiki(source: Path, db: Path, data: Path, reports: Path) -> dict:
    pages, entities, audit = load_corpus(source, data / "overrides")
    signatures = {item.id: item.model_dump_json() for item in entities.values()}
    normalized = hashlib.sha256(audit["corpus_sha256"].encode())
    for signature in signatures.values():
        normalized.update(signature.encode() + b"\n")
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as con:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript(DDL)
        fts = make_index(con)
        con.execute("BEGIN IMMEDIATE")
        old_metadata = dict(con.execute("SELECT key, value FROM metadata"))
        old_pages = dict(con.execute("SELECT path, digest FROM pages"))
        old_entities = dict(con.execute("SELECT id, signature FROM entities"))
        new_pages = {page.source.path: page.digest for page in pages}
        page_changes = diff(old_pages, new_pages)
        entity_changes = diff(old_entities, signatures)
        version = f"s{SCHEMA}-{normalized.hexdigest()[:20]}"
        metadata = {"schema": SCHEMA, "version": version, "commit": audit["commit"], "fts5": fts,
                    "entities": len(entities), "pages": len(pages),
                    "imported_at": datetime.now(timezone.utc).isoformat(), "source": str(source.resolve())}
        for key, val in metadata.items():
            con.execute("INSERT OR REPLACE INTO metadata VALUES (?, ?)", (key, json.dumps(val)))
        changed = entity_changes["added"] + entity_changes["modified"]
        replaced = entity_changes["removed"] + entity_changes["modified"]
        for id_ in replaced:
            con.execute("DELETE FROM names WHERE id=?", (id_,))
            con.execute("DELETE FROM relations WHERE origin=?", (id_,))
            if fts:
                con.execute("DELETE FROM search_idx WHERE id=?", (id_,))
            con.execute("DELETE FROM entities WHERE id=?", (id_,))
        for page in pages:
            if page.source.path in old_pages and old_pages[page.source.path] == page.digest:
                continue
            con.execute("""INSERT INTO pages VALUES (?,?,?,?) ON CONFLICT(path) DO UPDATE SET
                           revision=excluded.revision,digest=excluded.digest,source=excluded.source""",
                        (page.source.path, page.source.revision, page.digest, page.source.model_dump_json()))
        for id_ in page_changes["removed"]:
            con.execute("DELETE FROM pages WHERE path=?", (id_,))
        for id_ in changed:
            item = entities[id_]
            con.execute("INSERT INTO entities VALUES (?,?,?,?,?,?,?)",
                        (id_, item.name, item.category, item.status, signatures[id_],
                         item.source.path, signatures[id_]))
            names = {name.casefold().strip() for name in (item.name, *item.aliases)}
            con.executemany("INSERT INTO names VALUES (?,?)", [(name, id_) for name in sorted(names)])
            relations = {(node.key, "requirement") for node in walk(item.requirements.expr) if node.op == "entity"}
            relations.update((other, "incompatible") for other in item.incompatible)
            con.executemany("INSERT INTO relations VALUES (?,?,?)",
                            [(id_, target, relation) for target, relation in sorted(relations)])
        rebuild = fts and old_metadata.get("fts5") != "true"
        if rebuild:
            con.execute("DELETE FROM search_idx")
        if fts:
            for id_ in entities if rebuild else changed:
                item = entities[id_]
                terms = " ".join((*item.aliases, *item.tags, item.description, item.original,
                                  " ".join(item.fields.values())))
                con.execute("INSERT INTO search_idx VALUES(?,?,?)", (id_, item.name, terms))
        con.executemany("INSERT OR IGNORE INTO entity_changes VALUES (?,?,?)",
                        [(version, id_, change) for change, ids in entity_changes.items() for id_ in ids])
        con.commit()
    audit.update(metadata=metadata, page_changes=page_changes, entity_changes=entity_changes)
    write_json(data / "metadata.json", metadata)
    write_json(reports / "import-audit.json", audit)
    write_text(data / "normalized" / "entities.jsonl", "".join(value + "\n" for value in signatures.values()))
    return audit


class Repository:
    def __init__(self, path: Path):
        self.connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        self.metadata = {key: json.loads(value) for key, value in self.connection.execute(
            "SELECT key, value FROM metadata")}
        if self.metadata.get("schema") != SCHEMA:
            self.connection.close()
            raise ValueError("schema SQLite incompatível. Execute import novamente.")

    def __enter__(self) -> Repository:
        return self

    def __exit__(self, *_exc) -> None:
        self.connection.close()

    def get(self, id_: str) -> Entity | None:
        row = self.connection.execute("SELECT payload FROM entities WHERE id=?", (id_,)).fetchone()
        return Entity.model_validate_json(row[0]) if row else None

    def resolve(self, category: str, name: str) -> Entity:
        direct = self.get(name)
        if direct and direct.category == category:
            return direct
        rows = self.connection.execute("""
            SELECT e.payload FROM names n JOIN entities e ON n.id=e.id
            WHERE n.name=? AND e.category=? ORDER BY e.status, e.id
        """, (name.casefold().strip(), category)).fetchall()
        matches = [Entity.model_validate_json(row[0]) for row in rows]
        current = [item for item in matches if item.status == "current"]
        matches = current or matches
        exact = [item for item in matches if item.name.casefold() == name.casefold().strip()]
        matches = exact or matches
        if len(matches) == 1:
            return matches[0]
        if matches:
            raise ValueError(f"nome ambíguo {name!r}: {', '.join(item.id for item in matches)}")
        raise ValueError(f"{category} não encontrado: {name}")

    def iter_category(self, category: str):
        for row in self.connection.execute("SELECT payload FROM entities WHERE category=? AND status='current'",
                                           (category,)):
            yield Entity.model_validate_json(row[0])

    def source(self, path: str) -> Source | None:
        row = self.connection.execute("SELECT source FROM pages WHERE path=?", (path,)).fetchone()
        return Source.model_validate_json(row[0]) if row else None

    def history(self, id_: str | None = None, limit: int = 100) -> list[dict]:
        sql = "SELECT version,id,change FROM entity_changes"
        parameters = []
        if id_:
            sql += " WHERE id=?"
            parameters.append(id_)
        parameters.append(limit)
        return [{"version": version, "id": entity, "change": event} for version, entity, event in
                self.connection.execute(sql + " ORDER BY rowid DESC LIMIT ?", parameters)]

    def search(self, query: str, category: str | None, limit: int, historical: bool = False) -> list[Entity]:
        words = [SYNONYMS.get(word.casefold(), word.casefold()) for word in re.findall(r"\w+", query)]
        if not words:
            raise ValueError("informe um termo de pesquisa")
        where = " WHERE 1=1"
        parameters: list[str | int] = []
        if category:
            where += " AND e.category=?"
            parameters.append(category)
        if not historical:
            where += " AND e.status='current'"
        use_fts = self.metadata["fts5"]
        try:
            self.connection.execute("SELECT 1 FROM search_idx LIMIT 0") if use_fts else None
        except sqlite3.OperationalError:
            use_fts = False
        if use_fts:
            sql = "SELECT e.payload FROM search_idx JOIN entities e ON e.id=search_idx.id" + where
            sql += " AND search_idx MATCH ? ORDER BY bm25(search_idx, 0, 8, 1), e.id LIMIT ?"
            parameters.extend([" ".join(f'"{word}"*' for word in words), limit])
        else:
            sql = "SELECT e.payload FROM entities e" + where
            sql += " AND lower(e.payload) LIKE ?" * len(words)
            sql += " ORDER BY e.name LIMIT ?"
            parameters.extend([*(f"%{word}%" for word in words), limit])
        return [Entity.model_validate_json(row[0]) for row in self.connection.execute(sql, parameters)]
