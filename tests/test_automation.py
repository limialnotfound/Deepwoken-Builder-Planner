import json
import subprocess
from pathlib import Path

import pytest

from deepwoken.automation import prepare, runtime, site_stats
from deepwoken.models import Build, Shrine
from deepwoken.validator import validate


def example(**changes):
    return Build(name="Automation test", race="Felinor", multifaceted=True,
                 final={"Heavy Weapon": 40}, weapon="Battleaxe", **changes)


def test_serialization_attributes():
    stats = site_stats({"Medium Weapon": 87, "Shadowcast": 80})
    assert stats["weapon"]["Medium Wep."] == 87
    assert stats["base"]["Strength"] == 0
    assert sum(map(len, stats.values())) == 16
    with pytest.raises(ValueError):
        site_stats({"Medium Weapon": True})


def test_prepare_reuses_validator_and_preserves_requirements(repo):
    plan = prepare(repo, example())
    assert plan["payload"]["multifaceted"] is True
    assert plan["payload"]["weapons"] == "Battleaxe"
    assert plan["validation"]["state"] == validate(repo, example()).state
    assert plan["visibility"] == "private"
    assert len(plan["fingerprint"]) == 64
    assert plan == prepare(repo, example())
    with pytest.raises(ValueError, match="INVALID"):
        prepare(repo, example().model_copy(update={"weapon": "Shattered Katana"}))
    with pytest.raises(ValueError, match="Multifaceted"):
        prepare(repo, example().model_copy(update={"multifaceted": False}))
    assert prepare(repo, example().model_copy(update={"multifaceted": False,
                   "final": {"Heavy Weapon": 40, "Agility": 3, "Charisma": 2}}),
                   multifaceted_exception="Pedido explícito do usuário")["multifaceted_exception"]


def test_site_details_cannot_override_validated_stats(repo):
    with pytest.raises(ValueError, match="não permitidos"):
        prepare(repo, example(), site={"attributes": {}})
    with pytest.raises(ValueError, match="difere"):
        prepare(repo, example(), site={"equipment": {"Head": {"name": "Unrequested item"}}})
    with pytest.raises(ValueError, match="não selecionados"):
        prepare(repo, example(), site={"content": {"mantraModifications": {"Reinforce": {}}}})


def test_node_contract():
    script = Path(__file__).with_name("site_contract.cjs")
    result = subprocess.run([runtime(), "--test", str(script)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
