"""Boundary between the existing rules engine and the browser executor.

No browser payload is accepted as evidence of mechanical validity.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path

from .database import Repository, write_json
from .models import ATTRIBUTES, CORE, ELEMENT, WEAPON, Build
from .reporting import build_markdown
from .validator import validate

SCHEMA = "deepwoken.site-plan/v1"
LABELS = {key: key.replace(" Weapon", " Wep.") for key in ATTRIBUTES}


def site_stats(stats: dict) -> dict:
    if set(stats) - set(ATTRIBUTES) or any(type(v) is not int or not 0 <= v <= 100 for v in stats.values()):
        raise ValueError("atributos inválidos para transferência")
    return {group: {LABELS[key]: stats.get(key, 0) for key in keys}
            for group, keys in (("base", CORE), ("weapon", WEAPON), ("attunement", ELEMENT))}


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def prepare(repo: Repository, build: Build, *, site: dict | None = None,
            multifaceted_exception: str | None = None) -> dict:
    """Revalidate every invocation, resolve IDs using SQLite, preserve rich site fields."""
    if not build.multifaceted and not multifaceted_exception:
        raise ValueError("Multifaceted obrigatório; uma exceção explícita exige --without-multifaceted MOTIVO")
    report = validate(repo, build)
    if report.state == "INVALID":
        raise ValueError("build INVALID: corrija a validação local antes da transferência")

    def name(category, value):
        return repo.resolve(category, value).name if value else "None"

    talents = list(dict.fromkeys(name("talent", value) for value in
                                build.pre_talents + build.talents + build.post_talents))
    payload = {
        "version": 3,
        "stats": {"buildName": build.name, "buildDescription": build_markdown(repo, build, report),
                  "meta": {"Race": name("race", build.race), "Oath": name("oath", build.oath),
                           "Origin": name("origin", build.origin), "Murmur": name("murmur", build.murmur),
                           "Bell": name("resonance", build.resonance), "Outfit": name("armor", build.armor)},
                  "traits": {key: build.traits.get(key, 0) for key in
                             ("Vitality", "Erudition", "Proficiency", "Songchant")},
                  **{f"boon{i+1}": name("boon", build.boons[i]) if i < len(build.boons) else "None"
                     for i in range(2)},
                  **{f"flaw{i+1}": name("flaw", build.flaws[i]) if i < len(build.flaws) else "None"
                     for i in range(3)}},
        "attributes": site_stats(build.final), "multifaceted": build.multifaceted,
        "talents": talents, "mantras": [name("mantra", value) for value in build.mantras],
        "weapons": name("weapon", build.weapon) if build.weapon else "",
        "enchant": name("enchantment", build.enchantment) if build.enchantment else "",
        "preShrine": site_stats(build.shrine.pre) if build.shrine else {},
        "postShrine": site_stats(build.shrine.post) if build.shrine and build.shrine.post else {},
    }
    if build.shrine and build.shrine.post is None:
        raise ValueError("Shrine exige snapshot post explícito; não inferir durante a transferência")
    # Additional native export details only. Never let overrides change validated selections.
    allowed = {"equipment", "weaponStars", "motif", "content", "thumbnail", "favoritedTalents"}
    site = {} if site is None else site
    if not isinstance(site, dict):
        raise ValueError("site deve ser um objeto JSON")
    if set(site) - allowed:
        raise ValueError(f"campos site não permitidos: {sorted(set(site) - allowed)}")
    payload.update(site)
    unsupported = []
    if build.mode != "Pathfinder":
        unsupported.append("mode: o contrato observado não representa Vow of Iron")
    if len(build.boons) > 2 or len(build.flaws) > 3:
        unsupported.append("boons/flaws excedem os slots observados")
    if build.equipment and "equipment" not in site:
        unsupported.append("equipment: forneça slots/qualidade/pips em site.equipment")
    if build.mantra_modifiers and "content" not in site:
        unsupported.append("mantra_modifiers: forneça site.content.mantraModifications")
    if build.fighting_style:
        style = name("fighting_style", build.fighting_style)
        if style not in talents:
            unsupported.append(f"fighting_style: representar explicitamente no site: {style}")
    if "equipment" in site:
        equipment = site["equipment"]
        if not isinstance(equipment, dict):
            raise ValueError("site.equipment deve ser objeto por slot")
        actual = [entry.get("name") for value in equipment.values()
                  for entry in (value if isinstance(value, list) else [value]) if isinstance(entry, dict)]
        required = [name("equipment", value) for value in build.equipment]
        if Counter(actual) != Counter(required):
            raise ValueError("site.equipment difere das seleções da build validada")
    if "content" in site:
        if not isinstance(site["content"], dict):
            raise ValueError("site.content deve ser um objeto")
        modifications = site["content"].get("mantraModifications", {})
        if not isinstance(modifications, dict):
            raise ValueError("mantraModifications deve ser objeto por Mantra")
        if set(modifications) - set(payload["mantras"]):
            raise ValueError("modificações referenciam Mantras não selecionados")
        # Gem/level/pips are site-only: they are not covered by the existing validator.
    checks = Counter(check.status for check in report.checks)
    result = {"schema": SCHEMA, "adapter": "native-v3-discovered-storage-or-dom",
              "validation": {"state": report.state, "counts": dict(checks),
                             "knowledge_version": report.knowledge_version},
              "multifaceted_exception": multifaceted_exception,
              "payload": payload, "unsupported": unsupported,
              "caveats": ["Detalhes nativos de equipamento/Mantras exigem revisão; não ampliam a validação mecânica."],
              "visibility": "private"}
    result["fingerprint"] = digest(result)
    return result


def runtime() -> str:
    executable = os.environ.get("DEEPWOKEN_NODE") or os.environ.get("CODEX_TASK_WORKSPACE_NODE") or shutil.which("node")
    if not executable:
        raise ValueError("Node.js ausente; instale Node 20+ e npm install em scripts/site")
    return executable


def worker(command: dict, *, timeout: int = 180) -> dict:
    script = Path(__file__).with_name("site_worker.cjs")
    started = time.perf_counter()
    try:
        process = subprocess.run([runtime(), str(script)], input=json.dumps(command),
                                 text=True, encoding="utf-8", capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "code": "EXECUTOR_TIMEOUT", "retryable": True,
                "elapsed_ms": round((time.perf_counter() - started) * 1000), "ai_calls": 0}
    try:
        result = json.loads(process.stdout)
    except ValueError:
        # Do not echo stderr, browser errors or requests: they may contain secrets.
        result = {"ok": False, "code": "EXECUTOR_FAILED", "retryable": False}
    result["process_ms"] = round((time.perf_counter() - started) * 1000)
    return result


def add_parser(actions):
    site = actions.add_parser("site", help="automação determinística do Deepwoken Builder")
    ops = site.add_subparsers(dest="site_action", required=True)
    for action in ("prepare", "apply"):
        command = ops.add_parser(action)
        command.add_argument("input", type=Path, help="Build ou envelope {build, site}")
        command.add_argument("--without-multifaceted", metavar="MOTIVO")
        command.add_argument("--output", type=Path)
        if action == "apply":
            command.add_argument("--save", action="store_true", help="salvar somente se a requisição já for privada")
            command.add_argument("--account", help="conta esperada, obrigatória para salvar")
            command.add_argument("--allow-unverified", action="store_true")
            command.add_argument("--diagnostics", action="store_true")
    for action in ("inspect", "login", "status", "logout"):
        command = ops.add_parser(action)
        if action == "inspect":
            command.add_argument("--output", type=Path)
    recover = ops.add_parser("recover", help="reconciliar salvamento incerto sem repetir escrita")
    recover.add_argument("url")
    recover.add_argument("--account", required=True)
    ops.add_parser("mcp", help="servidor MCP stdio opcional, sem ferramentas de publicação")


def execute(args, db: Path):
    action = args.site_action
    if action == "mcp":
        from .site_mcp import serve
        serve(args.root.resolve(), db)
        return "", 0
    if action in {"prepare", "apply"}:
        value = json.loads(args.input.read_bytes())
        if not isinstance(value, dict):
            raise ValueError("a entrada deve ser Build ou envelope JSON {build, site}")
        build = Build.model_validate(value.get("build", value))
        with Repository(db) as repo:
            plan = prepare(repo, build, site=value.get("site"),
                           multifaceted_exception=args.without_multifaceted)
        if action == "prepare":
            if args.output:
                write_json(args.output, plan)
            return {"ok": not plan["unsupported"], "code": "PREPARED", "fingerprint": plan["fingerprint"],
                    "validation": plan["validation"], "unsupported": plan["unsupported"],
                    "output": str(args.output) if args.output else None,
                    **({"plan": plan} if not args.output else {})}, 0 if not plan["unsupported"] else 4
        if plan["unsupported"]:
            return {"ok": False, "code": "UNSUPPORTED_FIELDS", "fields": plan["unsupported"]}, 4
        if plan["validation"]["state"] == "UNVERIFIED" and not args.allow_unverified:
            return {"ok": False, "code": "UNVERIFIED", "validation": plan["validation"],
                    "hint": "--allow-unverified preserva ressalvas; não certifica a build"}, 4
        if args.save and not args.account:
            raise ValueError("--save exige --account CONTA para conferir a identidade")
        if args.output:
            if args.output.exists():
                raise ValueError("recibo já existe; escolha outro --output antes de executar")
            args.output.parent.mkdir(parents=True, exist_ok=True)
        result = worker({"action": "apply", "plan": plan, "save": args.save,
                         "account": args.account, "diagnostics": args.diagnostics})
        if args.output:
            # An audit result is append-only, including successful URLs.
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, ensure_ascii=False, indent=2)
        return result, 0 if result.get("ok") else 4
    result = worker({"action": action, "url": getattr(args, "url", None),
                     "account": getattr(args, "account", None)}, timeout=600 if action == "login" else 180)
    if getattr(args, "output", None):
        write_json(args.output, result)
    if action == "inspect" and result.get("ok"):
        result = {"ok": True, "code": "INSPECTED", "controls": len(result["dom"]),
                  "requests": len(result["network"]), "storage": result["storage"],
                  "api": result["api"], "output": str(args.output) if args.output else None,
                  "hint": "--output salva a investigação completa"}
    return result, 0 if result.get("ok") else 4
