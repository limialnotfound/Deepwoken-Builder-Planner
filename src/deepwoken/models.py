from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CORE = ("Strength", "Fortitude", "Agility", "Intelligence", "Willpower", "Charisma")
WEAPON = ("Light Weapon", "Medium Weapon", "Heavy Weapon")
ELEMENT = ("Flamecharm", "Frostdraw", "Thundercall", "Galebreathe", "Shadowcast", "Ironsing", "Bloodrend")
ATTRIBUTES = CORE + WEAPON + ELEMENT
ALIASES = {key.casefold(): key for key in ATTRIBUTES + ("Power", "Body", "Mind", "Weapon Total")}
ALIASES.update(dict(zip(
    ("str", "ftd", "agl", "int", "wil", "wll", "cha", "lht", "med", "hvy", "flm", "fir", "ice",
     "ltn", "wnd", "sdw", "mtl", "bld", "bdy", "mnd"),
    ("Strength", "Fortitude", "Agility", "Intelligence", "Willpower", "Willpower", "Charisma",
     *WEAPON, "Flamecharm", *ELEMENT, "Body", "Mind"), strict=True,
)))
ALIASES.update({f"{key.casefold()}s": key for key in WEAPON})


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Model):
    title: str
    url: str
    path: str
    revision: int
    license: str
    section: str | None = None


class Expr(Model):
    op: Literal["and", "or", "not", "min", "max", "eq", "entity", "fact", "unknown", "true"]
    key: str | None = None
    value: int | None = None
    args: list[Expr] = Field(default_factory=list)

    @model_validator(mode="after")
    def shape(self) -> Expr:
        if self.op in {"and", "or", "not"}:
            if not self.args or (self.op == "not" and len(self.args) != 1):
                raise ValueError("expressão lógica sem operandos válidos")
        elif self.args:
            raise ValueError("operador terminal não aceita operandos")
        if self.op in {"min", "max", "eq"} and (self.key not in ALIASES.values() or self.value is None):
            raise ValueError("comparação sem atributo ou valor")
        if self.op in {"entity", "fact", "unknown"} and not self.key:
            raise ValueError("expressão sem identificador")
        return self


class Requirement(Model):
    state: Literal["none", "verified", "unknown", "unparsed", "contradictory"] = "unknown"
    raw: str | None = None
    expr: Expr | None = None


class Entity(Model):
    id: str
    name: str
    category: str
    subcategory: str | None = None
    aliases: list[str] = Field(default_factory=list)
    description: str
    original: str
    source: Source
    requirements: Requirement = Field(default_factory=Requirement)
    usage: Requirement | None = None
    maintenance: Requirement | None = None
    incompatible: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    fields: dict[str, str] = Field(default_factory=dict)
    bonuses: dict[str, int] | None = None
    status: Literal["current", "historical"] = "current"
    confidence: Literal["parsed", "reviewed", "partial"] = "partial"
    modes: list[str] = Field(default_factory=list)


Kind = Literal["pvp", "pve", "hybrid"]
Stats = dict[str, int]
ACTIVITIES = ("talent", "mantra", "oath", "weapon", "armor", "equipment", "origin", "race",
              "enchantment", "resonance", "murmur", "boon", "flaw", "mantra_modifier",
              "fighting_style", "trait", "attunement")


class Request(Model):
    multifaceted: bool = False
    name: str = Field(min_length=1)
    kind: Kind = "hybrid"
    race: str
    origin: str | None = None
    oath: str | None = None
    weapon: str | None = None
    attunements: list[str] = Field(default_factory=list, max_length=7)
    talents: list[str] = Field(default_factory=list)
    pre_talents: list[str] = Field(default_factory=list)
    post_talents: list[str] = Field(default_factory=list)
    mantras: list[str] = Field(default_factory=list)
    preferred_talents: list[str] = Field(default_factory=list)
    required: dict[str, list[str]] = Field(default_factory=dict)
    forbidden: list[str] = Field(default_factory=list)
    shrine: Literal["never", "allow", "require"] = "allow"
    mode: Literal["Pathfinder", "Vow of Iron"] = "Pathfinder"
    weights: dict[str, int] = Field(default_factory=dict)
    minimum: Stats = Field(default_factory=dict)
    maximum: Stats = Field(default_factory=dict)
    facts: dict[str, bool] = Field(default_factory=dict)
    traits: dict[str, int] = Field(default_factory=dict)
    mantra_modifiers: dict[str, list[str]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def restrictions(self) -> Request:
        goals = {"damage", "hp", "pen", "resistance", "mobility", "progression", "efficiency"}
        if set(self.weights) - goals or any(n < 0 or n > 100 for n in self.weights.values()):
            raise ValueError("pesos devem usar objetivos conhecidos e variar de 0 a 100")
        if set(self.required) - set(ACTIVITIES):
            raise ValueError("categoria obrigatória desconhecida")
        if any(not 0 <= points <= 6 for points in self.traits.values()) or sum(self.traits.values()) > 12:
            raise ValueError("Traits exigem até 6 pontos por categoria e 12 no total")
        for stats in (self.minimum, self.maximum):
            if set(stats) - set(ATTRIBUTES) or any(not 0 <= n <= 100 for n in stats.values()):
                raise ValueError("limites de atributos inválidos")
        return self


class Shrine(Model):
    pre: Stats
    post: Stats | None = None
    power: int = Field(ge=1, le=20)
    knowledge: int = Field(ge=0)
    oath: str | None = None
    prior_uses: int = Field(default=0, ge=0)
    mode: Literal["Pathfinder", "Vow of Iron"] = "Pathfinder"


class Step(Model):
    phase: Literal["initial", "pre", "shrine", "post", "final"]
    action: str
    attributes: Stats | None = None
    entity: str | None = None


class Build(Model):
    multifaceted: bool = False
    name: str = Field(min_length=1)
    kind: Kind = "hybrid"
    description: str = ""
    playstyle: str = ""
    advantages: list[str] = Field(default_factory=list)
    disadvantages: list[str] = Field(default_factory=list)
    objectives: dict[str, int] = Field(default_factory=dict)
    request: Request | None = None
    mode: Literal["Pathfinder", "Vow of Iron"] = "Pathfinder"
    power: int = Field(default=20, ge=1, le=20)
    race: str | None = None
    origin: str | None = None
    oath: str | None = None
    attunements: list[str] = Field(default_factory=list)
    weapon: str | None = None
    enchantment: str | None = None
    resonance: str | None = None
    murmur: str | None = None
    initial: Stats | None = None
    final: Stats
    shrine: Shrine | None = None
    talents: list[str] = Field(default_factory=list)
    pre_talents: list[str] = Field(default_factory=list)
    post_talents: list[str] = Field(default_factory=list)
    recommended: list[str] = Field(default_factory=list)
    optional: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)
    mantras: list[str] = Field(default_factory=list)
    mantra_modifiers: dict[str, list[str]] = Field(default_factory=dict)
    equipment: list[str] = Field(default_factory=list)
    armor: str | None = None
    traits: dict[str, int] = Field(default_factory=dict)
    boons: list[str] = Field(default_factory=list)
    flaws: list[str] = Field(default_factory=list)
    fighting_style: str | None = None
    facts: dict[str, bool] = Field(default_factory=dict)
    unbound: list[str] = Field(default_factory=list)
    progression: list[Step] = Field(default_factory=list)
    score: int | None = None
    solver: str | None = None
    warnings: list[str] = Field(default_factory=list)
    references: list[Source] = Field(default_factory=list)
    knowledge_version: str | None = None
    validation_state: str | None = None

    def selections(self) -> dict[str, list[str]]:
        single = ("race", "origin", "oath", "weapon", "enchantment", "resonance", "murmur", "armor",
                  "fighting_style")
        return {**{key: [getattr(self, key)] if getattr(self, key) else [] for key in single},
                "attunement": self.attunements, "talent": self.pre_talents + self.talents + self.post_talents,
                "mantra": self.mantras, "mantra_modifier": [item for group in self.mantra_modifiers.values()
                                                         for item in group],
                "equipment": self.equipment, "trait": list(self.traits), "boon": self.boons, "flaw": self.flaws}
