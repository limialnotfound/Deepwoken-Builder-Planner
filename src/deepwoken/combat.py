from __future__ import annotations

import re

from .mechanics import Context, value_of
from .models import ALIASES, Build, Entity

NUMBER = r"\d+(?:\.\d+)?"
PAIR = re.compile(rf"([A-Za-z ]+):\s*({NUMBER})")
MANTRA = re.compile(rf"\bbase damage of ((?:{NUMBER}/){{4}}{NUMBER}) at each level"
                    rf"(?:, per hit \(\d+\))? with ({NUMBER}) ([A-Za-z ]+) scaling", re.I)


def weapon_hit(base_damage: float, terms: list[tuple[int, float]], proficiency: int = 0,
               damage_stars: int = 0) -> float:
    investment = sum(level * scaling for level, scaling in terms)
    base = base_damage * (1 + .02 * damage_stars)
    return round(base * (1 + .75 * investment / 1000 * (1 + proficiency * .065)), 2)


def mantra_hit(base_damage: float, scaling: float, investment: int, songchant: int = 0,
               oath: bool = False) -> float:
    scaled = base_damage * (1 + scaling / 1000 * investment * (1 + songchant * .075))
    return round(scaled * (1 + .02 * songchant if oath else 1), 2)


def weapon_profile(item: Entity, build: Build) -> dict:
    base = item.fields.get("damage", "")
    text = item.fields.get("scaling", "")
    if "alloyed name" in item.fields and "variant of" not in item.fields:
        base = base.split(" / ", 1)[0]
        text = text.split(" / ", 1)[0]
    parts = re.split(r"\s*[,;+&]\s*", text)
    scalings: list[tuple[int, float]] = []
    ctx = Context(build.final, build.power)
    for part in parts:
        match = PAIR.fullmatch(part.strip())
        if not match or (key := ALIASES.get(match[1].strip().casefold())) is None:
            return {}
        scalings.append((value_of(key, ctx), float(match[2])))
    if not re.fullmatch(NUMBER, base):
        return {}
    profile = {"weapon_hit_zero_stars": weapon_hit(float(base), scalings, build.traits.get("Proficiency", 0)),
               "weapon_damage_scope": "Golpe escalado sem anéis, modificadores, resistência do alvo ou penalidades."}
    raw_pen = item.fields.get("penetration", "").split(" / ", 1)[0]
    if re.fullmatch(rf"{NUMBER}%", raw_pen):
        profile["weapon_innate_pen_percentage_points"] = float(raw_pen[:-1])
    return profile


def selected_damage(build: Build, selected: dict[str, dict[str, Entity]]) -> dict:
    out = {}
    weapon = next(iter(selected.get("weapon", {}).values()), None)
    if weapon is not None:
        out.update(weapon_profile(weapon, build))
        if out:
            out["weapon_damage_sources"] = [weapon.source.url, "https://deepwoken.fandom.com/wiki/Weapons#scaled_damage"]
    mantras = []
    for item in selected.get("mantra", {}).values():
        match = MANTRA.search(item.original)
        if not match:
            continue
        key = ALIASES.get(match[3].casefold())
        if key is None:
            continue
        stat = build.final.get(key, 0)
        damage_levels = [mantra_hit(float(damage), float(match[2]), stat, build.traits.get("Songchant", 0))
                         for damage in match[1].split("/")]
        mantras.append({"name": item.name, "base_variant_hit_by_level": damage_levels,
                        "source": item.source.url, "formula": "https://deepwoken.fandom.com/wiki/Mantras#mantra_damage_calculation"})
    if mantras:
        out["mantra_hit_reference"] = mantras
    return out
