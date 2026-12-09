from deepwoken.models import Build, Request
from deepwoken.validator import validate
from deepwoken.optimizer import optimize


def test_multifaceted_budget_and_initial_floor(repo):
    b = Build(name="Multifaceted", race="Khan", multifaceted=True,
              initial={}, final={"Strength": 100, "Fortitude": 100,
                                "Agility": 100, "Charisma": 30})
    result = validate(repo, b)
    assert result.points["final"]["invested"] == 330
    assert result.points["final"]["remaining"] == 0
    b.final["Charisma"] = 31
    assert any(c.id == "attribute.budget" and c.status == "FAIL" for c in validate(repo, b).checks)


def test_multifaceted_optimizer_preserves_khan_innate(repo):
    req = Request(name="Khan MF", race="Khan", multifaceted=True,
                  weapon="Shattered Katana", shrine="never",
                  maximum={"Medium Weapon": 87})
    result = optimize(repo, req, seconds=3, limit=1)
    b = Build.model_validate(result["candidates"][0]["build"])
    assert b.multifaceted
    assert all(value == 0 for value in b.initial.values())
    assert b.final["Medium Weapon"] == 87
