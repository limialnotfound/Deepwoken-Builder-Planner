"""Consolida evidências e complemento; utiliza o repositório existente em leitura."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / ".local-deps")]
from deepwoken.database import Repository
from deepwoken.models import Build

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

delivery = read(root / "reports/chime-delivery-saved.json")
saved = delivery["saved"]
build = Build.model_validate(read(saved["json"]))
validation = read(saved["validation"])
guide_path = root / "reports/chime-2026-11-26-guia.md"
guide = guide_path.read_text(encoding="utf-8")
evidence = {}
extra_sources = []
with Repository(root / "data/deepwoken.db") as repo:
    for category, names in build.selections().items():
        for name in names:
            entity = repo.resolve(category, name)
            evidence[entity.id] = entity.model_dump()
    for name in ("Drowned", "Entanglement", "Multiplicity", "Viscosity"):
        entity = repo.resolve("enchantment", name)
        evidence[entity.id] = entity.model_dump()
    tables = []
    for label, names in (("Pré-Shrine — 14 cartas planejadas", build.pre_talents), ("Pós-Shrine — 36 cartas planejadas", build.post_talents)):
        tables += [f"### {label}", "", "| Talent | Requisito de aquisição na base |", "|---|---|"]
        for name in names:
            entity = repo.resolve("talent", name)
            req = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", entity.requirements.raw or entity.requirements.state)
            req = req.replace("|", "\\|").replace("\n", " ")
            display = entity.name.strip("_")
            tables.append(f"| {display} | {req} |")
        tables.append("")
    for path in ("index/Mantras.md", "index/Mantra_Modifiers.md", "index/Equipment.md", "index/Outfits.md", "index/Enchantments.md", "index/Attributes_Unbound.md", "index/Attunement_Trainers.md", "index/Chime_of_Conflict.md", "index/Version_History/2026.md"):
        source = repo.source(path)
        if source:
            extra_sources.append(source.model_dump())
    assert len(build.pre_talents) + len(build.post_talents) == 50
    assert len({repo.resolve("talent", t).id for t in build.pre_talents + build.post_talents}) == 50

guide = guide.replace("<!-- TALENT_TABLES -->", "\n".join(tables))
sources = {s["path"]: s for s in extra_sources}
for e in evidence.values():
    sources[e["source"]["path"]] = e["source"]
reference_lines = ["## Fontes e arquivos da entrega", ""]
for source in sorted(sources.values(), key=lambda s: s["title"]):
    reference_lines.append(f'- [{source["title"]}, rev. {source["revision"]}]({source["url"]}?oldid={source["revision"]})')
reference_lines += ["", "Arquivos locais da variante escolhida:", ""]
for label, path in (("Build JSON", saved["json"]), ("Relatório gerado por report --save", saved["markdown"]), ("Validação integral", saved["validation"]), ("Manifesto de transferência", root / "reports/chime-2026-11-26-transferencia.json"), ("Entidades e fontes consultadas", root / "reports/chime-2026-11-26-evidencias.json"), ("Execução do validador", root / "reports/chime-validation-execution.json")):
    reference_lines.append(f"- [{label}]({Path(path).as_posix()})")
guide = guide.replace("<!-- ARTIFACT_LINKS -->", "\n".join(reference_lines))
guide_path.write_text(guide, encoding="utf-8")

mantra_levels = {"Shadow Gun": 5, "Shadow Eruption": 5, "Rising Shadow": 5, "Shadow Assault": 5, "Reinforce": 4}
equipment_slots = dict(zip(("Head", "Arms", "Legs", "Face", "Torso", "Earrings", "Ring 1", "Ring 2", "Ring 3", "Ring 4"), build.equipment, strict=True))
manifest = {
    "date": "2026-11-26",
    "selected_variant": saved,
    "knowledge_version": validation["knowledge_version"],
    "source_commit": "d8cae9eaba4b9225476a52bd4b85774747f4af0f",
    "local_validation": {"state": validation["state"], "counts": {status: sum(c["status"] == status for c in validation["checks"]) for status in ("PASS", "FAIL", "UNKNOWN", "WARNING")}, "executed_cli_exit_code": 4, "combat_tested": False, "meta_proven": False},
    "builder": {"url": "https://deepwoken.co/builder", "observed_account": "[conta removida]", "required_visibility": "private", "visibility_confirmed": False, "status": "BLOCKED_PRIVACY", "saved_build_url": None, "saved": False, "published": False, "observed_controls": ["Save & share", "Save & get share link", "Download JSON", "Export image"], "settings_checked": True, "reason": "Nenhuma opção explícita de privacidade no salvamento, descrição ou Settings; não salvar com visibilidade desconhecida."},
    "configuration": {key: getattr(build, key) for key in ("name", "race", "origin", "mode", "power", "oath", "attunements", "weapon", "enchantment", "armor", "murmur", "resonance", "traits", "boons", "flaws")},
    "attributes": {"initial": build.initial, "pre": build.shrine.pre, "post_estimated": build.shrine.post, "final": build.final},
    "talents": {"pre_planned": build.pre_talents, "post_planned": build.post_talents, "oath_quest_planned": ["Lithe Step", "Soaring Storm", "Untouchable", "Float Like a Butterfly", "Reveal"], "guaranteed_rolls": False},
    "mantras": {"structured": [{"name": n, "target_level": mantra_levels[n], "gems": build.mantra_modifiers.get(n, [])} for n in build.mantras], "oath_quest_planned": ["Palm Strike", "Decimate"], "slots": {"combat": {"used": 5, "capacity": 6}, "mobility": {"used": 1, "capacity": 1}, "support": {"used": 1, "capacity": 1}, "wildcard": {"used": 0, "capacity": 1}}, "optional_regular_modifiers": {"Shadow Assault": {"Perfect Lens": 1}, "Shadow Eruption": {"Cloudstone": 1}}},
    "equipment": {"slots": equipment_slots, "armor_enchants_planned": {"Head": "Drowned", "Arms": "Entanglement", "Legs": "Multiplicity"}, "quality_targets": {s: 3 if s in ("Head", "Arms", "Legs") else 2 for s in equipment_slots}, "actual_rolls_known": False},
    "supplement": str(guide_path),
    "warnings": build.warnings,
    "supersedes": [str(root / "builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26.json"), str(root / "builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26-2.json")],
    "description_for_builder": "Planejamento teórico Chime 1v1; UNVERIFIED, sem testes de combate. 330 pontos efetivos; 315 manuais +10 Shadowcast inicial +5 Khan. Shrine P10 estimado e 10 Knowledge; não confirmar quests inexistentes. 14 cartas pré/36 pós; conferir prévia, Unbound, cartas e três vitórias de Bladeharper. RA final 11,6%; Ghost ~1s; Dark Rift não soma janelas independentes. 5 Combat/1 Mobility/1 Support, dois Mantras do Oath incluídos no complemento. Enchants distintos: Drowned/Entanglement/Multiplicity. Equipamentos e pips são metas, não drops garantidos. Base s1-2ad133d0b7c3ff862779; revisões e referências completas no guia. Privado somente; publicação não autorizada."
}
write(root / "reports/chime-2026-11-26-transferencia.json", manifest)
write(root / "reports/chime-2026-11-26-evidencias.json", {"selected_build": saved["json"], "entities": evidence, "additional_sources": extra_sources, "external_research": ["https://www.reddit.com/r/deepwoken/comments/1xn16uu/chime_questions/", "https://www.youtube.com/watch?v=JitgvAVGitA", "https://deepwoken.co/wiki/equipment/Dark%20Pearls"], "license": "CC BY-SA 3.0; original authors in page histories"})
write(root / "reports/chime-2026-11-26-indice.json", {"guide": str(guide_path), **saved, "transfer_manifest": str(root / "reports/chime-2026-11-26-transferencia.json"), "builder_saved_url": None, "builder_status": "BLOCKED_PRIVACY"})
assert "<!--" not in guide
assert validation["state"] == "UNVERIFIED"
assert not any(c["status"] == "FAIL" for c in validation["checks"])
print(json.dumps({"guide": str(guide_path), "entities": len(evidence), "sources": len(sources), "validation": validation["state"]}, ensure_ascii=False))
