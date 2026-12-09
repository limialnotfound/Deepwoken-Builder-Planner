from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from .models import ALIASES, ATTRIBUTES, ELEMENT, WEAPON, Entity, Expr, Requirement, Source

LINK = re.compile(r"\[([^\]\n]+)\]\(<?([^)\n>]+)>?\)")
HEADING = re.compile(r"^(#{2,6}) (.+)$", re.M)
STAT_NAMES = "|".join(map(re.escape, sorted(ALIASES, key=len, reverse=True)))
NUMBER = re.compile(rf"(\d+)\s+({STAT_NAMES})(?:\s*\(investment\))?", re.I)
BARE = re.compile(rf"{STAT_NAMES}", re.I)
CARD = re.compile(r"^- +([^\n]+?)\s+\\\[([^\n]*?\bTalent\b[^\n]*?)\\\]\s*[-–—]\s*(.*)", re.M)
META_LIST = re.compile(r'"(?:[^"\\]|\\.)*"|[^,]+')
ROW = re.compile(r"^\|\s*([^|\r\n]+?)\s*\|\s*(.*?)\s*\|[ \t]*$", re.M)
AGGREGATES = {
    "Talents", "Attributes", "Weapons", "Attunements", "Origins", "Aspects", "Enchantments",
    "Equipment", "Outfits", "Oaths", "Murmurs", "Resonance", "Resonances", "Mantras",
    "Mantra Modifiers", "Deep Shrines", "Fists", "Traits", "Boons and Flaws", "Monster Mantras",
}
CATEGORY = {
    "oaths": "oath", "weapons": "weapon", "equipment": "equipment", "outfits": "armor",
    "armor": "armor", "origins": "origin", "aspects": "race", "attunement": "attunement",
    "enchantments": "enchantment", "resonances": "resonance", "murmurs": "murmur",
    "fighting styles": "fighting_style", "deep gems": "mantra_modifier",
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", plain(text).casefold()).strip("-")


def plain(text: str) -> str:
    text = LINK.sub(r"\1", text)
    return re.sub(r"<[^>\n]+>", "", text).replace("**", "").replace("\\", "").strip()


def entity_id(category: str, name: str) -> str:
    return f"{category}:{slug(name)}"


@dataclass(frozen=True)
class Page:
    source: Source
    categories: list[str]
    body: str
    digest: str


def scalar(value: str) -> str:
    return json.loads(value) if value.startswith('"') else value


def read_page(path: Path, root: Path) -> Page:
    raw = path.read_bytes()
    lines = raw.decode("utf-8-sig").splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("frontmatter ausente")
    end = lines.index("---", 1)
    properties = dict(line.split(": ", 1) for line in lines[1:end]
                      if ": " in line and not line.startswith(" "))
    source = Source(title=scalar(properties["title"]), revision=int(properties["revid"]),
                    url=properties["source"], path=path.relative_to(root).as_posix(),
                    license=properties["license"])
    categories = [scalar(part.strip()) for part in META_LIST.findall(properties.get("categories", "[]")[1:-1])
                  if part.strip()]
    return Page(source, categories, "\n".join(lines[end + 1:]).strip(), hashlib.sha256(raw).hexdigest())


def sections(body: str) -> list[tuple[str, str]]:
    matches = list(HEADING.finditer(body))
    return [(match[2], body[match.end():matches[i+1].start() if i+1 < len(matches) else len(body)].strip())
            for i, match in enumerate(matches)]


def group(op: str, items: list[Expr]) -> Expr:
    if len(items) == 1:
        return items[0]
    return Expr(op=op, args=items)


def walk(expr: Expr | None):
    if expr is not None:
        yield expr
        for child in expr.args:
            yield from walk(child)


def parse_atom(text: str, page: str, default: tuple[str, int] | None = None) -> Expr:
    stripped = plain(text)
    match = NUMBER.fullmatch(stripped)
    if match:
        return Expr(op="min", key=ALIASES[match[2].casefold()], value=int(match[1]))
    if bound := re.fullmatch(r"(at most|no more than|exactly)\s+(.+)", stripped, re.I):
        if match := NUMBER.fullmatch(bound[2]):
            return Expr(op="eq" if bound[1].casefold() == "exactly" else "max",
                        key=ALIASES[match[2].casefold()], value=int(match[1]))
    if match := re.fullmatch(r"(?:LVL|Power)\s*(\d+)\+?", stripped, re.I):
        return Expr(op="min", key="Power", value=int(match[1]))
    if default and BARE.fullmatch(stripped):
        return Expr(op="min", key=ALIASES[stripped.casefold()], value=default[1])
    if stripped.casefold() in {"attunement-less", "attunementless"}:
        return Expr(op="fact", key="attunementless")
    if match := re.fullmatch(rf"(\d+) Weapon \((.*)\)", stripped, re.I):
        aliases = {"light": WEAPON[0], "medium": WEAPON[1], "heavy": WEAPON[2]}
        options = [re.fullmatch(r"(\d+)\s+(light|medium|heavy)", part.strip(), re.I)
                   for part in match[2].split("//")]
        if all(options):
            return group("or", [Expr(op="min", key=aliases[part[2].lower()], value=int(part[1]))
                                for part in options if part])
    if match := LINK.fullmatch(text.strip().removesuffix(" (Mantra)").replace("**", "")):
        target = match[2].partition("#")
        filename = target[0].rsplit("/", 1)[-1]
        if target[1] and (filename == "Talents.md" or (not filename and page.startswith("Talents"))):
            return Expr(op="entity", key=f"talent:{slug(target[2])}")
        if target[1] and (filename.removesuffix(".md") in ELEMENT + ("Attunement-less",)):
            return Expr(op="entity", key=entity_id("mantra", match[1]))
        if filename.startswith("Oath%") and not target[1]:
            return Expr(op="entity", key=entity_id("oath", match[1].removeprefix("Oath: ")))
    return Expr(op="unknown", key=text.strip() or "cláusula vazia")


def split_clauses(text: str, delimiter: str) -> list[str]:
    parts, start, depth = [], 0, 0
    folded = text.casefold()
    for i, char in enumerate(text):
        if i < start:
            continue
        if char in "([":
            depth += 1
        elif char in ")]":
            depth = max(0, depth - 1)
        elif depth == 0 and folded.startswith(delimiter.casefold(), i):
            parts.append(text[start:i].strip())
            start = i + len(delimiter)
    return parts + [text[start:].strip()]


def parse_requirement(raw: str | None, page: str) -> Requirement:
    if raw is None:
        return Requirement()
    text = raw.strip().strip(".")
    if text.casefold() in {"none", "n/a", "no requirements"}:
        return Requirement(state="none", raw=raw, expr=Expr(op="true"))
    groups = []
    for alternative in split_clauses(text, " OR "):
        clauses = []
        for clause in split_clauses(alternative, ","):
            options = split_clauses(clause, "//")
            first = NUMBER.fullmatch(plain(options[0]))
            clauses.append(group("or", [parse_atom(item, page, (first[2], int(first[1])) if first else None)
                                        for item in options]))
        groups.append(group("and", clauses))
    expr = group("or", groups)
    state = "unparsed" if any(node.op == "unknown" for node in walk(expr)) else "verified"
    if impossible_bounds(expr):
        state = "contradictory"
    return Requirement(state=state, raw=raw, expr=expr)


def impossible_bounds(expr: Expr) -> bool:
    if expr.op == "or":
        return all(impossible_bounds(child) for child in expr.args)
    if expr.op != "and":
        return False
    def conjunction(node: Expr):
        if node.op == "and":
            for child in node.args:
                yield from conjunction(child)
        else:
            yield node
    ranges: dict[str, tuple[int, int]] = {}
    for node in conjunction(expr):
        if node.op == "or" and impossible_bounds(node):
            return True
        if node.op in {"min", "max", "eq"}:
            lower, upper = ranges.get(node.key, (0, 10**9))
            lower = max(lower, node.value) if node.op in {"min", "eq"} else lower
            upper = min(upper, node.value) if node.op in {"max", "eq"} else upper
            if lower > upper:
                return True
            ranges[node.key] = lower, upper
    return False


class TableRows(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []
        elif tag in {"br", "p", "li"} and self.cell is not None:
            self.cell.append(" ")

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def make(page: Page, category: str, name: str, original: str, *, section: str | None = None,
         description: str | None = None, **kwargs) -> Entity:
    short = name.removeprefix("Oath: ") if category == "oath" else name
    return Entity(id=entity_id(category, short), category=category, name=name, original=original,
                  description=plain(description if description is not None else original),
                  source=page.source.model_copy(update={"section": section}), **kwargs)


def talents(page: Page) -> list[Entity]:
    cards = list(CARD.finditer(page.body))
    heads = list(HEADING.finditer(page.body))
    result = []
    for i, card in enumerate(cards):
        next_heading = next((h.start() for h in heads if h.start() > card.start()), len(page.body))
        stop = min(next_heading, cards[i+1].start()) if i+1 < len(cards) else next_heading
        block = page.body[card.start():stop].strip()
        section = next((h[2] for h in reversed(heads) if h.start() < card.start()), None)
        raw = re.search(r"^\s*- +(?:Prerequisites?|Requirements?):[ \t]*(.+)$", block, re.M | re.I)
        tags_line = re.search(r"^\s*- +Tags:[ \t]*(.+)$", block, re.M)
        tags = [plain(tag) for tag in re.findall(r"\\\[(.*?)\\\]", tags_line[1])] if tags_line else []
        name = plain(card[1])
        req = parse_requirement(raw[1].strip() if raw else None, page.source.title)
        fields = {"rarity": card[2].split(",", 1)[0], "effect": plain(card[3])}
        mutual = re.search(r"^\s*- +Mutual Exclusives?:[ \t]*(.+)$", block, re.M | re.I)
        incompatible = []
        if mutual:
            fields["mutual exclusives"] = mutual[1].strip()
            incompatible = [f"talent:{slug(target.split('#', 1)[1])}" for _, target in LINK.findall(mutual[1])
                            if "#" in target and target.split("#", 1)[0] in {"", "Talents.md"}]
        if "currently bugged and does not work" in block.casefold():
            fields["effect_status"] = "bugged"
        result.append(make(page, "talent", name, block, section=section, subcategory=section,
                           description=card[3], requirements=req, tags=tags, fields=fields,
                           incompatible=incompatible,
                           maintenance=req if "Hard Requirements" in tags else None,
                           status="historical" if {"Vaulted", "Removed"} & set(tags) else "current",
                           modes=["Vow of Iron"] if page.source.title.endswith("Vow of Iron") else [],
                           confidence="parsed" if req.state in {"verified", "none"} else "partial"))
    return result


def mantra_sections(page: Page) -> list[Entity]:
    result = []
    for title, block in sections(page.body):
        match = re.fullmatch(r"(.+?)\s+\(([☆★]+)\)", title)
        if not match:
            continue
        atoms = [line.strip() for line in block.splitlines()
                 if NUMBER.fullmatch(line.strip()) or
                 ("," in line and all(NUMBER.fullmatch(x) for x in split_clauses(line, ",")))]
        raw = atoms[0] if atoms else None
        req = parse_requirement(raw, page.source.title)
        stars = len(match[2])
        if page.source.title in ELEMENT and stars <= 3:
            threshold = (1, 20, 30, 50)[stars]
            gate = Expr(op="min", key=page.source.title, value=threshold)
            req = Requirement(state=req.state if req.expr else "unparsed", raw=raw,
                              expr=group("and", [gate, req.expr or Expr(op="unknown", key="infobox ausente")]))
        result.append(make(page, "mantra", match[1], block, section=title, subcategory=page.source.title,
                           requirements=req, fields={"stars": str(stars)}))
    return result


def aggregate(page: Page) -> list[Entity]:
    name = page.source.title
    if name in {"Talents", "Talents/Vow of Iron", "Talents/Oaths", "Talents/Equipment"}:
        return talents(page)
    if name == "Traits":
        return [make(page, "trait", title, block, section=title,
                     requirements=Requirement(state="none", expr=Expr(op="true")))
                for title, block in sections(page.body)
                if title in {"Vitality", "Erudition", "Proficiency", "Songchant"}]
    if name == "Boons and Flaws":
        result = []
        for title, block in sections(page.body):
            if title not in {"Boons", "Flaws"}:
                continue
            parser = TableRows()
            category = "boon" if title == "Boons" else "flaw"
            parts = re.split(r"^\*\*(Base|Unlockable|Special) (?:Boons|Flaws):\*\*$", block, flags=re.M)
            for availability, content in zip(parts[1::2], parts[2::2], strict=True):
                parser = TableRows()
                parser.feed(content)
                for row in parser.rows:
                    if len(row) >= 3 and row[0] and row[0] != "Name" and row[1]:
                        req = Requirement(state="none", expr=Expr(op="true")) if availability == "Base" else Requirement()
                        result.append(make(page, category, row[0], "\n".join(row[1:]), section=title,
                                           description=row[1], fields={"effect": row[2], "cost": row[-1],
                                           "availability": availability}, requirements=req, modes=["Pathfinder"]))
        return result
    if name == "Attributes":
        found = []
        for title, block in sections(page.body):
            key = title.partition(" (")[0]
            if key in ATTRIBUTES:
                found.append(make(page, "attribute", key, block, section=title))
        present = {item.name for item in found}
        for key in (*ATTRIBUTES, "Body", "Mind"):
            if key not in present:
                found.append(make(page, "attribute", key, "", section="Body and Mind" if key in {"Body", "Mind"}
                                  else "Attunement Attributes" if key in ELEMENT else "Weapon Attributes"))
        return found
    if name == "Weapons":
        weapon_types = ("Daggers", "Fists", "Rapiers", "Bows", "Swords", "Spears", "Clubs", "Staves",
                        "Greataxes", "Greatswords", "Greathammers", "Greatcannons", "Pistols",
                        "Light Weapons", "Medium Weapons", "Heavy Weapons")
        matches = list(re.finditer(r"^\*\*([^*\n]+):\*\*\s*\n", page.body, flags=re.M))
        short_names = {"Light": "Light Weapons", "Medium": "Medium Weapons", "Heavy": "Heavy Weapons"}
        return [make(page, "weapon_type", short_names.get(match[1], match[1]),
                     page.body[match.end():next_match.start()].split("<table", 1)[0].strip(),
                     section="Types of Weapons")
                for match, next_match in zip(matches[:-1], matches[1:], strict=True)
                if short_names.get(match[1], match[1]) in weapon_types]
    if name == "Mantra Modifiers":
        block = dict(sections(page.body)).get("Regular Modifiers", "")
        rows = re.split(r"^\|\s*$", block, flags=re.M)
        return [make(page, "mantra_modifier", line, "\n".join(rows[i:i+4]), section="Regular Modifiers")
                for i, row in enumerate(rows) if (line := row.strip()) and
                re.fullmatch(r"[A-Z][A-Za-z '’-]{2,40}", line) and
                line not in {"Modifier", "Effects", "Notes", "Drops", "None", "N/A"} and
                re.search(r"\+\d", "".join(rows[i+1:i+3]))]
    return []


def extract(page: Page) -> list[Entity]:
    name = page.source.title
    result = aggregate(page)
    if name in (*ELEMENT, "Attunement-less"):
        result.extend(mantra_sections(page))
    if name in AGGREGATES or name.startswith(("Talents/", "Version History", "User:", "Template:", "Category:")):
        return result
    categories = {value.casefold() for value in page.categories}
    fields = {key.strip().casefold(): value.strip() for key, value in ROW.findall(page.body)
              if re.fullmatch(r"[\w .-]+", key.strip()) and value.strip() not in {"", "---"}}
    kinds = {CATEGORY[key] for key in categories & CATEGORY.keys()}
    if name.startswith("Deep Shrines/"):
        kinds.add("shrine")
        name = name.split("/", 1)[1]
    if not kinds:
        return result
    lookup = dict(sections(page.body))
    description = fields.get("description") or lookup.get("Description") or lookup.get("Overview")
    if description is None:
        description = next((line for line in page.body.splitlines()
                            if line and not line.startswith(("#", "|", "<"))), page.source.title)
    modes = [label for label in ("Pathfinder", "Vow of Iron") if f"{label.casefold()} exclusive" in categories]
    historical = any(word in name.casefold() for word in ("old silentheart", "(removed)", "(old)", "(legacy)"))
    historical |= bool({"removed content", "historical", "unobtainable"} & categories)
    for kind in sorted(kinds):
        raw = fields.get("oath_req") if kind == "oath" else fields.get("requirements") or fields.get("req")
        base = raw
        aliases = []
        if kind == "weapon" and fields.get("alloyed name") and raw and " / " in raw:
            base, alloy = raw.split(" / ", 1)
            version = fields["alloyed name"]
            alloy_fields = {**fields, "requirements": alloy, "variant of": name}
            for key, value in fields.items():
                if " / " in value and key != "requirements":
                    alloy_fields[key] = value.split(" / ", 1)[1]
            alloy_req = parse_requirement(alloy, page.source.title)
            result.append(make(page, kind, version, page.body, description=description,
                               requirements=alloy_req, usage=alloy_req, fields=alloy_fields,
                               subcategory=fields.get("type"), modes=modes,
                               status="historical" if historical else "current"))
        if kind == "oath":
            aliases.append(name.removeprefix("Oath: "))
        req = parse_requirement(base, page.source.title)
        if kind == "oath" and "Obtainment" in lookup:
            missing = Expr(op="unknown", key="Condições de Obtainment da página")
            expr = group("and", [req.expr, missing]) if req.expr else missing
            req = Requirement(state="unparsed", raw=base, expr=expr)
        bonuses = None
        if kind == "race":
            bonuses = {ALIASES[stat.casefold()]: int(number) for number, stat in
                       re.findall(rf"\+(\d+)\s+({STAT_NAMES})\b", fields.get("traits", ""), re.I)} or None
        entity = make(page, kind, name, page.body, description=description, fields=fields, aliases=aliases,
                      subcategory=fields.get("type"), tags=page.categories, requirements=req,
                      usage=req if kind in {"equipment", "weapon"} else None, bonuses=bonuses, modes=modes,
                      status="historical" if historical else "current",
                      confidence="parsed" if req.state in {"verified", "none"} else "partial")
        result.append(entity)
        if kind == "weapon" and "Critical" in lookup:
            result.append(make(page, "weapon_critical", name, lookup["Critical"], section="Critical",
                               subcategory=fields.get("type"),
                               requirements=Requirement(state="verified", expr=Expr(op="entity", key=entity.id))))
    return result


def read_overrides(directory: Path, entities: dict[str, Entity], audit: dict) -> bytes:
    digest = hashlib.sha256()
    for path in sorted(directory.glob("*.json")):
        raw = path.read_bytes()
        digest.update(path.name.encode() + b"\0" + raw)
        for entity_id_, entry in json.loads(raw).items():
            base = entities.get(entity_id_)
            if not base or base.source.revision != entry["revision"]:
                audit["stale_overrides"].append(entity_id_)
                continue
            update = entry["set"]
            forbidden = {"id", "source", "name", "category", "original"} & update.keys()
            if forbidden:
                raise ValueError(f"override altera identidade ou proveniência: {entity_id_}")
            data = base.model_dump()
            data.update(update)
            data["confidence"] = "reviewed"
            if "fields" in update:
                data["fields"] = {**base.fields, **update["fields"]}
            for field in ("requirements", "usage", "maintenance"):
                if field in update and isinstance(update[field], dict):
                    previous = getattr(base, field)
                    data[field] = {"raw": previous.raw if previous else None, **update[field]}
            entities[entity_id_] = Entity.model_validate(data)
    return digest.digest()


def git_revision(root: Path) -> str | None:
    if not (root / ".git").exists():
        return None
    try:
        return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def resolve_names(entities: dict[str, Entity]) -> None:
    names: dict[str, set[str]] = {}
    for item in entities.values():
        if item.category != "talent" or item.status != "current":
            continue
        for name in (item.name, *item.aliases):
            names.setdefault(name.casefold(), set()).add(item.id)

    def resolve(expr: Expr) -> Expr:
        if expr.op == "unknown":
            matches = names.get(plain(expr.key).casefold(), set())
            if len(matches) == 1:
                return Expr(op="entity", key=next(iter(matches)))
        if expr.args:
            return expr.model_copy(update={"args": [resolve(child) for child in expr.args]})
        return expr

    for item in entities.values():
        if item.category != "talent":
            continue
        if raw := item.fields.get("mutual exclusives"):
            targets = set(item.incompatible)
            for part in split_clauses(raw, ","):
                matches = names.get(plain(part).casefold(), set())
                if len(matches) == 1:
                    targets.update(matches)
            item.incompatible = sorted(targets)
        if item.requirements.state == "unparsed" and item.requirements.expr is not None:
            expr = resolve(item.requirements.expr)
            item.requirements.expr = expr
            if not any(node.op == "unknown" for node in walk(expr)):
                item.requirements.state = "verified"
                item.confidence = "parsed"


def load_corpus(root: Path, overrides: Path) -> tuple[list[Page], dict[str, Entity], dict]:
    paths = sorted((root / "index").rglob("*.md"))
    if not paths:
        raise ValueError(f"nenhuma página Markdown em {root / 'index'}")
    pages, entities = [], {}
    audit = {"pages_found": len(paths), "parse_errors": [], "duplicates": [], "stale_overrides": [],
             "unresolved_references": [], "unresolved_redirects": [], "needs_review": []}
    digest = hashlib.sha256()
    for path in paths:
        try:
            page = read_page(path, root)
            extracted = extract(page)
            pages.append(page)
            digest.update(page.source.path.encode() + b"\0" + page.digest.encode())
            for item in extracted:
                if item.id in entities:
                    audit["duplicates"].append({"id": item.id, "kept": entities[item.id].source.path,
                                                "other": item.source.path})
                else:
                    entities[item.id] = item
        except (ValueError, KeyError, UnicodeError) as exc:
            audit["parse_errors"].append({"path": path.relative_to(root).as_posix(), "error": str(exc)})
    redirects = root / ".utils" / "state" / "redirects.json"
    if redirects.is_file():
        raw = redirects.read_bytes()
        digest.update(raw)
        titles = {page.source.title for page in pages}
        by_title: dict[str, list[Entity]] = {}
        for item in entities.values():
            by_title.setdefault(item.source.title, []).append(item)
        for alias, record in sorted(json.loads(raw).items()):
            destination = record["to"]
            if fragment := record.get("fragment"):
                matches = [item for item in by_title.get(destination, [])
                           if slug(item.name) == slug(fragment) or
                           (item.source.section and slug(item.source.section) == slug(fragment))]
            else:
                matches = [item for item in by_title.get(destination, [])
                           if item.name == destination or item.category == "shrine"]
            if destination not in titles:
                audit["unresolved_redirects"].append({"alias": alias, "target": destination})
            for item in matches:
                if alias != item.name and alias not in item.aliases:
                    item.aliases.append(alias)
    resolve_names(entities)
    digest.update(read_overrides(overrides, entities, audit))
    requirement_states = Counter()
    missing_fields: Counter[str] = Counter()
    covered_pages = set()
    for item in entities.values():
        covered_pages.add(item.source.path)
        req = item.requirements
        requirement_states[req.state] += 1
        if not item.description.strip():
            missing_fields["description"] += 1
        if req.state == "unknown":
            missing_fields["requirements"] += 1
        if item.category == "race" and item.bonuses is None:
            missing_fields["racial_bonuses"] += 1
        if item.category in {"equipment", "weapon"} and (item.usage is None or item.usage.state == "unknown"):
            missing_fields["usage"] += 1
        broken = sorted({node.key for node in walk(req.expr) if node.op == "entity" and node.key not in entities})
        if broken:
            item.confidence = "partial"
            audit["unresolved_references"].append({"id": item.id, "targets": broken})
        if req.state in {"unknown", "unparsed", "contradictory"} or broken:
            audit["needs_review"].append(item.id)
    audit.update(pages_processed=len(pages), pages_with_entities=len(covered_pages),
                 entities_by_category=dict(sorted(Counter(item.category for item in entities.values()).items())),
                 requirement_states=dict(requirement_states),
                 extracted_requirements=sum(item.requirements.expr is not None for item in entities.values()),
                 missing_requirements=requirement_states["unknown"],
                 missing_fields=dict(missing_fields),
                 coverage={"page_metadata_fraction": round(len(pages) / len(paths), 4),
                           "source_pages_with_entities_fraction": round(len(covered_pages) / len(paths), 4),
                           "requirements_verified_or_none_fraction": round(
                               (requirement_states["verified"] + requirement_states["none"]) / max(1, len(entities)), 4)},
                 contradictory=requirement_states["contradictory"], commit=git_revision(root),
                 corpus_sha256=digest.hexdigest())
    return pages, entities, audit
