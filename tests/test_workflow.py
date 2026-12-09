from pathlib import Path

import pytest

from deepwoken.cli import main
from deepwoken.models import Build, Request, Shrine
from deepwoken.optimizer import optimize
from deepwoken.reporting import compare, save_build
from deepwoken.validator import validate

from conftest import ROOT

EXAMPLES = ROOT / "examples"


def request(name: str) -> Request:
    return Request.model_validate_json((EXAMPLES / name).read_bytes())


def real_build(**changes) -> Build:
    return Build.model_validate({"name": "Battleaxe de Felinor", "race": "Felinor", "origin": "Castaway",
                                 "weapon": "Battleaxe", "initial": {"Agility": 3, "Charisma": 2},
                                 "final": {"Heavy Weapon": 40, "Agility": 3, "Charisma": 2},
                                 "boons": ["Autodidact"], "flaws": ["Obvious"], **changes})


def test_validator_three_outcomes(repo):
    assert validate(repo, real_build()).state == "VALID"
    bad = real_build(weapon="Shattered Katana")
    failure = validate(repo, bad)
    assert failure.state == "INVALID"
    assert any(item.entity == "weapon:shattered-katana" and item.status == "FAIL" for item in failure.checks)
    incomplete = real_build(oath="Oathless")
    assert validate(repo, incomplete).state == "UNVERIFIED"


def test_silentheart_alternatives_whole_weapon_budget_and_discount(repo):
    data = {"Medium Weapon": 65, "Heavy Weapon": 10, "Strength": 25, "Agility": 3, "Charisma": 25}
    build = real_build(oath="Silentheart", weapon="Shattered Katana", final=data,
                       facts={"dreadstar_encounter": True})
    assert validate(repo, build).state == "VALID"
    agi = build.model_copy(update={"final": {**data, "Agility": 25, "Charisma": 2}})
    assert validate(repo, agi).state == "VALID"
    bad = build.model_copy(update={"final": {**data, "Medium Weapon": 64, "Heavy Weapon": 11}})
    assert validate(repo, bad).state == "INVALID"


def test_khan_applies_to_equipment_stats_but_not_power(repo):
    initial = {"Strength": 3, "Agility": 2}
    stats = {**initial, "Strength": 7, "Heavy Weapon": 72}
    build = real_build(race="Khan", weapon="Petra's Anchor", initial=initial, final=stats)
    report = validate(repo, build)
    assert report.state == "VALID"
    early = validate(repo, build.model_copy(update={"power": 9}))
    assert any(item.entity == "weapon:petra-s-anchor" and item.status == "FAIL" for item in early.checks)


def test_progression_missing_dependency_shrine_and_caps(repo):
    bad = real_build(talents=["Stifled Jump"], final={"Strength": 20, "Fortitude": 40, "Charisma": 2,
                                                      "Agility": 3, "Galebreathe": 40}, attunements=["Galebreathe"],
                     initial={"Galebreathe": 10, "Agility": 3, "Charisma": 2})
    report = validate(repo, bad)
    assert any(item.id == "talent.obtain" and item.status == "FAIL" for item in report.checks)
    capped = validate(repo, real_build(final={"Agility": 101, "Charisma": 2}))
    assert capped.state == "INVALID"
    overspent = validate(repo, real_build(final={"Agility": 80, "Charisma": 80, "Strength": 80,
                                                 "Fortitude": 80, "Intelligence": 80}))
    assert any(item.id == "attribute.budget" and item.status == "FAIL" for item in overspent.checks)
    bad_shrine = real_build(shrine=Shrine(pre={"Strength": 65, "Fortitude": 64, "Agility": 3, "Charisma": 2},
                                        post={"Strength": 65, "Fortitude": 65, "Agility": 3, "Charisma": 2},
                                        power=8, knowledge=10))
    assert any(item.id == "shrine.post" and item.status == "FAIL" for item in validate(repo, bad_shrine).checks)


@pytest.mark.parametrize("filename", ["silentheart.json", "flamecharm.json", "required-shrine.json"])
def test_optimizer_against_real_entities(repo, filename):
    req = request(filename)
    result = optimize(repo, req, seconds=10, limit=1)
    assert result["candidates"], result["runs"]
    build = Build.model_validate(result["candidates"][0]["build"])
    assert validate(repo, build).state in {"VALID", "UNVERIFIED"}
    assert set(req.talents) <= set(build.pre_talents + build.talents + build.post_talents)
    assert all(build.final[name] > 0 for name in req.attunements)
    if req.shrine == "require":
        assert build.shrine and build.shrine.post
        assert set(req.pre_talents) <= set(build.pre_talents)
        assert set(req.post_talents) <= set(build.post_talents)
    if req.shrine == "never":
        assert not build.shrine


def test_infeasible_and_forbidden(repo):
    res = optimize(repo, request("impossible.json"), 1, 1)
    assert res["state"] == "INFEASIBLE" and "Silentheart" in res["conflicts"][0]
    req = request("flamecharm.json").model_copy(update={"forbidden": ["Chain of Perfection"]})
    res = optimize(repo, req, 1, 1)
    assert res["state"] == "INFEASIBLE" and res["conflicts"]
    req = request("silentheart.json").model_copy(update={"shrine": "never", "maximum": {"Medium Weapon": 64}})
    res = optimize(repo, req, 5, 1)
    assert res["state"] == "INFEASIBLE" and res["conflicts"]


def test_save_revise_compare_with_cli(repo, imported, tmp_path, capsys):
    original = real_build()
    first = save_build(repo, tmp_path / "builds", original, validate(repo, original))
    improved = original.model_copy(deep=True)
    improved.final["Heavy Weapon"] += 5
    second = save_build(repo, tmp_path / "builds", improved, validate(repo, improved))
    assert first["json"] != second["json"]
    assert Path(first["validation"]).is_file() and "## Progressão" in Path(first["markdown"]).read_text(encoding="utf-8")
    assert compare(original, improved)["attributes"]["Heavy Weapon"]["delta"] == 5
    assert main(["--db", str(imported[0]), "validate", second["json"], "--json"]) == 0
    assert '"state": "VALID"' in capsys.readouterr().out
    assert Build.model_validate_json(Path(first["json"]).read_bytes()).final["Heavy Weapon"] == 40
