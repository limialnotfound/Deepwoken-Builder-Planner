from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .database import Repository, import_wiki, json_text, write_json, write_text
from .maintenance import doctor, refresh, update
from .mechanics import Context, simulate
from .models import ELEMENT, Build, Request, Shrine
from .reporting import build_markdown, compare, save_build, validation_markdown
from .search import dependencies, synergies
from .validator import requirement_result, validate


def limit_value(text: str) -> int:
    value = int(text)
    if not 1 <= value <= 1000:
        raise argparse.ArgumentTypeError("use um limite entre 1 e 1000")
    return value


def seconds_value(text: str) -> float:
    value = float(text)
    if not .1 <= value <= 3600:
        raise argparse.ArgumentTypeError("use 0.1 a 3600 segundos")
    return value


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(prog="deepwoken", description="Planejador determinístico de builds Deepwoken")
    command.add_argument("--root", type=Path, default=Path.cwd(), help="raiz do projeto")
    command.add_argument("--source", type=Path, help="diretório do espelho original")
    command.add_argument("--db", type=Path, help="arquivo SQLite")
    command.add_argument("--json", action="store_true", help="saída JSON para agentes")
    actions = command.add_subparsers(dest="action", required=True)
    actions.add_parser("doctor", help="diagnosticar ambiente e versões")
    actions.add_parser("import", help="importar Markdown e reconstruir dados normalizados")
    audit = actions.add_parser("audit", help="ler auditoria da última importação")
    audit.add_argument("--details", action="store_true", help="exibir listas de revisão e alterações")
    maintain = actions.add_parser("update", help="atualizar o espelho com fast-forward e reimportar")
    maintain.add_argument("--offline", action="store_true", help="reimportar a revisão local")
    maintain.add_argument("--revalidate", action="store_true", help="revalidar builds afetadas em relatórios separados")
    search = actions.add_parser("search", help="pesquisar entidades, termos e aliases")
    search.add_argument("query")
    search.add_argument("--category")
    search.add_argument("--limit", type=limit_value, default=15)
    search.add_argument("--historical", action="store_true")
    show = actions.add_parser("show", help="consultar entidade com descrição, requisitos e fonte")
    show.add_argument("category")
    show.add_argument("name")
    talent = actions.add_parser("talents", help="disponibilidade, requisitos, dependências e sinergias")
    ops = talent.add_subparsers(dest="query_type", required=True)
    for kind in ("requirements", "dependencies", "synergies"):
        op = ops.add_parser(kind, help=f"consultar {kind}")
        op.add_argument("name")
        if kind == "synergies":
            op.add_argument("--limit", type=limit_value, default=10)
    for category in ("talents", "weapons", "mantras"):
        container = ops if category == "talents" else actions.add_parser(
            category, help="listar opções compatíveis com os atributos").add_subparsers(dest="query_type", required=True)
        avail = container.add_parser("available", help="consultar requisitos frente a uma distribuição")
        avail.add_argument("attributes", type=Path, help="JSON com atributos efetivos")
        avail.add_argument("--owned", nargs="*", default=[], help="IDs de entidades já adquiridas")
        avail.add_argument("--power", type=int, choices=range(1, 21), default=20, metavar="1–20")
        avail.add_argument("--mode", choices=["Pathfinder", "Vow of Iron"], default="Pathfinder")
        avail.add_argument("--limit", type=limit_value, default=30)
        avail.add_argument("--include-unknown", action="store_true")
    shrine = actions.add_parser("shrine", help="consultar Shrine of Order")
    shrine_op = shrine.add_subparsers(dest="query_type", required=True).add_parser("simulate", help="simular redistribuição")
    shrine_op.add_argument("input", type=Path, help="JSON Shrine com pre, power e knowledge")
    shrine_op.add_argument("--race", required=True)
    shrine_op.add_argument("--multifaceted", action="store_true", help="ignorar bônus raciais de atributos")
    shrine_op.add_argument("--attunement", action="append", default=[])
    shrine_op.add_argument("--final", type=Path, help="JSON opcional com atributos finais")
    opt = actions.add_parser("optimize", help="resolver pedido e validar as candidatas independentemente")
    opt.add_argument("request", type=Path, help="arquivo JSON Request")
    opt.add_argument("--seconds", type=seconds_value, default=12)
    opt.add_argument("--limit", type=limit_value, default=2)
    opt.add_argument("--save", action="store_true", help="salvar as candidatas em builds/<tipo>")
    verification = actions.add_parser("validate", help="validar uma build JSON")
    verification.add_argument("build", type=Path)
    verification.add_argument("--output", type=Path, help="arquivo de relatório .json ou .md")
    report = actions.add_parser("report", help="gerar relatório completo e, opcionalmente, persistir uma variante")
    report.add_argument("build", type=Path)
    report.add_argument("--output", type=Path)
    report.add_argument("--save", action="store_true")
    comparison = actions.add_parser("compare", help="comparar builds sem alterar os arquivos")
    comparison.add_argument("left", type=Path)
    comparison.add_argument("right", type=Path)
    history = actions.add_parser("history", help="consultar mudanças de entidades entre importações")
    history.add_argument("id", nargs="?")
    history.add_argument("--limit", type=limit_value, default=50)
    from .automation import add_parser
    add_parser(actions)
    return command


def compact_audit(audit: dict) -> dict:
    keys = ("pages_found", "pages_processed", "pages_with_entities", "entities_by_category",
            "requirement_states", "extracted_requirements", "missing_requirements", "missing_fields",
            "coverage", "contradictory", "metadata")
    counts = ("parse_errors", "duplicates", "unresolved_references", "unresolved_redirects",
              "needs_review", "stale_overrides")
    return {**{key: audit[key] for key in keys if key in audit}, **{key: len(audit[key]) for key in counts},
            "page_changes": {key: len(value) for key, value in audit["page_changes"].items()}}


def summary(item) -> dict:
    return {"id": item.id, "name": item.name, "category": item.category,
            "requirements": item.requirements.raw, "source": item.source.model_dump()}


def available(repo: Repository, args: argparse.Namespace, category: str) -> list[dict]:
    stats = json.loads(args.attributes.read_bytes())
    if not isinstance(stats, dict) or any(type(v) is not int for v in stats.values()):
        raise ValueError("attributes deve conter um objeto JSON com valores inteiros")
    not_attuned = not any(stats.get(key, 0) for key in ELEMENT)
    owned = set(args.owned)
    ctx = Context(stats, args.power, owned, {"attunementless": not_attuned}, "oath:silentheart" in owned and category == "weapon")
    result = []
    for item in sorted(repo.iter_category(category), key=lambda item: item.name.casefold()):
        if item.modes and args.mode not in item.modes:
            continue
        met = requirement_result(repo, item, ctx, "usage" if item.usage is not None else "requirements")
        if met is True or (met is None and args.include_unknown):
            result.append({**summary(item), "status": "PASS" if met is True else "UNKNOWN"})
        if len(result) >= args.limit:
            break
    return result


def execute(args: argparse.Namespace):
    root = args.root.resolve()
    source = (args.source or root / "sources" / "deepwoken-wiki").resolve()
    data = root / "data"
    db = (args.db or data / "deepwoken.db").resolve()
    reports, builds = root / "reports", root / "builds"
    if args.action == "site":
        from .automation import execute as execute_site
        result, code = execute_site(args, db)
        return (json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
                if not isinstance(result, str) else result), code
    if args.action == "doctor":
        return doctor(source, db), 0
    if args.action == "import":
        return compact_audit(import_wiki(source, db, data, reports)), 0
    if args.action == "audit":
        audit = json.loads((reports / "import-audit.json").read_bytes())
        return (audit if args.details else compact_audit(audit)), 0
    if args.action == "update":
        handler = refresh if args.offline else update
        return handler(source, db, data, reports, builds, args.revalidate), 0
    if args.action == "compare":
        return compare(Build.model_validate_json(args.left.read_bytes()),
                       Build.model_validate_json(args.right.read_bytes())), 0
    if not db.is_file():
        raise ValueError("base SQLite ausente. Execute deepwoken import.")
    with Repository(db) as repo:
        if args.action == "search":
            return [summary(item) for item in repo.search(args.query, args.category, args.limit, args.historical)], 0
        if args.action == "show":
            return repo.resolve(args.category, args.name).model_dump(), 0
        if args.action == "history":
            return repo.history(args.id, args.limit), 0
        if args.action in {"talents", "weapons", "mantras"}:
            query = args.query_type
            if query == "available":
                return available(repo, args, args.action[:-1]), 0
            item = repo.resolve("talent", args.name)
            if query == "requirements":
                return {"name": item.name, "requirements": item.requirements.model_dump(),
                        "maintenance": item.maintenance.model_dump() if item.maintenance else None,
                        "source": item.source.model_dump()}, 0
            if query == "dependencies":
                return dependencies(repo, item), 0
            return synergies(repo, item, args.limit), 0
        if args.action == "shrine":
            shrine = Shrine.model_validate_json(args.input.read_bytes())
            race = repo.resolve("race", args.race)
            if race.bonuses is None:
                raise ValueError(f"bônus raciais ausentes para {race.name}")
            elements = [repo.resolve("attunement", name).name for name in args.attunement]
            if any(name not in ELEMENT for name in elements):
                raise ValueError("attunement deve ser um elemento jogável")
            result = simulate(shrine, race.bonuses, elements, json.loads(args.final.read_bytes()) if args.final else None, multifaceted=args.multifaceted)
            return result, 3 if result["errors"] else 0
        if args.action == "optimize":
            from .optimizer import optimize

            request = Request.model_validate_json(args.request.read_bytes())
            result = optimize(repo, request, args.seconds, args.limit)
            if args.save:
                for pair in result["candidates"]:
                    from .validator import Validation

                    pair["saved"] = save_build(repo, builds, Build.model_validate(pair["build"]),
                                               Validation.model_validate(pair["validation"]))
            return result, 0 if result["candidates"] else (3 if result["state"] == "INFEASIBLE" else 4)
        build = Build.model_validate_json(args.build.read_bytes())
        report = validate(repo, build)
        if args.action == "validate":
            markdown = validation_markdown(report)
            if args.output:
                if args.output.suffix.casefold() == ".md":
                    write_text(args.output, markdown)
                else:
                    write_json(args.output, report.model_dump())
            return (report.model_dump() if args.json else markdown), (
                3 if report.state == "INVALID" else 4 if report.state == "UNVERIFIED" else 0)
        markdown = build_markdown(repo, build, report)
        payload = {"build": build.model_dump(), "validation": report.model_dump(), "markdown": markdown}
        if args.output:
            if args.output.suffix.casefold() == ".json":
                write_json(args.output, payload)
            else:
                write_text(args.output, markdown)
        if args.save:
            payload["saved"] = save_build(repo, builds, build, report)
        return (payload if args.json or args.save else markdown), (3 if report.state == "INVALID" else 0)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--json" in argv:
        argv = ["--json", *[part for part in argv if part != "--json"]]
    args = parser().parse_args(argv)
    try:
        result, code = execute(args)
    except (OSError, ValueError, sqlite3.Error) as exc:
        message = {"error": str(exc)}
        print(json_text(message).rstrip() if args.json else str(exc), file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f"Dependência ausente: {exc}. Instale o projeto com python -m pip install -e .", file=sys.stderr)
        return 2
    sys.stdout.write(result if isinstance(result, str) else json_text(result))
    return code
