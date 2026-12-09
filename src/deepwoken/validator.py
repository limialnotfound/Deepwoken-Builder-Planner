from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace
from typing import Literal

from pydantic import Field

from .database import Repository
from .ingestion import walk
from .mechanics import (
    ATTR_SOURCE, POWER_SOURCE, SHRINE_SOURCE, SILENT_SOURCE, TRAIT_SOURCE, Context,
    budget, documented_subtotals, full_stats, initial_floor, invested, is_elemental_weapon, meets, point_summary,
    simulate, soft_cap,
)
from .models import ATTRIBUTES, ELEMENT, Build, Entity, Model, Source, Stats
from .combat import selected_damage

Status = Literal["PASS", "FAIL", "WARNING", "UNKNOWN", "NOT_APPLICABLE"]


class Check(Model):
    id: str
    status: Status
    description: str
    entity: str | None = None
    expected: object = None
    actual: object = None
    source: Source | None = None
    suggestion: str | None = None


class Validation(Model):
    state: Literal["VALID", "INVALID", "UNVERIFIED"]
    knowledge_version: str
    checks: list[Check]
    sources: list[Source]
    points: dict = Field(default_factory=dict)
    shrine: dict | None = None
    subtotals: dict = Field(default_factory=dict)


def outcome(value: bool | None) -> Status:
    return "PASS" if value is True else "FAIL" if value is False else "UNKNOWN"


def requirement_result(repo: Repository, item: Entity, ctx: Context, field: str = "requirements") -> bool | None:
    req = getattr(item, field)
    if req is None:
        return None
    unresolved = {node.key for node in walk(req.expr)
                  if node.op == "entity" and node.key not in ctx.owned and not repo.get(node.key)}
    if unresolved:
        def replace(node):
            if node.op == "entity" and node.key in unresolved:
                return node.model_copy(update={"op": "unknown"})
            return node.model_copy(update={"args": [replace(child) for child in node.args]})
        req = req.model_copy(update={"expr": replace(req.expr)})
    return meets(req, ctx)


@dataclass
class Selection:
    by_category: dict[str, dict[str, Entity]]
    by_id: dict[str, Entity]


class Validator:
    def __init__(self, repo: Repository, build: Build):
        self.repo = repo
        self.build = build
        self.checks: list[Check] = []
        self.selection = Selection({}, {})
        self.facts = {**build.facts, "attunementless": not build.attunements}
        self.shrine_result: dict | None = None
        self.points = {}
        self.silentheart = False

    def check(self, id_: str, status: Status, description: str, *, source: Source | str | None = None,
              entity: str | None = None, expected=None, actual=None, suggestion: str | None = None) -> None:
        if isinstance(source, str):
            source = self.repo.source(source)
        self.checks.append(Check(id=id_, status=status, description=description, entity=entity,
                                 source=source, expected=expected, actual=actual, suggestion=suggestion))

    def resolve(self) -> None:
        for category, names in self.build.selections().items():
            selected = {}
            self.selection.by_category[category] = selected
            for name in names:
                try:
                    item = self.repo.resolve(category, name)
                except ValueError as exc:
                    self.check("entity.exists", "FAIL", str(exc), entity=name, expected=category,
                               actual=name, suggestion="Use search ou show para obter a entidade correta.")
                    continue
                selected[name] = item
                self.selection.by_id[item.id] = item
                available = item.status == "current" and (not item.modes or self.build.mode in item.modes)
                self.check("entity.availability", outcome(available), "Disponibilidade na revisão e no modo",
                           entity=item.id, source=item.source, expected=self.build.mode,
                           actual=item.modes or item.status, suggestion="Escolha uma entidade do modo da build.")
                source = self.repo.source(item.source.path)
                self.check("source.exists", outcome(bool(source and source.revision == item.source.revision)),
                           "Referência da entidade", entity=item.id, source=item.source,
                           expected=item.source.revision, actual=source.revision if source else None,
                           suggestion="Reconstrua a base a partir do espelho.")
        for ref in self.build.references:
            source = self.repo.source(ref.path)
            state = "PASS" if source and source.revision == ref.revision else "WARNING"
            self.check("source.saved", state, "Revisão da referência da build", source=ref,
                       expected=ref.revision, actual=source.revision if source else None)
        self.silentheart = "oath:silentheart" in self.selection.by_id
        for item in self.selection.by_id.values():
            conflicts = set(item.incompatible) & self.selection.by_id.keys()
            if conflicts:
                self.check("entity.incompatible", "FAIL", "Entidades incompatíveis", entity=item.id,
                           source=item.source, expected="nenhum conflito", actual=sorted(conflicts),
                           suggestion="Substitua uma das entidades conflitantes.")
        self.dependency_cycles()

    def dependency_cycles(self) -> None:
        def necessary(expr) -> set[str]:
            if expr is None:
                return set()
            if expr.op == "entity":
                return {expr.key}
            if expr.op == "and":
                return set().union(*(necessary(child) for child in expr.args))
            if expr.op == "or":
                return set.intersection(*(necessary(child) for child in expr.args))
            return set()

        finished: set[str] = set()
        def visit(item: Entity, path: tuple[str, ...]) -> None:
            if item.id in finished:
                return
            if item.id in path:
                cycle = (*path[path.index(item.id):], item.id)
                self.check("dependency.cycle", "FAIL", "Ciclo obrigatório de aquisição",
                           source=item.source, entity=item.id, expected="ordem acíclica", actual=cycle,
                           suggestion="Revise as escolhas e compare as dependências com a fonte.")
                return
            for child in sorted(necessary(item.requirements.expr)):
                if child in self.selection.by_id:
                    visit(self.selection.by_id[child], (*path, item.id))
            finished.add(item.id)

        for item in self.selection.by_id.values():
            visit(item, ())

    def attributes(self, racial: Stats | None, elements: list[str]) -> None:
        build = self.build
        final = full_stats(build.final)
        if racial is None:
            self.check("attribute.race", "UNKNOWN", "Bônus raciais indisponíveis", entity=build.race,
                       source=ATTR_SOURCE, suggestion="Selecione um Aspect com bônus documentados.")
        base = initial_floor(racial or {}, elements)
        stages = {"final": build.final}
        if build.initial is not None:
            stages["initial"] = build.initial
        if build.shrine:
            stages["pre"] = build.shrine.pre
            if build.shrine.post is not None:
                stages["post"] = build.shrine.post
        if not elements and build.attunements:
            self.check("attribute.attunement", "UNKNOWN", "Attunement inicial indisponível", source=ATTR_SOURCE)
        if len(elements) > 1:
            self.check("attribute.multi_attunement", "UNKNOWN", "Origem dos pontos de Attunements adicionais",
                       source="index/Attunements.md", suggestion="Registre a origem e o momento dos pontos adicionais.")
        for stage, stats in stages.items():
            invalid = {key: value for key, value in stats.items() if key not in ATTRIBUTES or not 0 <= value <= 100}
            self.check(f"attribute.{stage}.bounds", outcome(not invalid), "Atributos entre 0 e 100",
                       source=ATTR_SOURCE, expected="atributos conhecidos e inteiros entre 0 e 100",
                       actual=invalid, suggestion="Corrija os atributos fora dos limites.")
            unselected = {key: stats[key] for key in ELEMENT if key not in elements and stats.get(key, 0)}
            self.check(f"attribute.{stage}.elements", outcome(not unselected), "Pontos em Attunements selecionados",
                       source=ATTR_SOURCE, expected=elements, actual=unselected,
                       suggestion="Remova o investimento ou inclua o Attunement.")
            if stage != "post":
                minimum = {key: value for key, value in base.items()
                           if stats.get(key, 0) < value and (not build.shrine or stage != "final" or key not in ELEMENT)}
                self.check(f"attribute.{stage}.minimum", outcome(not minimum), "Piso de pontos concedidos",
                           source=ATTR_SOURCE, expected=minimum, actual=stats, suggestion="Inclua os pontos concedidos.")
            caps = {key: number for key, number in stats.items() if key in ATTRIBUTES
                    and number > soft_cap(key, racial or {}) and key not in build.unbound}
            if caps:
                self.check(f"attribute.{stage}.unbound", "UNKNOWN", "Unbound necessário acima do soft cap",
                           source="index/Attributes_Unbound.md", expected=sorted(caps), actual=build.unbound,
                           suggestion="Documente o Unbound dos atributos indicados.")
        if build.initial is not None:
            start = full_stats(build.initial)
            invested_at_creation = invested(start, base)
            self.check("attribute.initial.pool", outcome(invested_at_creation <= budget(0, elements, build.multifaceted)),
                       "Pontos livres da criação", source=ATTR_SOURCE, expected=budget(0, elements, build.multifaceted),
                       actual=invested_at_creation, suggestion="Transfira o excesso para a progressão por Power.")
            next_stage = full_stats(build.shrine.pre) if build.shrine else final
            decreases = [key for key in ATTRIBUTES if start[key] > next_stage[key]]
            self.check("progression.invest", outcome(not decreases), "Investimento crescente desde a criação",
                       source=ATTR_SOURCE, expected="nenhuma redução", actual=decreases,
                       suggestion="Revise os pontos iniciais ou a próxima etapa.")
            self.points["initial"] = point_summary(start, base, 0, elements, build.multifaceted)
        else:
            self.check("attribute.initial", "UNKNOWN", "Distribuição inicial ausente", source=ATTR_SOURCE)
        self.points["final"] = point_summary(final, base, build.power, elements, build.multifaceted)
        spent = self.points["final"]["invested"]
        limit = self.points["final"]["available"]
        budget_ok = spent <= limit if len(elements) <= 1 else (False if spent > limit + len(elements) - 1 else None)
        self.check("attribute.budget", outcome(budget_ok), "Orçamento final de pontos manuais",
                   source=POWER_SOURCE, actual=spent, expected=limit,
                   suggestion="Reduza o investimento ou revise Power e pontos iniciais.")
        if build.mode != "Pathfinder":
            self.check("rules.mode", "UNKNOWN", "Progressão de Vow of Iron requer regras adicionais",
                       source="index/Vow_of_Iron.md")
        if build.shrine:
            self.validate_shrine(racial, elements)
        else:
            self.check("shrine", "NOT_APPLICABLE", "Build sem Shrine of Order", source=SHRINE_SOURCE)
            if build.pre_talents or build.post_talents:
                self.check("talent.phase", "FAIL", "Fases de Shrine em build sem Shrine of Order", source=SHRINE_SOURCE,
                           expected="talentos sem fase Shrine", actual=build.pre_talents + build.post_talents,
                           suggestion="Reclassifique os talentos ou inclua Shrine of Order.")

    def validate_shrine(self, racial: Stats | None, elements: list[str]) -> None:
        build = self.build
        shrine = build.shrine
        sim = simulate(shrine, racial or {}, elements, multifaceted=self.build.multifaceted)
        self.shrine_result = sim
        if shrine.mode != build.mode or shrine.power > build.power:
            sim["errors"].append("modo ou Power do Shrine incompatível com o final da build")
        for problem in sim["errors"]:
            self.check("shrine.rule", "FAIL", problem, source=SHRINE_SOURCE, expected="condições do Shrine satisfeitas",
                       actual=shrine.model_dump(), suggestion="Ajuste a etapa e os atributos pré-shrine.")
        if not sim["post"]:
            return
        self.points.update({k: v for k, v in sim["points"].items() if k != "final"})
        choices = [sim["post"], *sim["alternatives"]]
        if shrine.post is None:
            self.check("shrine.post", "UNKNOWN", "Distribuição pós-shrine ausente", source=SHRINE_SOURCE)
        else:
            actual = full_stats(shrine.post)
            self.points["post"] = point_summary(actual, initial_floor(racial or {}, elements),
                                                shrine.power, elements, self.build.multifaceted)
            reliable = sim["certainty"] == "documented" and racial is not None
            status = outcome(actual == sim["post"]) if reliable else "UNKNOWN"
            if sum(actual.values()) > sum(sim["pre"].values()) or any(
                sim["pre"][key] - actual[key] > 25 for key in ATTRIBUTES if key not in ELEMENT
            ):
                status = "FAIL"
            may_change = set(sim["eligible"])
            if elements:
                may_change.add(elements[0])
            if any(actual[key] != sim["pre"][key] for key in ATTRIBUTES if key not in may_change):
                status = "FAIL"
            self.check("shrine.post", status, "Distribuição imediatamente após Shrine",
                       source=SHRINE_SOURCE, expected=choices, actual=actual,
                       suggestion="Confira a prévia do Shrine em jogo e a conservação de pontos.")
            decreases = [key for key in ATTRIBUTES if build.final.get(key, 0) < actual[key]]
            self.check("shrine.final", outcome(not decreases), "Investimento crescente após Shrine",
                       source=SHRINE_SOURCE, expected="nenhuma redução", actual=decreases,
                       suggestion="Eleve os atributos finais ao piso calculado após Shrine.")
        for warning in sim["warnings"]:
            self.check("shrine.precision", "UNKNOWN", warning, source=SHRINE_SOURCE)

    def phase(self, names: list[str], stats: Stats, power: int, owned: set[str], proven_owned: set[str],
              phase: str) -> tuple[set[str], set[str]]:
        selected = self.selection.by_category["talent"]
        pending = {selected[name].id: selected[name] for name in names if name in selected}
        possible = set(owned)
        certain = set(proven_owned)
        while pending:
            progressed = False
            for id_, item in list(pending.items()):
                status = requirement_result(self.repo, item, Context(stats, power, possible, self.facts))
                if status is False:
                    continue
                proven = requirement_result(self.repo, item, Context(stats, power, certain, self.facts))
                # Negated dependencies must be absent from the complete phase selection.
                negated = any(node.op == "not" for node in walk(item.requirements.expr))
                if negated and requirement_result(self.repo, item,
                    Context(stats, power, possible | pending.keys(), self.facts)) is False:
                    continue
                possible.add(id_)
                if proven is True and status is True:
                    certain.add(id_)
                self.check("talent.obtain", "PASS" if id_ in certain else "UNKNOWN",
                           f"Requisitos de obtenção na fase {phase}", source=item.source, entity=id_,
                           expected=item.requirements.raw, actual=stats,
                           suggestion="Confirme as condições não estruturadas e a ordem de aquisição.")
                del pending[id_]
                progressed = True
            if not progressed:
                for item in pending.values():
                    self.check("talent.obtain", "FAIL", f"Requisito, dependência ausente ou ciclo na fase {phase}",
                               source=item.source, entity=item.id, expected=item.requirements.raw, actual=stats,
                               suggestion="Ajuste atributos, inclua pré-requisitos ou altere a fase.")
                break
        return possible, certain

    def equipment_and_progression(self) -> None:
        build = self.build
        final = full_stats(build.final)
        base_owned = {id_ for id_, item in self.selection.by_id.items() if item.category != "talent"}
        selected_talents = self.selection.by_category["talent"]
        talent_ids = [selected_talents[name].id for name in build.pre_talents + build.talents + build.post_talents
                      if name in selected_talents]
        if len(talent_ids) != len(set(talent_ids)):
            self.check("talent.duplicate", "FAIL", "Aquisição repetida de talento",
                       source="index/Talents.md", expected="uma fase por talento", actual=talent_ids,
                       suggestion="Mantenha uma aquisição para cada talento.")
        if build.shrine:
            pre_owned = {id_ for id_ in base_owned if self.selection.by_id[id_].category in {"race", "attunement", "origin"}}
            if build.shrine.oath and "oath:oathless" in base_owned:
                pre_owned.add("oath:oathless")
            pre_granted, pre_certain = self.phase(build.pre_talents, full_stats(build.shrine.pre), build.shrine.power,
                                                  pre_owned, pre_owned, "pré-shrine")
        else:
            pre_granted, pre_certain = set(), set()
        granted, _ = self.phase(build.talents + build.post_talents, final, build.power,
                                base_owned | pre_granted, base_owned | pre_certain, "final")
        for id_, item in self.selection.by_id.items():
            if item.category in {"race", "trait", "attunement"}:
                continue
            if item.category == "talent":
                if id_ not in granted:
                    continue
                ctx = Context(final, build.power, granted, self.facts)
                met = requirement_result(self.repo, item, ctx)
                if item.maintenance:
                    active = requirement_result(self.repo, item, ctx, "maintenance")
                    self.check("talent.maintenance", outcome(active), "Hard Requirements para efeito ativo",
                               source=item.source, entity=id_, expected=item.maintenance.raw, actual=final,
                               suggestion="Aumente o atributo final ou escolha um talento que mantenha o efeito.")
                if "Scale-down" in item.tags and met is False:
                    self.check("talent.scale_down", "WARNING", "Efeito reduzido após redistribuição",
                               source=item.source, entity=id_, expected=item.requirements.raw, actual=final)
                if item.fields.get("effect_status") == "bugged":
                    self.check("talent.effect", "WARNING", "Efeito marcado como bugado na wiki", source=item.source, entity=id_)
                elemental_req = any(node.key in ELEMENT for node in walk(item.requirements.expr))
                if build.shrine and elemental_req and item.name.startswith(("Adept ", "Expert ", "Master ")) and met is False:
                    self.check("talent.lost", "FAIL", "Talento de progressão elemental perdido após Shrine",
                               source=SHRINE_SOURCE, entity=id_, expected=item.requirements.raw,
                               actual=final, suggestion="Mantenha o requisito ou recupere o talento na fase final.")
                continue
            ctx = Context(final, build.power, granted - {id_}, self.facts,
                          self.silentheart and item.category == "weapon",
                          "race:khan" in base_owned and build.mode == "Pathfinder" and item.category in {"weapon", "equipment"})
            field = "usage" if item.usage is not None else "requirements"
            value = requirement_result(self.repo, item, ctx, field)
            if ctx.khan_discount:
                ordinary = requirement_result(self.repo, item, replace(ctx, khan_discount=False), field)
                if ordinary is not True:
                    if ctx.weapon_discount and value is True:
                        versatile = requirement_result(self.repo, item, replace(ctx, weapon_discount=False), field)
                        if versatile is not True:
                            value = None
                    self.check("race.khan.versatile", outcome(value), "Versatile de Khan aplicado à exigência de equipamento",
                               source="index/Khan.md", entity=id_, expected="redução de 3 por atributo; Power preservado",
                               actual=final, suggestion="Confirme em jogo interações de reduções cumulativas.")
            self.check("entity.requirements", outcome(value), "Requisitos da configuração final", entity=id_,
                       expected=item.requirements.raw, actual=final, source=item.source,
                       suggestion="Ajuste atributos ou confirme as condições de obtenção/uso.")
        if build.pre_talents or build.talents or build.post_talents or build.mantras:
            self.check("progression.cards", "UNKNOWN", "Disponibilidade e ordem real de cartas e fontes de aquisição",
                       source="index/Talents.md", suggestion="Confirme aquisições por Power e rotas de cartas.")
        if self.silentheart:
            incompatible = build.attunements + build.mantras
            for item in self.selection.by_category["weapon"].values():
                if is_elemental_weapon(item.name, item.fields.get("scaling", "")):
                    incompatible.append(item.name)
            self.check("silentheart.conflict", outcome(not incompatible), "Restrições de Silentheart",
                       source=SILENT_SOURCE, expected=[], actual=incompatible, entity=build.oath,
                       suggestion="Remova o elemento incompatível ou use outro Oath.")
        if build.weapon and build.enchantment:
            weapon = next(iter(self.selection.by_category["weapon"].values()), None)
            if weapon:
                allowed = weapon.fields.get("enchantable", "").casefold()
                self.check("weapon.enchantment", outcome(True if allowed == "yes" else False if allowed == "no" else None),
                           "Compatibilidade de encantamento", source=weapon.source, entity=weapon.id,
                           expected="arma encantável", actual=allowed, suggestion="Troque arma ou encantamento.")
        if build.traits:
            valid = all(0 <= n <= 6 for n in build.traits.values()) and sum(build.traits.values()) <= 12
            self.check("trait.points", outcome(valid), "Limites de Traits em Power 20", source=TRAIT_SOURCE,
                       expected="até 6 por Trait e 12 no total", actual=build.traits,
                       suggestion="Reduza os pontos de Trait.")
            if build.power < 20:
                self.check("trait.progression", "UNKNOWN", "Disponibilidade de Traits antes de Power 20",
                           source=TRAIT_SOURCE)
        if build.mode == "Pathfinder":
            def boon_points(category: str) -> int | None:
                values = [re.search(r"\b(\d+) Boon Point", item.fields.get("cost", ""), re.I)
                          for item in self.selection.by_category[category].values()]
                return sum(int(match[1]) for match in values if match) if all(values) else None
            cost, gain = boon_points("boon"), boon_points("flaw")
            status = "UNKNOWN"
            if len(build.boons) > 2 or len(build.flaws) > 2 or (gain is not None and gain > 2):
                status = "FAIL"
            elif build.boons and build.flaws and cost is not None and gain is not None:
                status = outcome(cost <= gain)
            self.check("creation.boons", status, "Seleção e saldo de Boons e Flaws de criação",
                       source="index/Boons_and_Flaws.md", expected="1–2 Boons e Flaws, custo até os pontos concedidos",
                       actual={"boons": build.boons, "flaws": build.flaws, "cost": cost, "gain": gain},
                       suggestion="Escolha Boons compatíveis com o saldo concedido pelos Flaws.")
        names = self.selection.by_category["mantra"]
        for mantra in build.mantra_modifiers:
            try:
                match = self.repo.resolve("mantra", mantra)
                valid = match.id in {item.id for item in names.values()}
            except ValueError:
                valid = False
            self.check("mantra.modifier_owner", outcome(valid), "Mantra do modificador está selecionado",
                       source="index/Mantra_Modifiers.md", entity=mantra, expected=list(names), actual=mantra,
                       suggestion="Inclua o Mantra correspondente ou remova seus modificadores.")
        for name, mods in build.mantra_modifiers.items():
            if len(mods) > 18:
                self.check("mantra.modifier_limit", "FAIL", "Limite total de modificadores por Mantra",
                           source="index/Mantra_Modifiers.md", entity=name, expected=18, actual=len(mods),
                           suggestion="Use até 18 modificadores.")
            modifier_counts = Counter(mods)
            max_copies = 4 if "talent:neural-overload" in granted else 3
            regular = self.selection.by_category["mantra_modifier"]
            excess = {mod: count for mod, count in modifier_counts.items()
                      if mod in regular and regular[mod].source.section == "Regular Modifiers" and count > max_copies}
            if excess:
                self.check("mantra.modifier_repeat", "FAIL", "Limite por modificador regular",
                           source="index/Mantra_Modifiers.md", entity=name, expected=max_copies, actual=excess,
                           suggestion="Reduza as cópias do modificador regular.")

    def request(self) -> None:
        build = self.build
        req = build.request
        if not req:
            return
        expected = {"race": [req.race], "oath": [req.oath] if req.oath else [],
                    "weapon": [req.weapon] if req.weapon else [], "origin": [req.origin] if req.origin else [],
                    "attunement": req.attunements, "mantra": req.mantras,
                    "talent": req.talents + req.pre_talents + req.post_talents}
        for category, names in req.required.items():
            expected.setdefault(category, []).extend(names)
        expected["trait"] = list(req.traits) + expected.get("trait", [])
        missing = []
        for category, names in expected.items():
            for name in names:
                try:
                    id_ = self.repo.resolve(category, name).id
                except ValueError:
                    id_ = name
                if id_ not in self.selection.by_id:
                    missing.append(f"{category}:{name}")
        for phase in ("pre_talents", "post_talents"):
            chosen = {item.id for name in getattr(build, phase) if
                      (item := self.selection.by_category["talent"].get(name))}
            for name in getattr(req, phase):
                try:
                    found = self.repo.resolve("talent", name).id in chosen
                except ValueError:
                    found = False
                if not found:
                    missing.append(f"{phase}:{name}")
        allowed = set()
        for name in req.attunements:
            try:
                allowed.add(self.repo.resolve("attunement", name).id)
            except ValueError:
                missing.append(f"attunement:{name}")
        if allowed != {item.id for item in self.selection.by_category["attunement"].values()}:
            missing.append("attunements diferentes do pedido")
        forbidden = {name.casefold() for name in req.forbidden}
        for item in self.selection.by_id.values():
            if forbidden & {name.casefold() for name in [item.id, item.name, *item.aliases]}:
                missing.append(f"proibido: {item.id}")
        if (req.shrine == "require" and not build.shrine) or (req.shrine == "never" and build.shrine):
            missing.append(f"shrine:{req.shrine}")
        if req.mode != build.mode or req.kind != build.kind:
            missing.append("modo ou tipo diferentes do pedido")
        if req.multifaceted != build.multifaceted:
            missing.append("Multifaceted diferente do pedido")
        for field, inequality in (("minimum", int.__lt__), ("maximum", int.__gt__)):
            missing.extend(f"{field}:{key}={n}" for key, n in getattr(req, field).items()
                           if inequality(build.final.get(key, 0), n))
        for name, points in req.traits.items():
            try:
                trait = self.repo.resolve("trait", name)
                actual_points = [value for key, value in build.traits.items()
                                 if self.selection.by_category["trait"].get(key) == trait]
            except ValueError:
                actual_points = []
            if actual_points != [points]:
                missing.append(f"trait:{name}={points}")
        for mantra, mods in req.mantra_modifiers.items():
            try:
                target = self.repo.resolve("mantra", mantra)
                required_ids = [self.repo.resolve("mantra_modifier", mod).id for mod in mods]
                actual_ids = [self.repo.resolve("mantra_modifier", mod).id
                              for name, group in build.mantra_modifiers.items()
                              if self.repo.resolve("mantra", name).id == target.id for mod in group]
                if Counter(required_ids) - Counter(actual_ids):
                    missing.append(f"mantra_modifiers:{mantra}")
            except ValueError:
                missing.append(f"mantra_modifiers:{mantra}")
        self.check("request.constraints", outcome(not missing), "Restrições obrigatórias do usuário",
                   expected="todas as restrições do pedido", actual=missing,
                   suggestion="Restaure as escolhas obrigatórias e remova as proibidas.")

    def run(self) -> Validation:
        self.resolve()
        build = self.build
        race = next(iter(self.selection.by_category["race"].values()), None)
        attunements = [item.name for item in self.selection.by_category["attunement"].values() if item.name in ELEMENT]
        self.attributes({} if build.multifaceted else race.bonuses if race else None, attunements)
        self.equipment_and_progression()
        self.progression_steps()
        self.request()
        if build.knowledge_version and build.knowledge_version != self.repo.metadata["version"]:
            self.check("knowledge.version", "WARNING", "Build criada com outra versão da base",
                       expected=build.knowledge_version, actual=self.repo.metadata["version"])
        states = {check.status for check in self.checks}
        state = "INVALID" if "FAIL" in states else "UNVERIFIED" if "UNKNOWN" in states else "VALID"
        sources = {(check.source.path, check.source.section): check.source for check in self.checks if check.source}
        subtotals = documented_subtotals(build.final, build.power, build.traits, self.silentheart)
        subtotals.update(selected_damage(build, self.selection.by_category))
        return Validation(state=state, knowledge_version=self.repo.metadata["version"], checks=self.checks,
                          points=self.points, shrine=self.shrine_result, subtotals=subtotals,
                          sources=list(sources.values()))

    def progression_steps(self) -> None:
        build = self.build
        previous = full_stats(build.initial or {})
        used = False
        for step in build.progression:
            if step.phase == "shrine":
                expected = build.shrine
                actual = full_stats(step.attributes or {})
                valid = bool(expected and not used and previous == full_stats(expected.pre) and
                             (expected.post is None or actual == full_stats(expected.post)))
                self.check("progression.shrine_step", outcome(valid), "Etapa de Shrine na rota",
                           source=SHRINE_SOURCE, expected=expected.model_dump() if expected else None, actual=actual,
                           suggestion="Alinhe a rota com a distribuição pré e pós-shrine.")
                used = True
                previous = actual
            elif step.attributes is not None:
                actual = full_stats(step.attributes)
                upper = full_stats(build.shrine.pre if build.shrine and not used else build.final)
                invalid = [key for key in ATTRIBUTES if not previous[key] <= actual[key] <= upper[key]]
                if invalid:
                    self.check("progression.step", "FAIL", "Atributos incompatíveis com a sequência de investimento",
                               source=ATTR_SOURCE, expected={"minimum": previous, "maximum": upper}, actual=actual,
                               suggestion="Reordene as etapas ou corrija os atributos intermediários.")
                previous = actual


def validate(repo: Repository, build: Build) -> Validation:
    return Validator(repo, build).run()
