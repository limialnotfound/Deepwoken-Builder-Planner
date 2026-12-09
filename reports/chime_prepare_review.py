"""Reproduz a revisão da candidata; não altera regras nem confirma quests."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / "reports/chime-reviewed-input.json"
b = json.loads(path.read_text(encoding="utf-8-sig"))
b["post_talents"] = ["Ready or Not" if t == "Conditioned Runner" else t for t in b["post_talents"]]
b["score"] = None
b["solver"] = "Revisão manual da candidata CP-SAT OPTIMAL (2109 antes da revisão)"
b["warnings"].append("Conditioned Runner foi excluído: Talents rev. 235773 o marca como bugado. Não contar sua redução de dano. Ready or Not é apenas proteção condicional de abertura.")
b["warnings"] = [w for w in b["warnings"] if not w.startswith("Enchantment de equipamento planejado:")]
b["warnings"].append("Enchants de equipamento planejados: Drowned em Head, Entanglement em Arms e Multiplicity em Legs. Não repetir o mesmo enchant. A CLI só representa o enchant da arma; ver auditoria manual no complemento.")
b["equipment"] = ["Aegis of Enmity", "Bastions of Enmity", "Wartreads of Enmity", "Hivelord Mask", "Warmaster's Medallion", "Dark Pearls", "Moon Ring", "Waning Ring", "Dawnfist's Ring", "Maestro's Ring"]
b["warnings"].append("Moon Ring e Waning Ring priorizam pips de HP/Ether. Dawnfist's Ring e Maestro's Ring sofrem redução de eficácia por usar dois Scaling Rings; não somar duas contribuições integrais de 1,2 scaling.")
b["warnings"] = list(dict.fromkeys(b["warnings"]))

def step(phase, action, attributes=None, entity=None):
    return dict(phase=phase, action=action, attributes=attributes, entity=entity)

p5 = {**b["shrine"]["pre"], "Fortitude": 15}
p13 = {**b["shrine"]["post"], "Strength": 25, "Agility": 25, "Charisma": 25, "Shadowcast": 40}
p18 = {**p13, "Shadowcast": 60, "Medium Weapon": 75}
b["progression"] = [
    step("initial", "Criação: Khan como hipótese, Pathfinder/Castaway, Shadowcast previamente desbloqueado. Os 15 pontos livres vão a Agility (17 efetivos).", b["initial"]),
    step("pre", "Até Power 5, mirar 40 Agility, 30 Willpower e 15 Fortitude. Colocar 1 ponto manual em Strength, Charisma, Medium Weapon e Shadowcast para elegibilidade no Shrine.", p5),
    step("pre", "Priorizar Swift Rebound → Evasive Expert, Risky Moves → Ghost. Obter os quatro pré-requisitos de Reinforced Armor conforme Fortitude sobe. Disbelief deve ser adquirido antes do Shrine."),
    step("pre", "Em 75 Fortitude, obter Fortitude Unbound com Brutus em Fort Merit; só então seguir a 90. Quest planejada, não confirmada."),
    step("pre", "Power 10 estimado: completar a tabela pré-Shrine e as 14 cartas planejadas. Usar Talent Deck/Favour/Foretell e rerrolagens quando disponíveis. Não usar o Shrine sem Reinforced Armor e Ghost.", b["shrine"]["pre"]),
]
b["progression"] += [step("pre", "Carta planejada antes do Shrine; oferta e aquisição dependem do jogo", entity=t) for t in b["pre_talents"]]
b["progression"] += [
    step("shrine", "Sem Oath, com 10 Knowledge e nenhum uso anterior, conferir a prévia e usar Shrine of Order em Power 10. Snapshot estimado; 3 pontos não gastos + 4 devolvidos = 7 livres no modelo principal.", b["shrine"]["post"]),
    step("post", "Até aproximadamente Power 13, completar 25 Strength/Agility/Charisma e 40 Shadowcast. Priorizar Charismatic Cast → Tough Love, Exoskeleton, To The Finish e Singularity.", p13),
    step("post", "Subir Shadowcast a 60 para Dark Hours → Dark Rift e Fear the Dark; então Medium Weapon a 75. Estágio possível por volta de Power 18.", p18),
    step("post", "Com 75 Medium Weapon e 25 Strength/Agility, usar uma arma que não seja Fists e vencer Mind's Reflection em uma Sky Statue. Completar outras duas vitórias para os talentos e Palm Strike/Decimate. Quest planejada, não confirmada.", entity="Bladeharper"),
    step("post", "Fazer Medium Weapon Unbound em 75 pelo Vigil's Savior/Evengarde Rest ou boss; com 75 Shadowcast, derrotar um boss humanoide para Shadowcast Unbound. Só ultrapassar os caps após concluir os desbloqueios."),
]
b["progression"] += [step("post", "Carta planejada quando cumprir requisitos e pré-requisitos; seguir a prioridade de duelo do complemento", entity=t) for t in b["post_talents"]]
b["progression"] += [
    step("final", "Power 20: completar 90 Medium Weapon, 80 Shadowcast e 67 Fortitude. Se a prévia do Shrine divergir, revalidar antes de investir pontos irrecuperáveis.", b["final"]),
    step("final", "Upgrade dos quatro Shadowcast Mantras a nível 5 com 80 Shadowcast; Reinforce a nível 4 com 67 Fortitude. Equipar o kit e conferir slots, gemas e estrelas. Nenhum teste de combate realizado."),
]
assert len(b["pre_talents"]) + len(b["post_talents"]) == 50
assert sum(b["final"].values()) == 330
path.write_text(json.dumps(b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Revisão preparada: 14 talentos pré-Shrine + 36 pós-Shrine; 330 pontos efetivos.")
