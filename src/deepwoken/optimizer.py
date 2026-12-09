from __future__ import annotations

from dataclasses import dataclass
from time import monotonic

from ortools.sat.python import cp_model as cp

from .database import Repository
from .ingestion import walk
from .mechanics import budget, initial_floor, is_elemental_weapon, simulate, soft_cap
from .models import ATTRIBUTES, CORE, ELEMENT, WEAPON, Build, Entity, Expr, Request, Shrine, Step
from .search import relevance
from .validator import validate

DEFAULT_WEIGHTS = {
    "pvp": {"damage": 4, "hp": 3, "pen": 3, "resistance": 3, "mobility": 2, "efficiency": 1},
    "pve": {"damage": 6, "hp": 2, "pen": 1, "resistance": 2, "mobility": 1, "efficiency": 1},
    "hybrid": {"damage": 4, "hp": 3, "pen": 2, "resistance": 3, "mobility": 2, "efficiency": 1},
}
SINGLE = {"race", "origin", "oath", "weapon", "enchantment", "armor", "resonance", "murmur",
          "fighting_style"}


@dataclass
class Selection:
    fixed: dict[str, list[Entity]]
    mandatory: set[str]
    pre: set[str]
    post: set[str]
    preferred: set[str]
    talents: dict[str, Entity]
    weights: dict[str, int]
    blocked: set[str]
    forbidden: set[str]
    conflicts: list[str]


def allowed(item: Entity, mode: str, forbidden: set[str]) -> bool:
    return item.status == "current" and (not item.modes or mode in item.modes) and not (
        forbidden & {name.casefold() for name in [item.id, item.name, *item.aliases]})


def choose(repo: Repository, req: Request) -> Selection:
    keys = ("race", "origin", "oath", "weapon")
    requested = {kind: [name] if (name := getattr(req, kind)) else [] for kind in keys}
    requested.update(attunement=list(req.attunements), mantra=[*req.mantras, *req.mantra_modifiers],
                     trait=list(req.traits),
                     mantra_modifier=[mod for mods in req.mantra_modifiers.values() for mod in mods])
    for category, names in req.required.items():
        if category != "talent":
            requested.setdefault(category, []).extend(names)
    forbidden = {name.casefold() for name in req.forbidden}
    weights = {**DEFAULT_WEIGHTS[req.kind], **req.weights}
    fixed: dict[str, list[Entity]] = {}
    conflicts = []
    for category, names in requested.items():
        resolved = {}
        for name in names:
            item = repo.resolve(category, name)
            resolved[item.id] = item
            if not allowed(item, req.mode, forbidden):
                conflicts.append(f"Escolha obrigatória indisponível ou proibida: {item.name}")
        fixed[category] = list(resolved.values())
        if category in SINGLE and len(resolved) > 1:
            conflicts.append(f"Apenas uma escolha é possível em {category}: {', '.join(resolved)}")
        if category == "mantra_modifier":
            assigned = {repo.resolve(category, mod).id for mods in req.mantra_modifiers.values() for mod in mods}
            unassigned = [name for name in req.required.get(category, []) if repo.resolve(category, name).id not in assigned]
            if unassigned:
                conflicts.append("Associe os modificadores obrigatórios a um Mantra em mantra_modifiers.")
    if req.mode == "Pathfinder":
        if not fixed["origin"]:
            castaway = repo.resolve("origin", "Castaway")
            if allowed(castaway, req.mode, forbidden):
                fixed["origin"] = [castaway]
        if not fixed["weapon"]:
            for name in ("Battleaxe", "Irontusk", "Stiletto"):
                default = repo.resolve("weapon", name)
                if allowed(default, req.mode, forbidden):
                    fixed["weapon"] = [default]
                    break
        for category, name in (("boon", "Autodidact"),
                               ("flaw", "Squeamish" if req.kind == "pvp" else "Obvious")):
            if not fixed.get(category):
                default = repo.resolve(category, name)
                if allowed(default, req.mode, forbidden):
                    fixed[category] = [default]
    if {item.name for item in fixed["attunement"]} != {repo.resolve("attunement", name).name for name in req.attunements}:
        conflicts.append("Declare os Attunements obrigatórios no campo attunements.")
    if any(item.name not in ELEMENT for item in fixed["attunement"]):
        conflicts.append("Use os elementos jogáveis em attunements e [] para Attunement-less.")
    if not fixed["race"][0].bonuses:
        conflicts.append(f"Bônus raciais indisponíveis: {fixed['race'][0].name}")
    selected_ids = {item.id for items in fixed.values() for item in items}
    if "oath:silentheart" in selected_ids and (fixed["attunement"] or fixed["mantra"]):
        conflicts.append("Silentheart exige Attunement-less e impede o uso de Mantras.")
    for items in fixed.values():
        for item in items:
            if set(item.incompatible) & selected_ids:
                conflicts.append(f"Escolhas fixas entram em conflito: {item.id}")
    all_talents = {item.id: item for item in repo.iter_category("talent")}
    pre = {repo.resolve("talent", name).id for name in req.pre_talents}
    post = {repo.resolve("talent", name).id for name in req.post_talents}
    mandatory = pre | post | {repo.resolve("talent", name).id for name in req.talents + req.required.get("talent", [])}
    preferred = {repo.resolve("talent", name).id for name in req.preferred_talents}
    if pre & post:
        conflicts.append("O mesmo Talento foi exigido antes e depois do Shrine.")
    if (pre or post) and req.shrine == "never":
        conflicts.append("Talentos com fase explícita exigem Shrine of Order.")
    blocked = {id_ for id_, item in all_talents.items() if not allowed(item, req.mode, forbidden)}
    for id_ in sorted(mandatory):
        if id_ not in all_talents or id_ in blocked:
            conflicts.append(f"Talento obrigatório indisponível ou proibido: {id_}")
    show = [item for item in all_talents.values()
            if item.id not in blocked and item.requirements.state == "verified" and item.requirements.expr
            and all(node.op not in {"unknown", "fact"} for node in walk(item.requirements.expr))
            and item.fields.get("rarity") in {"Common Talent", "Rare Talent", "Advanced Talent"}
            and relevance(item, weights, req.kind)]
    ranked = sorted(show, key=lambda item: (-relevance(item, weights, req.kind), item.id))[:16]
    roots = (mandatory | preferred | {item.id for item in ranked}) & all_talents.keys()
    for items in fixed.values():
        roots.update(node.key for item in items for node in walk(item.requirements.expr)
                     if node.op == "entity" and node.key in all_talents)
    talents: dict[str, Entity] = {}
    while roots:
        id_ = min(roots)
        roots.remove(id_)
        item = all_talents[id_]
        talents[id_] = item
        roots.update(node.key for node in walk(item.requirements.expr)
                     if node.op == "entity" and node.key in all_talents and node.key not in talents)
    return Selection(fixed, mandatory, pre, post, preferred, talents, weights, blocked, forbidden, conflicts)


class CandidateModel:
    def __init__(self, repo: Repository, request: Request, choices: Selection, use_shrine: bool):
        self.repo, self.req, self.choices, self.use_shrine = repo, request, choices, use_shrine
        self.model = cp.CpModel()
        self.assumptions: dict[int, str] = {}
        self.fixed = {item.id: item for items in choices.fixed.values() for item in items}
        self.elements = [item.name for item in choices.fixed["attunement"]]
        self.racial = {} if request.multifaceted else choices.fixed["race"][0].bonuses
        self.base = initial_floor(self.racial, self.elements)
        self.active = set(CORE + WEAPON + tuple(self.elements))
        self.final = self.stats("final", after=True)
        self.pre = self.stats("pre", after=False) if use_shrine else self.final
        self.shrine_power = self.model.new_int_var(8, 20, "power_shrine") if use_shrine else 20
        self.post: dict = {}
        self.shrine_changes = []
        self.picks = {id_: self.model.new_bool_var(id_) for id_ in choices.talents}
        self.early = {id_: self.model.new_bool_var(f"early:{id_}") for id_ in choices.talents}
        self.ranks = {id_: self.model.new_int_var(1, len(self.picks) + 1, f"rank:{id_}") for id_ in self.picks}
        self.uncertain_picks = []
        self.known_choices = []
        self.silent = "oath:silentheart" in self.fixed
        self.khan = "race:khan" in self.fixed and self.req.mode == "Pathfinder"
        self.bounds()
        if use_shrine:
            self.shrine()
        self.requirements()
        self.objective()

    def stats(self, prefix: str, *, after: bool) -> dict:
        return {key: self.model.new_int_var(
            1 if after and self.use_shrine and key in self.elements else self.base[key],
            100 if key in self.active else 0, f"{prefix}:{key}") for key in ATTRIBUTES}

    def assume(self, label: str):
        lit = self.model.new_bool_var(label)
        self.model.add_assumption(lit)
        self.assumptions[lit.index] = label
        return lit

    def bounds(self) -> None:
        spent = sum(self.final.values()) - sum(self.base.values())
        self.model.add(spent <= budget(20, self.elements, self.req.multifaceted)).only_enforce_if(self.assume("orçamento de atributos"))
        for field, comparisons in (("mínimo", self.req.minimum), ("máximo", self.req.maximum)):
            for key, number in comparisons.items():
                constraint = self.final[key] >= number if field == "mínimo" else self.final[key] <= number
                self.model.add(constraint).only_enforce_if(self.assume(f"{field} {number} {key}"))

    def shrine(self) -> None:
        model = self.model
        level = model.new_int_var(0, 100, "shrine_level")
        eligible = []
        next_posts = []
        for key in ATTRIBUTES:
            pre = self.pre[key]
            post = self.post[key] = model.new_int_var(0, 100, f"post:{key}")
            if key not in self.active:
                model.add(post == pre)
                next_posts.append(pre)
                continue
            participate = model.new_bool_var(f"eligible:{key}")
            model.add(pre >= self.base[key] + 1).only_enforce_if(participate)
            model.add(pre == self.base[key]).only_enforce_if(~participate)
            eligible.append(participate)
            floor = 0 if key in ELEMENT else pre - 25
            even = model.new_int_var(0, 100, f"even:{key}")
            model.add_max_equality(even, [level, floor])
            model.add(post == even).only_enforce_if(participate)
            model.add(post == pre).only_enforce_if(~participate)
            next_even = model.new_int_var(1, 101, f"next_even:{key}")
            model.add_max_equality(next_even, [level + 1, floor])
            next_post = model.new_int_var(0, 101, f"next_post:{key}")
            model.add(next_post == next_even).only_enforce_if(participate)
            model.add(next_post == pre).only_enforce_if(~participate)
            next_posts.append(next_post)
            model.add(self.final[key] >= post)
            changed = model.new_bool_var(f"redistributed:{key}")
            model.add(post != pre).only_enforce_if(changed)
            model.add(post == pre).only_enforce_if(~changed)
            self.shrine_changes.append(changed)
        pre_total = sum(self.pre.values())
        base = sum(self.base.values()) + budget(0, self.elements, self.req.multifaceted)
        model.add(pre_total <= self.shrine_power * 15 + base)
        model.add(pre_total >= (self.shrine_power - 1) * 15 + base)
        model.add(sum(eligible) >= 2)
        model.add(sum(self.shrine_changes) >= 1)
        model.add(sum(self.post.values()) <= pre_total)
        model.add(sum(next_posts) > pre_total)

    def value(self, key: str, phase: str):
        stats = self.pre if phase == "pre" else self.final
        if key == "Power":
            return self.shrine_power if phase == "pre" else 20
        if key == "Weapon Total":
            return sum(stats[x] for x in WEAPON)
        if key in {"Body", "Mind"}:
            result = self.model.new_int_var(0, 100, f"{phase}:{key}")
            self.model.add_max_equality(result, [stats[x] for x in (CORE[:3] if key == "Body" else CORE[3:])])
            return result
        return stats[key]

    def junction(self, op: str, terms: list):
        lit = self.model.new_bool_var(op)
        if op == "and":
            self.model.add_bool_and(terms).only_enforce_if(lit)
            self.model.add_bool_or([~term for term in terms]).only_enforce_if(~lit)
        else:
            self.model.add_bool_or(terms).only_enforce_if(lit)
            self.model.add_bool_and([~term for term in terms]).only_enforce_if(~lit)
        return lit

    def comparison(self, actual, op: str, threshold: int):
        pairs = {"min": (actual >= threshold, actual < threshold),
                 "max": (actual <= threshold, actual > threshold),
                 "eq": (actual == threshold, actual != threshold)}
        condition, opposite = pairs[op]
        result = self.model.new_bool_var(op)
        self.model.add(condition).only_enforce_if(result)
        self.model.add(opposite).only_enforce_if(~result)
        return result

    def compile(self, expr: Expr, phase: str, subject: str | None = None, *, pessimistic=False,
                discount=False, khan=False, negated=False, maintenance=False):
        op = expr.op
        constant = lambda value: self.model.new_constant(int(bool(value) != negated))
        if op == "not":
            return self.compile(expr.args[0], phase, subject, pessimistic=pessimistic,
                                discount=discount, khan=khan, negated=not negated, maintenance=maintenance)
        if op in {"and", "or"}:
            join = ("or" if op == "and" else "and") if negated else op
            return self.junction(join, [self.compile(child, phase, subject, pessimistic=pessimistic,
                                                     discount=discount, khan=khan, negated=negated, maintenance=maintenance)
                                        for child in expr.args])
        if op == "true":
            return constant(True)
        if op == "unknown" or (op == "fact" and expr.key != "attunementless" and expr.key not in self.req.facts):
            return self.model.new_constant(int(not pessimistic))
        if op == "fact":
            return constant(not self.elements if expr.key == "attunementless" else self.req.facts[expr.key])
        if op == "entity":
            if expr.key in self.fixed:
                item = self.fixed[expr.key]
                return constant(phase != "pre" or item.category in {"race", "attunement", "origin"})
            if expr.key not in self.picks:
                if self.repo.get(expr.key) is None:
                    return self.model.new_constant(int(not pessimistic))
                return constant(False)
            terms = [self.picks[expr.key]]
            if phase == "pre":
                terms.append(self.early[expr.key])
            if subject in self.ranks and not negated and not maintenance:
                before = self.model.new_bool_var("dependency_order")
                self.model.add(self.ranks[expr.key] < self.ranks[subject]).only_enforce_if(before)
                self.model.add(self.ranks[expr.key] >= self.ranks[subject]).only_enforce_if(~before)
                terms.append(before)
            lit = self.junction("and", terms)
            return ~lit if negated else lit
        threshold = expr.value
        if discount and expr.key in WEAPON and op == "min":
            threshold = max(0, threshold - 25)
        if khan and op == "min" and expr.key in (*ATTRIBUTES, "Body", "Mind"):
            threshold = max(0, threshold - 3)
        lit = self.comparison(self.value(expr.key, phase), op, threshold)
        return ~lit if negated else lit

    def guard(self, item: Entity, phase: str, guards: list, *, maintenance=False) -> None:
        req = item.maintenance if maintenance else (item.usage or item.requirements)
        if req.state in {"unknown", "contradictory"} or not req.expr:
            return
        compiled = self.compile(req.expr, phase, item.id, discount=self.silent and item.category == "weapon",
                                khan=self.khan and item.category in {"weapon", "equipment"}, maintenance=maintenance)
        self.model.add_bool_or([compiled]).only_enforce_if(guards)
        if item.id in self.picks and not maintenance:
            sure = self.compile(req.expr, phase, item.id, pessimistic=True)
            score = self.junction("and", [sure, *guards])
            self.known_choices.append(score)

    def requirements(self) -> None:
        model = self.model
        for id_, item in self.choices.talents.items():
            picked, early = self.picks[id_], self.early[id_]
            model.add_implication(early, picked)
            if not self.use_shrine:
                model.add(early == 0)
            if id_ in self.choices.blocked:
                model.add(picked == 0)
            if id_ in self.choices.mandatory:
                force = self.assume(f"talento obrigatório {item.name}")
                model.add(picked == 1).only_enforce_if(force)
                if id_ in self.choices.pre or id_ in self.choices.post:
                    model.add(early == int(id_ in self.choices.pre)).only_enforce_if(force)
            if self.use_shrine:
                self.guard(item, "pre", [picked, early])
            self.guard(item, "final", [picked, ~early])
            if item.maintenance:
                self.guard(item, "final", [picked], maintenance=True)
            if item.requirements.state in {"unknown", "unparsed", "contradictory"}:
                self.uncertain_picks.append(picked)
            for other in item.incompatible:
                if other in self.picks:
                    model.add_bool_or([~picked, ~self.picks[other]])
                if other in self.fixed:
                    model.add(picked == 0)
        for id_, item in self.fixed.items():
            if id_ == "oath:silentheart":
                if any(is_elemental_weapon(weapon.name, weapon.fields.get("scaling", ""))
                       for weapon in self.choices.fixed["weapon"]):
                    model.add(False).only_enforce_if(self.assume("Silentheart não equipa a arma elemental solicitada"))
            if item.category not in {"race", "attunement"}:
                self.guard(item, "final", [self.assume(f"requisitos de {item.name}")])
            for other in item.incompatible:
                if other in self.picks:
                    model.add(self.picks[other] == 0)

    def objective(self) -> None:
        weights = self.choices.weights
        final = self.final
        damage_attributes = set(self.elements)
        for weapon in self.choices.fixed["weapon"]:
            scaling = weapon.fields.get("scaling", "").casefold()
            damage_attributes.update(key for code, key in zip(("lht", "med", "hvy"), WEAPON, strict=True)
                                     if f"{code}:" in scaling)
        score = sum(final[key] * weights["damage"] for key in damage_attributes)
        first_segment = self.model.new_int_var(0, 50, "fortitude_first_50")
        self.model.add_min_equality(first_segment, [final["Fortitude"], 50])
        score += (first_segment + final["Fortitude"]) * weights["hp"]
        score += final["Strength"] * weights["pen"] + final["Agility"] * weights["mobility"]
        score += final["Fortitude"] * weights["resistance"]
        for id_, pick in self.picks.items():
            item = self.choices.talents[id_]
            reward = 4 * relevance(item, weights, self.req.kind)
            if id_ in self.choices.preferred:
                reward += 60
            score += (reward - 14 - weights.get("progression", 0)) * pick
        score += 12 * sum(self.known_choices) - 35 * sum(self.uncertain_picks)
        score -= weights["efficiency"] * sum(final.values())
        if self.use_shrine:
            score -= 10 + self.shrine_power * weights.get("progression", 0)
        self.model.maximize(score)

    def materialize(self, solver: cp.CpSolver, status: str) -> Build:
        values = lambda variables: {k: solver.value(v) for k, v in variables.items()}
        final = values(self.final)
        pre, post = values(self.pre), values(self.post)
        fixed = {kind: [item.name for item in items] for kind, items in self.choices.fixed.items()}
        names = {kind: fixed.get(kind, [None])[0] if fixed.get(kind) else None for kind in SINGLE}
        picked = sorted((id_ for id_, var in self.picks.items() if solver.boolean_value(var)),
                        key=lambda id_: (not solver.boolean_value(self.early[id_]), solver.value(self.ranks[id_]), id_))
        early = [self.choices.talents[id_].name for id_ in picked if solver.boolean_value(self.early[id_])]
        late = [self.choices.talents[id_].name for id_ in picked if not solver.boolean_value(self.early[id_])]
        shrine = None
        progression = [Step(phase="initial", action="Confirmar Aspect e Attunement na criação", attributes=self.base)]
        warnings = []
        traits = {self.repo.resolve("trait", name).name: points for name, points in self.req.traits.items()}
        if self.req.mode == "Pathfinder":
            for name in fixed.get("trait", []):
                if name not in traits:
                    traits[name] = int(sum(traits.values()) < 12)
            if not self.req.traits:
                trait_weights = {"Vitality": self.choices.weights["hp"] + self.choices.weights["resistance"],
                                 "Proficiency": self.choices.weights["damage"] + self.choices.weights["pen"],
                                 "Songchant": self.choices.weights["damage"] if self.elements else 0,
                                 "Erudition": self.choices.weights.get("progression", 0)}
                for name in sorted(trait_weights, key=lambda name: -trait_weights[name]):
                    item = self.repo.resolve("trait", name)
                    if trait_weights[name] > 0 and allowed(item, self.req.mode, self.choices.forbidden):
                        new = min(6 - traits.get(name, 0), 12 - sum(traits.values()))
                        if new > 0:
                            traits[name] = traits.get(name, 0) + new
        if self.use_shrine:
            shrine = Shrine(pre=pre, post=post, power=solver.value(self.shrine_power), knowledge=10, mode=self.req.mode)
            sim = simulate(shrine, self.racial, self.elements, multifaceted=self.req.multifaceted)
            warnings.extend(sim["warnings"])
            progression.append(Step(phase="pre", action="Atingir os requisitos pré-shrine", attributes=pre))
            progression.extend(Step(phase="pre", action="Obter talento antes do Shrine", entity=name) for name in early)
            progression.append(Step(phase="shrine", action=f"Reunir 10 Knowledge, conferir a prévia e usar Shrine of Order em Power {shrine.power}",
                                    attributes=post))
        progression.append(Step(phase="final", action="Investir até os requisitos finais", attributes=final))
        if names["oath"]:
            progression.append(Step(phase="final", action="Cumprir a obtenção de Oath", entity=names["oath"]))
        progression.extend(Step(phase="post" if shrine else "final", action="Obter talento quando disponível",
                                entity=name) for name in late)
        for weapon in fixed.get("weapon", []):
            progression.append(Step(phase="final", action="Equipar a arma quando cumprir seus requisitos", entity=weapon))
        progression.extend(Step(phase="final", action="Obter o Mantra quando disponível", entity=name)
                           for name in fixed.get("mantra", []))
        if picked or fixed.get("mantra"):
            warnings.append("A oferta de cartas e a conclusão de quests dependem da progressão em jogo.")
        caps = {key for stage in (final, pre) for key, value in stage.items() if value > soft_cap(key, self.racial)}
        if caps:
            warnings.append(f"Prever Unbound para {', '.join(sorted(caps))}.")
            progression.insert(1, Step(phase="pre" if shrine else "final",
                                       action=f"Cumprir Unbound antes de superar o soft cap de {', '.join(sorted(caps))}"))
        return Build(multifaceted=self.req.multifaceted, name=self.req.name, kind=self.req.kind, objectives=self.choices.weights, request=self.req,
                     mode=self.req.mode, **names, attunements=self.elements, initial=self.base, final=final, shrine=shrine,
                     talents=late if not shrine else [], pre_talents=early, post_talents=late if shrine else [],
                     mantras=fixed.get("mantra", []), equipment=fixed.get("equipment", []),
                     boons=fixed.get("boon", []), flaws=fixed.get("flaw", []), progression=progression,
                     facts=self.req.facts, traits=traits, mantra_modifiers=self.req.mantra_modifiers,
                     solver=status, score=round(solver.objective_value), warnings=warnings,
                     knowledge_version=self.repo.metadata["version"])


def optimize(repo: Repository, request: Request, seconds: float, limit: int) -> dict:
    choices = choose(repo, request)
    if choices.conflicts:
        return {"state": "INFEASIBLE", "candidates": [], "runs": [], "conflicts": choices.conflicts}
    regimes = []
    if request.shrine != "require" and not (choices.pre or choices.post):
        regimes.append(False)
    if request.shrine != "never" and request.mode == "Pathfinder":
        regimes.append(True)
    if not regimes:
        return {"state": "INFEASIBLE", "candidates": [], "runs": [],
                "conflicts": ["Shrine of Order exige o modo Pathfinder."]}
    runs, accepted, rejected = [], [], []
    deadline = monotonic() + seconds
    for i, use_shrine in enumerate(regimes):
        candidate = CandidateModel(repo, request, choices, use_shrine)
        cutoff = monotonic() + max(0, deadline - monotonic()) / (len(regimes) - i)
        for _ in range(limit):
            remaining = cutoff - monotonic()
            if remaining <= 0:
                runs.append({"shrine": use_shrine, "status": "TIME_LIMIT"})
                break
            solver = cp.CpSolver()
            solver.parameters.max_time_in_seconds = remaining / max(1, limit - _)
            solver.parameters.num_workers = 1
            status_code = solver.solve(candidate.model)
            status = solver.status_name(status_code)
            info = {"shrine": use_shrine, "status": status}
            runs.append(info)
            if status_code == cp.INFEASIBLE:
                info["conflicts"] = [candidate.assumptions.get(index, str(index)) for index in
                                     solver.sufficient_assumptions_for_infeasibility()]
            if status_code not in {cp.OPTIMAL, cp.FEASIBLE}:
                break
            build = candidate.materialize(solver, status)
            report = validate(repo, build)
            build.validation_state = report.state
            build.references = report.sources
            info.update(score=build.score, best_bound=solver.best_objective_bound, validation=report.state)
            pair = {"build": build.model_dump(), "validation": report.model_dump()}
            (rejected if report.state == "INVALID" else accepted).append(pair)
            variables = list(candidate.final.values()) + list(candidate.picks.values())
            if use_shrine:
                variables += list(candidate.pre.values()) + list(candidate.early.values())
            candidate.model.add_forbidden_assignments(variables, [[solver.value(var) for var in variables]])
    conflicts = [c for run in runs for c in run.get("conflicts", [])]
    accepted.sort(key=lambda pair: (pair["validation"]["state"] == "VALID", pair["build"]["score"]), reverse=True)
    if accepted:
        state = "CANDIDATES"
        chosen = accepted[:limit]
        if limit >= 2 and len(regimes) == 2 and len({bool(x["build"]["shrine"]) for x in chosen}) == 1:
            other = next((x for x in accepted if bool(x["build"]["shrine"]) != bool(chosen[0]["build"]["shrine"])), None)
            if other:
                chosen[-1] = other
    else:
        chosen = []
        state = "INFEASIBLE" if runs and all(run["status"] == "INFEASIBLE" for run in runs) else "NO_CANDIDATE"
    return {"state": state, "candidates": chosen, "runs": runs, "rejected": rejected, "conflicts": conflicts,
            "scope": "Ótimo somente no modelo heurístico e no conjunto de talentos avaliados."}
