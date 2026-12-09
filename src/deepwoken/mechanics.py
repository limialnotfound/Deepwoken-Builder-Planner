from __future__ import annotations

from dataclasses import dataclass, field

from .models import ATTRIBUTES, CORE, ELEMENT, WEAPON, Expr, Requirement, Shrine, Stats

ATTR_SOURCE = "index/Attributes.md"
POWER_SOURCE = "index/Power.md"
SHRINE_SOURCE = "index/Deep_Shrines/Shrine_of_Order.md"
SILENT_SOURCE = "index/Oath%3A_Silentheart.md"
TRAIT_SOURCE = "index/Traits.md"

Truth = bool | None


def is_elemental_weapon(name: str, scaling: str) -> bool:
    return name == "Fondant Splitter" or any(token in scaling.casefold() for token in
        (*[element.casefold() for element in ELEMENT], "flm:", "fir:", "ice:", "ltn:", "wnd:", "sdw:", "mtl:", "bld:"))


@dataclass
class Context:
    stats: Stats
    power: int = 20
    owned: set[str] = field(default_factory=set)
    facts: dict[str, bool] = field(default_factory=dict)
    weapon_discount: bool = False
    khan_discount: bool = False


def value_of(key: str, ctx: Context) -> int:
    if key == "Power":
        return ctx.power
    if key == "Body":
        return max(ctx.stats.get(key, 0) for key in CORE[:3])
    if key == "Mind":
        return max(ctx.stats.get(key, 0) for key in CORE[3:])
    if key == "Weapon Total":
        return sum(ctx.stats.get(key, 0) for key in WEAPON)
    return ctx.stats.get(key, 0)


def evaluate(expr: Expr, ctx: Context) -> Truth:
    op = expr.op
    if op == "unknown":
        return None
    if op == "true":
        return True
    if op == "entity":
        return expr.key in ctx.owned
    if op == "fact":
        return ctx.facts.get(expr.key)
    if op in {"and", "or", "not"}:
        children = [evaluate(child, ctx) for child in expr.args]
        if op == "and":
            return False if False in children else (None if None in children else True)
        if op == "or":
            return True if True in children else (None if None in children else False)
        return None if children[0] is None else not children[0]
    actual = value_of(expr.key, ctx)
    target = expr.value
    if op == "min":
        target = max(0, target - (25 if ctx.weapon_discount and expr.key in WEAPON else 0)
                     - (3 if ctx.khan_discount and expr.key in (*ATTRIBUTES, "Body", "Mind") else 0))
    return {"min": actual >= target, "max": actual <= target, "eq": actual == target}[op]


def meets(req: Requirement, ctx: Context) -> Truth:
    if req.state == "none":
        return True
    if req.expr is None or req.state in {"unknown", "contradictory"}:
        return None
    return evaluate(req.expr, ctx)


def full_stats(raw: Stats) -> Stats:
    return {key: raw.get(key, 0) for key in ATTRIBUTES}


def invested(stats: Stats, base: Stats) -> int:
    return sum(stats.get(key, 0) - base.get(key, 0) for key in ATTRIBUTES)


def initial_floor(bonuses: Stats, attunements: list[str]) -> Stats:
    base = full_stats(bonuses)
    if attunements:
        base[attunements[0]] = 10
    return base


def budget(power: int, attunements: list[str], multifaceted: bool = False) -> int:
    """Manual points, excluding racial and primary attunement grants."""
    return 15 * power + 15 + (0 if attunements else 10) + (5 if multifaceted else 0)


def soft_cap(key: str, racial: Stats) -> int:
    return 75 + racial.get(key, 0)


def point_summary(stats: Stats, base: Stats, power: int, attunements: list[str], multifaceted: bool = False) -> dict[str, int]:
    spent = invested(stats, base)
    available = budget(power, attunements, multifaceted)
    return {"available": available, "invested": spent, "remaining": available - spent,
            "racial_and_primary_grants": sum(base.values())}


def shrine_constraints(shrine: Shrine) -> list[str]:
    errors = []
    if shrine.mode != "Pathfinder":
        errors.append("Shrine of Order é exclusivo de Pathfinder")
    if shrine.power < 8:
        errors.append("Shrine of Order exige Power 8 ou maior")
    if shrine.knowledge < 10:
        errors.append("Shrine of Order exige 10 Knowledge")
    if shrine.oath and shrine.oath.casefold().removeprefix("oath: ").removeprefix("oath:") != "oathless":
        errors.append("Shrine of Order exige ausência de Oath ou Oathless")
    if shrine.prior_uses:
        errors.append("Shrine of Order já utilizado")
    return errors


def leveling(stats: Stats, eligible: list[str], base: Stats) -> tuple[Stats, int, bool]:
    values = {key: stats[key] - base.get(key, 0) for key in eligible}
    floors = {key: max(0, values[key] - 25) if key not in ELEMENT else 0 for key in eligible}
    total = sum(values.values())
    level = max(n for n in range(101) if sum(max(floors[key], n) for key in eligible) <= total)
    result = {key: max(floors[key], level) + base.get(key, 0) for key in eligible}
    capped = any(floors[key] > level for key in eligible)
    return {**stats, **result}, total - sum(max(floors[key], level) for key in eligible), capped


def simulate(shrine: Shrine, racial: Stats, attunements: list[str], final: Stats | None = None, multifaceted: bool = False) -> dict:
    if multifaceted:
        racial = {}
    pre = full_stats(shrine.pre)
    base = initial_floor(racial, attunements)
    errors = shrine_constraints(shrine)
    warnings = []
    unknown = set(shrine.pre) - set(ATTRIBUTES)
    if unknown:
        errors.append(f"atributos desconhecidos: {', '.join(sorted(unknown))}")
    if any(not base[key] <= pre[key] <= 100 for key in ATTRIBUTES):
        errors.append("atributo pré-shrine fora dos limites iniciais ou absolutos")
    if any(pre[key] for key in ELEMENT if key not in attunements):
        errors.append("pontos em Attunement não selecionado")
    if invested(pre, base) > budget(shrine.power, attunements, multifaceted):
        errors.append("o investimento pré-shrine excede os pontos disponíveis nesse Power")
    eligible = [key for key in ATTRIBUTES if pre[key] > base[key]]
    if not eligible:
        errors.append("nenhum atributo com ponto manual investido")
    if errors:
        return {"pre": pre, "post": None, "final": final, "eligible": eligible, "errors": errors,
                "warnings": warnings, "source": SHRINE_SOURCE, "certainty": "invalid"}
    post, refund, capped = leveling(pre, eligible, {})
    alternate, _, _ = leveling(pre, eligible, racial)
    if alternate != post:
        warnings.append("a wiki não especifica a base da média para bônus raciais participantes")
    if capped:
        warnings.append("a redistribuição excedente quando o piso de perda é atingido é inferida")
    candidates = [post] if alternate == post else [post, alternate]
    if attunements and pre[attunements[0]] == base[attunements[0]]:
        alt, _, _ = leveling(pre, eligible + [attunements[0]], {})
        if alt not in candidates:
            candidates.append(alt)
            warnings.append("a wiki não esclarece se o investimento inicial automático participa")
    if any(post[key] == 0 for key in attunements):
        warnings.append("a manutenção do Attunement ao cair a zero requer confirmação")
    final_stats = full_stats(final) if final is not None else None
    if final_stats is not None:
        if any(not 0 <= final_stats[key] <= 100 for key in ATTRIBUTES):
            errors.append("atributo final fora do teto")
        if any(final_stats[key] < post[key] for key in ATTRIBUTES):
            errors.append("a distribuição final reduz um atributo após o Shrine")
        if invested(final_stats, base) > budget(20, attunements, multifaceted):
            errors.append("o investimento final excede o limite de Power 20")
    return {"pre": pre, "post": post, "final": final_stats, "eligible": eligible, "refund": refund,
            "alternatives": candidates[1:], "errors": errors, "warnings": warnings,
            "certainty": "invalid" if errors else ("estimated" if warnings else "documented"),
            "points": {"pre": point_summary(pre, base, shrine.power, attunements, multifaceted),
                       "post": point_summary(post, base, shrine.power, attunements, multifaceted),
                       "final": point_summary(final_stats, base, 20, attunements, multifaceted) if final_stats else None},
            "source": SHRINE_SOURCE}


def documented_subtotals(stats: Stats, power: int, traits: dict[str, int], silentheart: bool) -> dict:
    fortitude = stats.get("Fortitude", 0)
    vitality = traits.get("Vitality", 0)
    proficiency = traits.get("Proficiency", 0)
    return {"hp_base_and_known": 220 + 4 * power + min(fortitude, 50) * .5
            + max(0, fortitude - 50) * .25 + vitality * 10 + (10 if silentheart else 0),
            "general_pen_percentage_points": round(stats.get("Strength", 0) * .1 + (5 if silentheart else 0), 2),
            "weapon_pen_from_trait_percentage_points": proficiency * 2.5,
            "posture_base_and_silentheart": 20 + (2 if silentheart else 0),
            "sources": ["index/Character_Stats.md", ATTR_SOURCE, TRAIT_SOURCE] + ([SILENT_SOURCE] if silentheart else [])}
