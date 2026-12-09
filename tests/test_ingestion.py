from pathlib import Path
from shutil import copy2

from deepwoken.database import Repository, import_wiki
from deepwoken.ingestion import parse_requirement, read_page
from deepwoken.mechanics import Context, meets
from deepwoken.search import dependencies, synergies

from conftest import ROOT, SOURCE


def test_import_real_mirror(imported, repo):
    _, audit = imported
    assert audit["pages_found"] == audit["pages_processed"] > 2000
    assert audit["metadata"]["commit"]
    assert audit["parse_errors"] == []
    assert audit["entities_by_category"]["talent"] > 700
    assert not audit["stale_overrides"]
    assert audit["missing_requirements"] > 0
    assert repo.connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)


def test_metadata_and_aliases(repo):
    source = read_page(SOURCE / "index" / "Oath%3A_Silentheart.md", SOURCE)
    assert source.source.revision == 235128
    assert source.source.url.endswith("Oath%3A_Silentheart")
    assert "CC BY-SA 3.0" in source.source.license
    assert repo.resolve("oath", "Silentheart").source == source.source
    assert repo.resolve("race", "Felinor").bonuses == {"Agility": 3, "Charisma": 2}
    assert repo.search("exoske", "talent", 2)[0].name == "Exoskeleton"
    assert repo.search("vida", None, 2)
    assert repo.resolve("weapon_type", "Daggers").source.title == "Weapons"
    assert repo.resolve("weapon_critical", "Vigil Longsword").source.section == "Critical"


def test_requirements_grammar_and_unknowns(repo):
    card = repo.resolve("talent", "Wyvern's Claw")
    assert meets(card.requirements, Context({"Strength": 15, "Heavy Weapon": 25})) is True
    assert meets(card.requirements, Context({"Strength": 15, "Light Weapon": 24})) is False
    options = parse_requirement("25 Strength, 50 Fortitude OR 25 Agility, 25 Charisma", "Talents")
    assert meets(options, Context({"Strength": 25, "Charisma": 25})) is False
    assert meets(options, Context({"Agility": 25, "Charisma": 25})) is True
    apothecary = repo.resolve("talent", "Apothecary")
    assert meets(apothecary.requirements, Context({"Intelligence": 10})) is None
    assert meets(apothecary.requirements, Context({"Intelligence": 9})) is False
    assert repo.resolve("mantra", "Fire Blade").requirements.state == "verified"
    contradictory = parse_requirement("40 Fortitude, at most 30 Fortitude", "Talents")
    assert contradictory.state == "contradictory"
    assert meets(contradictory, Context({"Fortitude": 40})) is None


def test_transitive_talents_and_documented_conflicts(repo):
    card = repo.resolve("talent", "Stifled Jump")
    graph = dependencies(repo, card)
    assert "talent:suffocating-impact" in graph["nodes"]
    assert not graph["cycles"]
    results = synergies(repo, repo.resolve("talent", "Flashboil"), 15)
    assert any(row["evidence"] == "documented" for row in results)
    flashboil = repo.resolve("talent", "Flashboil")
    assert flashboil.incompatible


def test_base_and_alloyed_requirements(repo):
    base = repo.resolve("weapon", "Vigil Longsword")
    alloyed = repo.resolve("weapon", "Alloyed Vigil Longsword")
    assert meets(base.usage, Context({"Medium Weapon": 40})) is True
    assert meets(alloyed.usage, Context({"Medium Weapon": 40})) is False
    assert meets(alloyed.usage, Context({"Medium Weapon": 75})) is True
    assert base.requirements.raw == "40 MED" and "75 MED" in base.fields["requirements"]


def test_idempotence_and_revision_changes(tmp_path):
    source = tmp_path / "source"
    index = source / "index"
    index.mkdir(parents=True)
    paths = ["Battleaxe.md", "Felinor.md", "Gladiator_Helm.md"]
    for name in paths:
        copy2(SOURCE / "index" / name, index)
    db, data, reports = tmp_path / "out.db", tmp_path / "data", tmp_path / "reports"
    first = import_wiki(source, db, data, reports)
    same = import_wiki(source, db, data, reports)
    assert same["metadata"]["version"] == first["metadata"]["version"]
    assert all(not values for values in same["entity_changes"].values())
    assert all(not values for values in same["page_changes"].values())
    path = index / "Battleaxe.md"
    text = path.read_text(encoding="utf-8")
    rev = read_page(path, source).source.revision
    path.write_text(text.replace(f"revid: {rev}", f"revid: {rev + 1}"), encoding="utf-8")
    (index / "Gladiator_Helm.md").unlink()
    copy2(SOURCE / "index" / "Vigil_Longsword.md", index)
    updated = import_wiki(source, db, data, reports)
    assert updated["page_changes"] == {"added": ["index/Vigil_Longsword.md"],
                                        "modified": ["index/Battleaxe.md"],
                                        "removed": ["index/Gladiator_Helm.md"]}
    with Repository(db) as repo:
        assert repo.get("weapon:battleaxe").source.revision == rev + 1
        assert repo.get("equipment:gladiator-helm") is None
        assert repo.history("weapon:battleaxe")[0]["change"] == "modified"


def test_update_reports_affected_builds_without_rewriting(tmp_path):
    from deepwoken.maintenance import refresh
    from deepwoken.models import Build

    source = tmp_path / "source"
    index = source / "index"
    index.mkdir(parents=True)
    for name in ("Battleaxe.md", "Felinor.md"):
        copy2(SOURCE / "index" / name, index)
    data, db, reports, builds = (tmp_path / name for name in ("data", "db", "reports", "builds"))
    result = import_wiki(source, db, data, reports)
    with Repository(db) as repo:
        ref = repo.resolve("weapon", "Battleaxe").source
    build = Build(name="Felinor com Battleaxe", race="Felinor", weapon="Battleaxe",
                  initial={"Agility": 3, "Charisma": 2}, final={"Agility": 3, "Charisma": 2, "Heavy Weapon": 25},
                  references=[ref], knowledge_version=result["metadata"]["version"])
    builds.mkdir()
    path = builds / "battleaxe.json"
    original = build.model_dump_json().encode()
    path.write_bytes(original)
    (index / "Battleaxe.md").unlink()
    updated = refresh(source, db, data, reports, builds, True)
    assert updated["pages"]["removed"] == ["index/Battleaxe.md"]
    affected = updated["affected_builds"][0]
    assert affected["validation"] == "INVALID"
    assert Path(affected["report"]).is_file()
    assert path.read_bytes() == original
