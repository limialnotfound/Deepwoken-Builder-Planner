from deepwoken.combat import mantra_hit, weapon_hit
from deepwoken.mechanics import Context, budget, documented_subtotals, initial_floor, meets, simulate
from deepwoken.models import Expr, Requirement, Shrine

FELINOR = {"Agility": 3, "Charisma": 2}


def test_points_and_documented_subtotals():
    assert budget(20, []) + sum(initial_floor(FELINOR, []).values()) == 330
    assert budget(20, ["Flamecharm"]) + sum(initial_floor(FELINOR, ["Flamecharm"]).values()) == 330
    subtotal = documented_subtotals({"Fortitude": 60, "Strength": 25}, 20, {"Vitality": 6}, True)
    assert subtotal["hp_base_and_known"] == 397.5
    assert subtotal["general_pen_percentage_points"] == 7.5


def test_shrine_rounding_and_unused_racial_stats():
    shrine = Shrine(pre={"Strength": 65, "Fortitude": 64, "Agility": 3, "Charisma": 2},
                    power=8, knowledge=10)
    sim = simulate(shrine, FELINOR, [])
    assert sim["certainty"] == "documented"
    assert sim["eligible"] == ["Strength", "Fortitude"]
    assert sim["post"]["Strength"] == sim["post"]["Fortitude"] == 64
    assert sim["post"]["Agility"] == 3 and sim["post"]["Charisma"] == 2
    assert sim["refund"] == 1
    assert sim["points"]["pre"]["remaining"] + 1 == sim["points"]["post"]["remaining"]


def test_shrine_documented_25_point_floor_and_element_exception():
    # Attunements cites 65 Agility -> at least 40. The same floor does not apply to Flamecharm.
    pre = {"Strength": 1, "Agility": 65, "Charisma": 2, "Flamecharm": 75}
    sim = simulate(Shrine(pre=pre, power=8, knowledge=10, oath="Oathless"), FELINOR, ["Flamecharm"])
    assert not sim["errors"]
    assert sim["post"]["Agility"] >= 40
    assert pre["Flamecharm"] - sim["post"]["Flamecharm"] > 25
    assert sim["certainty"] == "estimated"


def test_shrine_power_knowledge_oath_no_repeat_and_mode():
    shrine = Shrine(pre={"Strength": 10, **FELINOR}, power=7, knowledge=9, oath="Silentheart",
                    prior_uses=1, mode="Vow of Iron")
    sim = simulate(shrine, FELINOR, [])
    assert sim["certainty"] == "invalid"
    assert len(sim["errors"]) == 5
    assert not sim["post"]


def test_not_max_equality_semantics():
    expr = Expr(op="and", args=[Expr(op="max", key="Agility", value=50),
                              Expr(op="eq", key="Power", value=8),
                              Expr(op="not", args=[Expr(op="fact", key="flag")])])
    req = Requirement(state="verified", expr=expr)
    assert meets(req, Context({"Agility": 50}, 8, facts={"flag": False})) is True
    assert meets(req, Context({"Agility": 51}, 8)) is False
    assert meets(req, Context({}, 8)) is None


def test_documented_damage_examples():
    # Level 5 Strong Left and level 4 Gale Lunge are worked examples in Mantras.
    assert mantra_hit(60, 1.65, 95, 2) == 70.82
    assert mantra_hit(16.25, 2.75, 60) == 18.93
    assert weapon_hit(20, [(100, 7)], proficiency=0) == 30.5
