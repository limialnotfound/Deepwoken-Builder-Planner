from __future__ import annotations

from collections import Counter
from pathlib import Path

from .database import Repository, write_json, write_text
from .ingestion import slug
from .models import ATTRIBUTES, Build
from .search import synergies
from .validator import Validation


def human(value) -> str:
    if value is None or value == "":
        return "Indefinido"
    if isinstance(value, list):
        return ", ".join(map(str, value)) or "Nenhum"
    return str(value)


def validation_markdown(report: Validation) -> str:
    counts = Counter(check.status for check in report.checks)
    lines = [f"**Estado {report.state}**", "", f"Base {report.knowledge_version}", ""]
    for status in ("PASS", "FAIL", "UNKNOWN", "WARNING", "NOT_APPLICABLE"):
        lines.append(f"- {status} · {counts[status]}")
    lines.append("")
    for check in report.checks:
        detail = f" · {check.entity}" if check.entity else ""
        lines.append(f"- **{check.status}** · {check.description}{detail}")
        if check.status in {"FAIL", "UNKNOWN", "WARNING"} and check.suggestion:
            lines.append(f"  - {check.suggestion}")
        if check.source:
            lines.append(f"  - [Fonte, rev. {check.source.revision}]({check.source.url}?oldid={check.source.revision})")
    return "\n".join(lines) + "\n"


def build_markdown(repo: Repository, build: Build, report: Validation) -> str:
    config = {"Multifaceted": build.multifaceted, "Race": build.race, "Origin": build.origin, "Oath": build.oath,
              "Attunement": build.attunements, "Weapon": build.weapon, "Enchantment": build.enchantment,
              "Resonance": build.resonance, "Murmur": build.murmur}
    lines = [f"# {build.name}", "", "## Visão geral", "", f"- Tipo · {build.kind}",
             f"- Modo · {build.mode}", f"- Objetivos e pesos · {human(build.objectives)}",
             f"- Estilo · {human(build.playstyle or build.description)}",
             f"- Vantagens · {human(build.advantages)}", f"- Desvantagens · {human(build.disadvantages)}",
             "", "## Configuração principal", ""]
    lines.extend(f"- {key} · {human(value)}" for key, value in config.items())
    lines += ["", "## Atributos", "", "| Atributo | Bônus racial | Inicial | Pré-shrine | Pós-shrine | Final |",
              "|---|---:|---:|---:|---:|---:|"]
    stages = [build.initial, build.shrine.pre if build.shrine else None,
              build.shrine.post if build.shrine else None, build.final]
    racial = {}
    if build.race:
        try:
            racial = {} if build.multifaceted else repo.resolve("race", build.race).bonuses
        except ValueError:
            pass
    for key in ATTRIBUTES:
        values = ["–" if stage is None else str(stage.get(key, 0)) for stage in stages]
        lines.append(f"| {key} | {racial.get(key, 0) if racial is not None else '?'} | {' | '.join(values)} |")
    lines += ["", "| Etapa | Disponíveis | Investidos | Restantes |", "|---|---:|---:|---:|"]
    for stage in ("initial", "pre", "post", "final"):
        if stage in report.points:
            points = report.points[stage]
            lines.append(f"| {stage} | {points['available']} | {points['invested']} | {points['remaining']} |")
    lines += ["", "## Talentos", ""]
    for title, names in [("Antes do Shrine", build.pre_talents), ("Depois do Shrine", build.post_talents),
                         ("Sem fase obrigatória", build.talents), ("Recomendados", build.recommended),
                         ("Opcionais", build.optional), ("Alternativas", build.alternatives)]:
        lines.extend([f"### {title}", ""])
        if not names:
            lines.append("Nenhum indicado.")
        for name in names:
            try:
                talent = repo.resolve("talent", name)
            except ValueError:
                lines.append(f"- {name}")
                continue
            req = talent.requirements.raw or talent.requirements.state
            lines.append(f"- **{talent.name}** · {req}. {talent.description}")
            compatible = synergies(repo, talent, 2)
            for item in compatible:
                lines.append(f"  - {item['name']} · {item['reason']} ({item['evidence']})")
        lines.append("")
    lines += ["## Progressão", ""]
    lines.extend(f"{i}. {step.action}{f' · {step.entity}' if step.entity else ''}"
                 for i, step in enumerate(build.progression, 1))
    if not build.progression:
        lines.append("Rota indefinida.")
    lines += ["", "## Mantras e equipamentos", ""]
    for label, category, names in (("Mantras", "mantra", build.mantras), ("Equipment", "equipment", build.equipment),
                                   ("Armor", "armor", [build.armor] if build.armor else [])):
        lines.append(f"- {label} · {human(names)}")
        for name in names:
            try:
                item = repo.resolve(category, name)
            except ValueError:
                continue
            details = item.fields.get("effect") or item.description
            lines.append(f"  - {item.name} · {details[:350]}")
    lines.extend([f"- Modificadores · {human(build.mantra_modifiers)}", f"- Traits · {human(build.traits)}",
                  f"- Boons · {human(build.boons)}", f"- Flaws · {human(build.flaws)}",
                  "", "## Análise da build", "", f"- Pontuação heurística · {human(build.score)}",
                  f"- Solver · {human(build.solver)}"])
    for key, label in (("hp_base_and_known", "Subtotal conhecido de HP"),
                       ("general_pen_percentage_points", "PEN geral em pontos percentuais"),
                       ("weapon_pen_from_trait_percentage_points", "PEN de arma concedida pelo Trait"),
                       ("posture_base_and_silentheart", "Posture base e de Silentheart"),
                       ("weapon_hit_zero_stars", "Dano por golpe de arma com zero estrelas"),
                       ("weapon_innate_pen_percentage_points", "PEN inata da arma")):
        if key in report.subtotals:
            lines.append(f"- {label} · {report.subtotals[key]}")
    if scope := report.subtotals.get("weapon_damage_scope"):
        lines.append(f"- {scope}")
    for item in report.subtotals.get("mantra_hit_reference", []):
        values = ", ".join(str(value) for value in item["base_variant_hit_by_level"])
        lines.append(f"- **{item['name']}** · dano de referência por golpe, do nível 1 ao 5 · {values}")
    lines.extend(f"- {warning}" for warning in build.warnings)
    lines += ["", "## Validação", "", validation_markdown(report), "## Referências", ""]
    for ref in report.sources:
        lines.append(f"- [{ref.title}{' · ' + ref.section if ref.section else ''}, rev. {ref.revision}]"
                     f"({ref.url}?oldid={ref.revision}) · {ref.license}")
    return "\n".join(lines).rstrip() + "\n"


def save_build(repo: Repository, root: Path, build: Build, validation: Validation) -> dict[str, str]:
    directory = root / build.kind
    directory.mkdir(parents=True, exist_ok=True)
    name = slug(build.name) or "build"
    index = 1
    while True:
        stem = name if index == 1 else f"{name}-{index}"
        json_path = directory / f"{stem}.json"
        report_path = directory / f"{stem}.validation.json"
        md_path = directory / f"{stem}.md"
        if md_path.exists() or report_path.exists():
            index += 1
            continue
        try:
            json_path.touch(exist_ok=False)
        except FileExistsError:
            index += 1
            continue
        break
    build.knowledge_version = validation.knowledge_version
    build.validation_state = validation.state
    build.references = validation.sources
    try:
        write_text(md_path, build_markdown(repo, build, validation))
        write_json(report_path, validation.model_dump())
        write_json(json_path, build.model_dump())
    except BaseException:
        for path in (json_path, report_path, md_path):
            path.unlink(missing_ok=True)
        raise
    return {"json": str(json_path), "markdown": str(md_path), "validation": str(report_path),
            "knowledge_version": validation.knowledge_version}


def compare(left: Build, right: Build) -> dict:
    def changes(a: set, b: set) -> dict:
        return {"added": sorted(b - a), "removed": sorted(a - b)}
    lsel, rsel = left.selections(), right.selections()
    return {"left": left.name, "right": right.name, "versions": [left.knowledge_version, right.knowledge_version],
            "attributes": {key: {"left": left.final.get(key, 0), "right": right.final.get(key, 0),
                                 "delta": right.final.get(key, 0) - left.final.get(key, 0)}
                           for key in ATTRIBUTES if left.final.get(key, 0) != right.final.get(key, 0)},
            "selections": {key: changes(set(lsel[key]), set(rsel[key])) for key in lsel if set(lsel[key]) != set(rsel[key])},
            "talent_phases": {phase: changes(set(getattr(left, phase)), set(getattr(right, phase)))
                              for phase in ("pre_talents", "talents", "post_talents")},
            "objectives": [left.objectives, right.objectives], "shrine": [bool(left.shrine), bool(right.shrine)],
            "validation": [left.validation_state, right.validation_state], "scores": [left.score, right.score]}
