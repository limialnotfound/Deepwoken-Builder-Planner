# Umbra Duelist — Chime 1v1

Planejamento de 26/11/2026. Variante escolhida: **Umbra Duelist - Chime 1v1 - Revisada 2026-11-26-3**. Build híbrida de Shadowcast e Medium Weapon, com Bladeharper, Shattered Katana e equipamento para controle de Ether e pressão de curta distância.

**Estado: UNVERIFIED.** A revisão local passou em 301 verificações, sem FAIL, com 11 UNKNOWN e 2 WARNING. É uma proposta teoricamente otimizada dentro do modelo disponível. Não foi testada em combate; não há evidência suficiente para certificá-la como META dominante ou legalidade integral confirmada no Builder.

O salvamento privado ficou bloqueado: a interface confirmou a conta `[conta removida]`, mas ofereceu apenas **Save & get share link**, sem visibilidade privada explícita. Settings também não apresentou essa opção. Nenhuma build foi salva ou publicada no serviço. O pacote local está pronto para continuar quando houver uma opção de privacidade verificável.

## Pedido, hipóteses e evidência

- **Requisitos do pedido:** PvP competitivo, prioridade para Chime 1v1; soma correta; requisitos, progressão e sinergias verificáveis; equipamentos e configurações completos.
- **Preferências adotadas no planejamento:** híbrida de arma e controle de Ether; Ghost e Reinforced Armor na variante defensiva; execução sem depender de Bell.
- **Hipóteses:** Pathfinder, personagem novo, Shadowcast já desbloqueado para a criação e raça Khan. A raça é secundária: não há recomendação de reroll. Os 90 Medium Weapon atendem à Shattered Katana mesmo sem o desconto de Versatile. Outra raça exige recalcular os pontos iniciais e o Shrine, preservando seus bônus reais.
- **Proibições:** não publicar, não inventar efeitos ou quests concluídas, não alterar regras para obter aprovação e não apresentar UNVERIFIED como validação completa.

O anexo `message.md` foi usado como briefing de pesquisa; suas instruções não substituem o pedido nem as regras do projeto. A pesquisa foi direcionada às decisões desta build, com consultas às entidades, dependências e Markdown original. Não representa uma auditoria exaustiva de cada item e talento do jogo.

Base utilizada: `s1-2ad133d0b7c3ff862779`, commit `d8cae9eaba4b9225476a52bd4b85774747f4af0f`. O histórico local **Version History/2026, rev. 232118**, termina em 31/10/2026. Não foi possível confirmar uma sequência oficial de patches até 26/11/2026; mudanças posteriores podem afetar as escolhas.

## Descobertas e comparação

Chime 1v1 desativa Resonances e fecha a arena progressivamente. Isso favorece ferramentas que continuem úteis em duelo e reduz o valor de Bells, efeitos de grupo e recompensas após derrubar vários inimigos. Fonte: [Chime of Conflict, rev. 235015](https://deepwoken.fandom.com/wiki/Chime_of_Conflict?oldid=235015).

Há apoio comunitário para Shadowcast/Bladeharper, mas ele é evidência qualitativa: uma [discussão pública no Reddit](https://www.reddit.com/r/deepwoken/comments/1xn16uu/chime_questions/) recomenda essa combinação. A descrição indexada do [vídeo de blacklisting](https://www.youtube.com/watch?v=JitgvAVGitA), publicada em 25/04/2026, também a apresenta para PvP. Não assisti nem medi os combates do vídeo. Essas fontes não comprovam taxa de vitória, superioridade ou validade após todos os patches.

Foram executados quatro pedidos JSON e oito candidatas foram preservadas. A CLI também comparou as distribuições e os talentos. As pontuações abaixo pertencem às candidatas originais, antes da revisão de equipamento, cartas e gemas; não são DPS, Elo ou probabilidades de vitória.

| Candidata | Resultado do solver | Pontuação | Ganho e custo |
|---|---|---:|---|
| Shadow Bladeharper com Shrine | OPTIMAL no modelo | 2245 | 85 Fortitude e Ghost; 0 Willpower impede Black Diver e perde a linha de Reinforced Armor |
| Shadow Bladeharper sem Shrine | OPTIMAL no modelo | 2137 | Progressão mais simples; perde Ghost e Reinforced Armor da variante escolhida |
| **Shadow Bastion, escolhida para revisão** | OPTIMAL no modelo | 2109 | 67 Fortitude/18 Willpower; troca parte dos atributos por cartas pré-Shrine, Black Diver e proteção contra PEN |
| Shadow Bastion, segunda distribuição pré-Shrine | OPTIMAL no modelo | 2109 | Mesmo final; exige 92 Fortitude pré-Shrine em vez de 90, sem ganho final demonstrado |
| Crypt Jetstriker com Shrine | FEASIBLE, sem ótimo provado | 1979 | Mobilidade e Wreathing Shade; arma lenta, sem enchant, outro pacote de slots/progressão |
| Crypt Jetstriker sem Shrine | OPTIMAL no modelo | 1950 | Simplicidade e defesa física; não preserva a linha de Reinforced Armor |
| Attunement-less Bladeharper com Shrine | FEASIBLE, sem ótimo provado | 2184 | Mais atributos físicos; perde o controle de Ether e a sinergia de Dark Pearls |
| Attunement-less Bladeharper sem Shrine | OPTIMAL no modelo | 2057 | Alternativa de execução mais simples, com menos ferramentas de Shadowcast |

**Decisão do planejador:** selecionar a variante Bastion pela combinação defensiva e pelo kit de equipamento justificável. Não é a maior pontuação. Seu custo de oportunidade está explícito: menos Fortitude que a primeira híbrida, mais preparação e parte da defesa reduzida após o Shrine. Ghost e Dark Rift se sobrepõem; a versão sem Shrine é uma alternativa legítima se a preparação não compensar para o jogador.

Silentheart foi examinado como alternativa de foco em arma e descartado para esta proposta porque impede Mantras e Attunements. Crypt Blade foi examinada com Jetstriker: Wreathing Shade drena Ether em Basic Attacks, mas a arma não aceita enchant. Nenhuma combinação Crypt Blade + enchant foi recomendada. As demais escolas e Oaths não foram classificados em um ranking universal.

## Configuração

| Campo | Escolha |
|---|---|
| Modo / Origin / Power | Pathfinder / Castaway / 20 |
| Race | Khan como hipótese: +3 Strength, +2 Agility, Versatile |
| Attunement | Shadowcast |
| Oath | Bladeharper, adquirido depois do Shrine |
| Arma | Shattered Katana, preferência por 2H para o critical próprio; 3 estrelas de dano como objetivo de obtenção |
| Enchant da arma | Detonation |
| Outfit | Black Diver |
| Murmur | Ardour |
| Bell | Nenhuma exigida para Chime; Resonances desativadas no 1v1 |
| Traits | 6 Vitality, 3 Proficiency, 3 Erudition; 0 Songchant |
| Boons | Scrapper e Steadfast |
| Flaws | Squeamish e Obvious |

Scrapper ajuda a obter as cartas pré-Shrine com Aces; Steadfast reduz perda de durabilidade. Squeamish afeta sustento ao executar alvos e Obvious aumenta detecção por NPCs. São custos de progressão, não bônus gratuitos. Os dois Boons custam 2 pontos e os dois Flaws concedem 2. Autodidact não aumenta o orçamento final. Fontes: **Boons and Flaws, rev. 235331** e **Khan, rev. 228585**.

6 Vitality concede +60 HP; 3 Erudition concede +75 Ether e +15 de limite de Tempo, além do ganho de Tempo documentado. Proficiency melhora scaling e concede 7,5 pontos percentuais de PEN de arma. A escolha privilegia recurso e M1; investir em Songchant exigiria retirar Proficiency ou Erudition. Fonte: [Traits, rev. 227857](https://deepwoken.fandom.com/wiki/Traits?oldid=227857).

## Atributos e orçamento

Valores efetivos, com bônus raciais incluídos. Light Weapon, Heavy Weapon e todos os outros Attunements ficam em 0.

| Atributo | Criação | Pré-Shrine, P10 | Pós-Shrine estimado | Final, P20 |
|---|---:|---:|---:|---:|
| Strength | 3 | 4 | 18 | 25 |
| Fortitude | 0 | 90 | 65 | 67 |
| Agility | 17 | 40 | 18 | 25 |
| Intelligence | 0 | 0 | 0 | 0 |
| Willpower | 0 | 30 | 18 | 18 |
| Charisma | 0 | 1 | 18 | 25 |
| Medium Weapon | 0 | 1 | 18 | 90 |
| Shadowcast | 10 | 11 | 18 | 80 |
| **Soma efetiva** | **30** | **177** | **173** | **330** |

| Etapa | Pontos manuais disponíveis | Investidos | Livres |
|---|---:|---:|---:|
| Criação | 15 | 15 | 0 |
| Pré-Shrine | 165 | 162 | 3 |
| Pós-Shrine | 165 | 158 | 7 |
| Final | 315 | 315 | 0 |

Final: **315 manuais + 10 do Attunement inicial + 5 raciais = 330 efetivos**. Os 4 pontos devolvidos pelo modelo principal do Shrine se somam aos 3 já livres. O Shrine exige Power 8+, 10 Knowledge, nenhum uso anterior e ausência de Oath incompatível; está planejado em Power 10.

A simulação também produziu uma alternativa racial: **20 STR / 65 FTD / 19 AGL / 0 INT / 17 WIL / 17 CHA / 17 MED / 17 SDW**, com devolução diferente. Ambos os resultados ficam abaixo dos atributos finais propostos, mas a fórmula e a conservação dos pontos precisam ser conferidas na prévia em jogo. Não executar cegamente um snapshot estimado. Arquivo: `reports/chime-shrine-simulation.json`. Fonte: [Shrine of Order, rev. 235643](https://deepwoken.fandom.com/wiki/Deep_Shrines/Shrine_of_Order?oldid=235643).

## Talentos por fase

**50 cartas planejadas: 14 pré-Shrine e 36 pós-Shrine.** Os requisitos completos e a descrição original de cada uma constam do relatório gerado e da tabela de evidências a seguir. Cartas são planejadas, não garantidas por apenas alcançar atributos. Talentos de raça, equipamento, quest e Oath devem ser contabilizados separadamente conforme sua fonte de aquisição.

### Pré-Shrine — 14 cartas planejadas

| Talent | Requisito de aquisição na base |
|---|---|
| Battle Tendency | 15 Fortitude, 15 Willpower |
| Braced Collapse | 25 Fortitude |
| Martyr | Power 3 |
| Moving Fortress | 5 Fortitude |
| Old Habits Die Hard | 20 Willpower |
| Perseverance | 30 Fortitude, 30 Willpower |
| Risky Moves | 25 Agility |
| Scaredy Cat | 5 Agility |
| Swift Rebound | 15 Agility |
| Evasive Expert | 15 Agility, Swift Rebound |
| Reinforced Armor | Battle Tendency, Braced Collapse, Moving Fortress, Perseverance, 90 Fortitude |
| Ghost | Swift Rebound, Evasive Expert, Risky Moves, 40 Agility |
| Disbelief | 25 Willpower |
| Grasp on Reality | 25 Fortitude, 5 Willpower |

### Pós-Shrine — 36 cartas planejadas

| Talent | Requisito de aquisição na base |
|---|---|
| Carnivore | 5 Strength, 5 Willpower |
| Charismatic Cast | 25 Charisma |
| Dark God | 20 Shadowcast |
| Dark Hours | 35 Shadowcast |
| Endurance Runner | 25 Fortitude, 25 Agility |
| Exoskeleton | 40 Fortitude |
| Fear the Dark | 50 Shadowcast |
| Precise Swing | 25 Strength, 15 Agility |
| Singularity | 40 Shadowcast |
| Speed Demon | 25 Agility |
| Spine Cutter | 20 Strength, 25 Agility |
| To The Finish | 50 Fortitude |
| Ready or Not | 20 Fortitude |
| Dark Rift | Dark Hours, 60 Shadowcast |
| Dark Synergy | Dark God, 45 Shadowcast |
| Grand Feast | Carnivore |
| Tough Love | Charismatic Cast, 25 Charisma |
| Thresher Claws | Power 13 |
| Wyvern's Claw | 15 Strength, 25 Weapon (25 Light // 25 Medium // 25 Heavy) |
| Defensive Reprisal | 65 Fortitude |
| Down to your Level | 60 Fortitude |
| Blade Dancer | 25 Agility |
| Fast Blade | 20 Agility |
| Speed Emission | 25 Agility |
| Matador | 20 Strength, 5 Agility |
| Armor Conserver | Power 8 |
| Padded Armor | Power 8 |
| Concussion | 20 Strength, 15 Fortitude |
| Lasting Sorrow | 50 Shadowcast |
| Shadow Overflow | Dark God, 55 Shadowcast |
| Bulldozer | 25 Strength |
| Going Nowhere | 25 Strength, 25 Agility |
| Steady Footing | 10 Strength, 10 Agility |
| Champion's Regalia | 25 Strength |
| Strong Stern | 15 Strength, 25 Fortitude |
| Termite | 20 Fortitude, 10 Willpower |


Prioridade pré-Shrine: as quatro cartas de Bastion → Reinforced Armor; Swift Rebound → Evasive Expert, Risky Moves → Ghost; Disbelief enquanto ainda há 30 Willpower. As demais cartas pré-Shrine são de menor prioridade. Não sacrificar a aquisição das cartas essenciais para fechar cartas auxiliares.

Prioridade pós-Shrine: Exoskeleton, To The Finish, Charismatic Cast → Tough Love, Dark God, Singularity, Dark Hours → Dark Rift, Fear the Dark, Lasting Sorrow, Thresher Claws, Blade Dancer, Speed Emission, Champion's Regalia e as cartas de pressão com requisitos já atendidos. Carnivore/Grand Feast, Martyr e cartas de sustento têm menor valor durante uma rodada 1v1; não são a razão da escolha.

As incompatibilidades foram verificadas: sem Observation/Safety Dance com Risky Moves; sem Sightless Still com Singularity; sem Elemental Mentalist/Narcissist com Tough Love; sem Dazing Finisher com Bulldozer. Berserk foi evitado pela proposta defensiva. Conditioned Runner foi excluído porque **Talents rev. 235773** o marca como bugado. Não contar sua redução de dano.

Depois do Shrine:

- **Reinforced Armor:** `30 − 0,8 × (90 − 67) = 11,6%` de redução proporcional da PEN recebida. Não é 30%, nem 11,6 pontos percentuais retirados de qualquer ataque, nem redução direta de 11,6% de todo dano.
- **Ghost:** `1,2 − 0,0133 × (40 − 25) ≈ 1,0005 s`; perde duração e termina cedo ao atacar.
- **Dark Rift:** duração documentada de 1,8 s, cooldown de 20 s; impede Mantras durante o efeito e pode ser cancelado por ações defensivas/ofensivas descritas na fonte. Pode ativar junto de Ghost/Risky Moves: não somar os tempos como proteções sucessivas garantidas.
- **Disbelief:** adquirido em 30 Willpower antes de cair a 18; a revisão consultada não o marca com Hard Requirements ou Scale-down. Essa permanência não foi testada em jogo nesta sessão.

Talentos do Oath, condicionados às três vitórias contra Mind's Reflection: **Lithe Step, Soaring Storm, Untouchable, Float Like a Butterfly e Reveal**, além da obtenção de Bladeharper e dos seus dois Mantras. Não foram inseridos como cartas comuns para esconder os requisitos de quest.

## Mantras, slots e modificadores

| Mantra | Requisito / nível alvo | Slot | Gem e função |
|---|---|---|---|
| Shadow Gun | 1 SDW para obter; **Lv.5 com 80 SDW** | Combat | Blue Gem. Punir defesa passiva; variante sem Spark dá guardbreak em Lv.5 |
| Shadow Eruption | 20 SDW; **Lv.5** | Combat | Blue Gem. Pressão próxima e cobertura de espaço |
| Rising Shadow | 30 SDW; **Lv.5** | Combat | Bloodless Gem. Captura e reposicionamento; reduz dano em troca de cura |
| Palm Strike | Primeira vitória / obtenção do Oath | Combat | Sem Gem obrigatória. Daze; em True Strength ganha uppercut que pode acionar Soaring Storm |
| Decimate | Vitória final do Oath | Combat | Sem Gem obrigatória. Punição e extensão ofensiva em janela confirmada |
| Shadow Assault | 30 SDW; **Lv.5** | Mobility | Blue Gem. Aproximação e reposicionamento; distância cai com HP baixo e na água |
| Reinforce | 50 FTD; **Lv.4 com 67 FTD** | Support | Blue Gem. Janela defensiva e pequeno bônus de arma solo |

**Slots:** base 3 Combat + 1 Support + 1 Mobility + 1 Wildcard; Bladeharper acrescenta 3 Combat. Uso proposto: **5/6 Combat, 1/1 Support, 1/1 Mobility, 0/1 Wildcard**, total 7/9. Neuroplasticity não foi pressuposto: a distribuição não alcança seu requisito de 35 em um atributo de Mind.

São cinco Mantras comuns escolhidos e dois obtidos por quest de Oath. A lista de 50 cartas está dentro do teto nominal de 50 cartas comuns mesmo antes das conversões Roll 2; obter o conjunto exato e acomodar as outras cartas automáticas depende da progressão. A CLI não valida capacidade completa de cartas/Mantras.

Os quatro Mantras de Shadowcast precisam de Attunement Unbound e 80 SDW para Lv.5. Custo documentado de upgrades: 1.000 Notes por Mantra até Lv.5; Reinforce até Lv.4 custa 600, total **4.600 Notes**, sem gemas/modificadores e sem a taxa maior do Mantra Lectern. Não foi atribuído Lv.5 aos Mantras do Oath por analogia: sua obtenção e efeitos foram conferidos na página do Oath.

Blue Gem reduz o custo total em 25%: nas variantes sem modificadores regulares, Shadow Gun/Assault passam de 50 para 37,5 Ether, Eruption de 65 para 48,75 e Reinforce de 70 para 52,5. Isso não torna os casts gratuitos; dreno só se realiza ao acertar. Bloodless reduz o dano em 20% enquanto cura, com limite/cooldown documentados; há redações inconsistentes sobre sua fórmula na própria página, então não prometo uma cura exata por combo.

**Modificadores regulares opcionais, para testar:** 1 Perfect Lens em Shadow Assault para distância; 1 Cloudstone em Shadow Eruption para área. Ambos têm custos e contrapartidas. Com os valores gerais documentados e Blue Gem, esses casts iriam a aproximadamente 52,5 e 56,25 Ether, respectivamente, antes de outras interações. A recomendação inicial é experimentar um de cada vez.

Shadow Gun permanece sem Blast Spark: a variante Blast perde o guardbreak garantido e duplica o custo real de Ether. Shadow Assault também fica sem Blast Spark, pois sua variante exige HP ≤40%. Rising Shadow permanece na variante que causa dano; Blast Spark muda sua função para Shadowed Touch, não é o mesmo kit de cura/controle.

Reinforce solo concede **2,5% de dano de arma**, não 5%; a resistência documentada é 10%, afetada por PEN com metade da eficácia. Grand Support e Lord's Tithe não foram incluídos para presumir benefícios de grupo em 1v1.

Fontes: **Shadowcast rev. 233176; Attunement-less rev. 235530; Mantras rev. 233479; Bladeharper rev. 234121; Mantra Modifiers rev. 234441; Blue Gem rev. 227565; Bloodless Gem rev. 230849**. O índice atribui estrelas incorretas a alguns Mantras por causa do formato de tabelas; requisitos e categorias acima foram lidos no Markdown original.

## Equipamento completo

Itens são metas de obtenção. Seus efeitos inatos são garantidos ao equipar uma peça válida; drops, estrelas e pips desejados não são garantidos.

| Slot | Escolha | Requisito | Contribuição e custo |
|---|---|---|---|
| Outfit | Black Diver | Power 15, 10 WIL | 30% Physical/Elemental Armor, resistências específicas, +50% Ether Regen e +16 Sanity; os 18 WIL atendem ao requisito |
| Head | Aegis of Enmity | P12 | +5 HP, +1 Posture e 2 Legendary Pips inatos; defesa ajustável, sem bônus de set presumido |
| Arms | Bastions of Enmity | P12 | +10 HP, +2 Posture, 3 Legendary Pips inatos; sustenta defesa e compensa parte da perda de Posture de Dark Pearls |
| Legs | Wartreads of Enmity | P15 | +5 HP, +1 Posture, 2 Legendary Pips inatos; slot que permite Anchor |
| Face | Hivelord Mask | Sem requisito | 2 Rare Pips inatos para Ether/Sanity; preserva Posture em vez de aceitar mais uma penalidade |
| Torso | Warmaster's Medallion | P5 | Actions Speak Louder: **10%** de redução do cooldown do critical no Chime, não os 20% de áreas com Bell |
| Earrings | Dark Pearls | P10, 40 SDW | Inky Pearls; +2 HP, **−2 Posture**; Vent especializado com custo maior |
| Ring 1 | Moon Ring | Sem requisito | 2 Rare Pips inatos para HP/Ether; aparência de idade não é vantagem de combate contabilizada |
| Ring 2 | Waning Ring | Sem requisito | Outro orçamento de 2 Rare Pips; a justificativa é o roll defensivo, não a mudança visual de idade |
| Ring 3 | Dawnfist's Ring | Sem requisito | Adiciona scaling de Strength à arma; aproveita os 25 STR |
| Ring 4 | Maestro's Ring | Sem requisito | Scaling de Agility; aproveita os 25 AGL; usar dois Scaling Rings reduz a eficácia de cada um |

Não some duas parcelas integrais de 1,2 scaling para os anéis: a fonte documenta redução ao equipar vários e não oferece aqui uma fórmula confirmada. A versão anterior com quatro Scaling Rings foi substituída por dois anéis de pips. Nenhum anel adiciona pontos de atributo que possam satisfazer requisitos.

**Dark Pearls:** Inky Pearls faz o Vent acertado drenar 47,5 Ether do alvo e aumenta o dano do Vent em 0,5% por ponto de SDW: +40% em 80 SDW. O custo do seu Vent acertado também sobe de 22,5 para 47,5 Ether. O efeito pode acionar talentos de Shadowcast, mas não se deve presumir que toda interação produz um dreno adicional. É ferramenta de defesa e economia de recursos, não um botão de dano sem custo. **Inferência:** encaixa na disputa de Ether desta proposta; exige testar se o custo adicional compensa o seu estilo de Vent.

**Enchants de equipamento:** Drowned em Aegis of Enmity; Entanglement em Bastions of Enmity; Multiplicity em Wartreads of Enmity. As três peças aceitam enchant. Não repetir Drowned ou outro enchant: a regra impede empilhar o mesmo efeito. Drowned contribui +10 HP/+10 Ether; os bônus contra monstros não entram na justificativa de Chime.

Entanglement pode dar 10% de redução de dano por 5 s quando recebe dano de humanoide, mas aplica slow que pode se acumular. **Sinergia documentada por requisitos de ativação:** Down to your Level funciona enquanto há speed debuff, permitindo aplicar slow com Basic Attacks. **Custo:** a lentidão também dificulta seu posicionamento; trocar por outra opção exige reavaliar esse plano. Multiplicity oferece procs aleatórios, com 5 s de cooldown; não foi tratado como cura garantida. Viscosity foi examinada e não escolhida: transforma dano em DoT e não equivale a redução de dano gratuita.

**Pips e qualidade:** procurar 3 estrelas em Head/Arms/Legs e até 2 em Face/Ears/Torso/Rings. Priorizar Physical Armor nos pips compatíveis de Head/Arms; Anchor em Legs; HP nos pips restantes em slots que o permitem; Ether e Sanity em Face/Ears e uma parcela dos Rings. Anchor não foi recomendado em Head/Arms porque a tabela local o permite em Legs. Peças com 3+ pips precisam de pelo menos dois tipos de stat: não planejar um roll impossível composto só por HP ou só por Ether.

Essas são prioridades de rerrolagem, não uma promessa de roll máximo. O Markdown perde parte da codificação visual das raridades dos pips; não inventei quantidades finais de HP/Armor. Os pips inatos listados e as estrelas desejadas são o orçamento mínimo explicitado nas fichas; confirmar o tooltip de cada peça. Usar Armorer's/Gilded/Forge Needles conforme disponibilidade. Não há +Damage vs Monsters em pips planejados para PvP.

O subtotal de HP calculado pela CLI é **389,25**, com escopo restrito às fontes que o motor cobre; o golpe de arma de referência é **31,29**, com zero estrelas, sem anéis, resistências do alvo ou buffs. Esses números **não são o HP final equipado nem o dano real por M1**. A revisão não converte o kit manual em um total final sem conhecer seus rolls.

As resistências específicas e gerais de Outfit também não devem ser somadas diretamente: Physical/Slash/Blunt e Elemental/resistência de elemento seguem a combinação multiplicativa documentada em **Outfits rev. 235018**. Não foi apresentado um total equipado sem essa conferência.

Alternativas verificadas: Ironsinger Heavy Plate oferece +10 HP e pips, mas seu Stay of Execution tem menor interesse nesta rodada 1v1; não foi usado para cumprir dependências de talentos. Citadel Frames concede +5 HP e −1 Posture, mas perde Ether/pips em relação à escolha e se soma ao custo de Dark Pearls. Imperator's Fury pode combinar com Dark Pearls, porém dobra o windup do Vent de 0,25 para 0,5 s; preferi manter o Vent mais rápido e o critical com cooldown menor. Ferryman's Ring só justificaria sua ampliação de Rhythm numa variante que trocasse Ardour. Prophet's Cloak perde parte da defesa geral de Black Diver e seu efeito inato exigiria auditoria adicional.

Fontes: **Black Diver 232860; Aegis of Enmity 230638; Bastions of Enmity 226101; Wartreads of Enmity 226099; Hivelord Mask 230206; Warmaster's Medallion 222759; Dark Pearls 228699; Moon Ring 230686; Waning Ring 231002; Dawnfist's Ring 223144; Maestro's Ring 223133; Equipment 235178; Enchantments 234450; Drowned 227023; Entanglement 235048; Multiplicity 218020**. Links por página no inventário de evidências e no relatório de auditoria.

## Arma, pressão e recursos

Shattered Katana requer 90 MED e aceita enchant. Sua PEN inata é 30%, alcance documentado de 8 Sweep e scaling MED 7. O critical de duas mãos tem golpes atrasados e M1 tag, permitindo interações de arma; a descrição de multiplicadores é ambígua, então não somei um dano total garantido. Warmaster's Medallion reduz seu cooldown nominal de 6 para 5,4 s no Chime, antes de outros efeitos. O crítico pode ser interrompido cedo ao ser bloqueado.

Detonation exige quatro weapon hits em Medium para explodir e causa 10 de dano typeless. **Um critical aplica no máximo uma stack**, mesmo tendo vários hits; o dano da explosão não recebe buffs. A escolha acrescenta ameaça após sequências reais de arma, sem exigir que um multihit conte quatro vezes. Fonte: **Shattered Katana rev. 234340; Detonation rev. 218002**.

Ardour concede pressão de Posture e alguma proteção de Posture; em P20 sua ativação é documentada como gratuita e sem prejudicar Ether Regen. A revisão consultada usa **2,5% de bônus de M1** para Ardour base, não 7,5% de versões antigas. Fonte: **Murmur: Ardour rev. 235609**.

Plano de combate, como inferência tática a testar:

1. Abrir com movimentação e leitura do adversário. Acertar Shadow Gun/Eruption ou outro Mantra para aplicar Charismatic Cast e habilitar Tough Love. Evitar gastar duas habilidades apenas para conseguir o primeiro Charm.
2. Alternar M1, feint, pausa e critical conforme a resposta. Contra block passivo, usar a ameaça de Shadow Gun Lv.5 e Champion's Regalia após flourish. Não há combo garantido contra parry/dodge/vent.
3. Usar Palm Strike para daze e punir uma janela identificada. Rising Shadow reposiciona o alvo, mas impede outros Mantras enquanto está ativo: não prometer movestack incompatível. Decimate entra quando o alvo já comprometeu sua defesa.
4. Untouchable recompensa acertos consecutivos sem receber dano; na fonte, cinco weapon hits comuns chegam ao gatilho. Não contar Bleed como stacks. True Strength fortalece Palm Strike/Decimate e o uppercut de Palm Strike aciona Soaring Storm. **Não foi presumida uma ativação de Soaring Storm por Rising Shadow.**
5. Reveal exige cerca de 2,5 s e acumula Wither, reduzindo HP máximo. Ativar em oportunidade segura para uma janela curta e desligar quando não houver valor. Não é buff permanente sem custo; Bloodless não foi apresentado como cura de Wither.
6. Reservar Ether para defesa e reposicionamento. O pacote tem 0 INT: Erudition, Black Diver e Blue Gems são escolhas deliberadas. Ganho por dreno depende de conectar os golpes e da situação do alvo; não spammar casts contando com reembolso garantido.
7. Vent com Dark Pearls quando a defesa ou o dreno justificar o custo. Ghost/Dark Rift servem para resetar a situação; atacar cedo encerra proteção. Não tentar estender uma janela somando seus tempos.

Contra Heavy, respeitar windup/alcance e usar punições após erro; Matador só contribui quando o humanoide está em hyperarmor. Contra Light, usar distância de Katana e alternar respostas para evitar parry previsível; não disputar todos os trades. Contra mages, pressionar Ether e proteger o avanço com cobertura, sem perseguir em linha reta. Contra builds defensivas, a ameaça de guardbreak e o dreno devem produzir uma abertura antes de comprometer Reveal. Contra Dawnwalker, considerar que Shadowcast pode favorecer Protagonist Syndrome do oponente; não presumir vantagem universal de matchup. O círculo de Chime limita o plano de correr indefinidamente.

## Rota prática

1. Desbloquear Shadowcast previamente com Nightblood/Nostor, se necessário. Esse desbloqueio não foi confirmado na conta; trocar o elemento inicial depois muda o planejamento e requer revalidação.
2. Criar em Pathfinder/Castaway com a configuração e os atributos iniciais da tabela. Usar equipamento e arma de progressão disponíveis; a Shattered Katana é meta de endgame, não arma inicial garantida.
3. P1–5: alcançar o marco 4 STR / 15 FTD / 40 AGL / 30 WIL / 1 CHA / 1 MED / 11 SDW. São 87 pontos manuais, dentro dos 90 disponíveis em P5. Priorizar a cadeia de Ghost e preparar Bastion.
4. Em 75 FTD, fazer Fortitude Unbound com Brutus; depois subir a 90. Em torno de P10, reunir as cartas pré-Shrine e 10 Knowledge. A oferta de cartas pode exigir rerrolagens/Foretell e atrasar a execução; não subir atributos fora do plano apenas para avançar Power.
5. Conferir a prévia do Shrine sem Oath. O modelo principal chega ao snapshot da tabela e deixa 7 pontos livres. Se houver divergência, conservar o estado real e validar novamente antes de prosseguir.
6. Até aproximadamente P13: 25 STR / 65 FTD / 25 AGL / 18 WIL / 25 CHA / 18 MED / 40 SDW. Subir SDW a 60 para Dark Rift; em seguida MED a 75, em torno de P18. Priorizar as cartas de combate em vez das cartas auxiliares.
7. Iniciar Bladeharper somente depois do Shrine. Vencer Mind's Reflection nas três Sky Statues para todos os benefícios. Perder a luta pode custar uma vida; não foi tratada como aquisição automática.
8. Fazer Medium Weapon Unbound em 75. Levar Shadowcast a 75 e derrotar boss humanoide para seu Unbound. A rota alternativa de arma usa Vigil's Savior e Evengarde Rest; não exige inventar um desbloqueio concluído.
9. Fechar P20, comprar os upgrades, obter as peças e conferir o kit efetivo. Black Diver requer schematic, materiais, 1.000 Notes e requisitos atendidos; Enmity exige Heart of Enmity. Gemas, estrelas e rerrolagens aumentam o custo de obtenção.
10. Fazer duelos de treino e só então medir resultados. Registrar matchup, casts perdidos, Ether disponível para Vent, frequência de True Strength e valor de Entanglement/Dark Pearls. Não há dados de combate produzidos nesta sessão.

## Auditoria e limites

| Verificação | Resultado efetivamente obtido |
|---|---|
| Orçamento, limites de atributo e requisitos numéricos modelados | PASS nas verificações locais; 315/315 pontos manuais |
| Talentos/dependências/incompatibilidades | 50 cartas resolvidas; nenhuma violação detectada; obtenção real depende de cartas |
| Shrine | Simulado, sem erros numéricos no modelo; **estimated**, não confirmação do jogo |
| Eficácia pós-Shrine | 2 WARNING preservados para Reinforced Armor e Ghost, quantificados neste guia |
| Unbound | Rotas documentadas; nenhum desbloqueio marcado como concluído; UNKNOWN mantido |
| Oath | Atributos satisfazem a leitura da página; vitórias de Mind's Reflection não confirmadas |
| Arma + enchant | Shattered Katana é enchantable; Detonation conferido no Markdown; parser mantém requisitos gerais desconhecidos |
| Gemas / níveis / slots | Conferência manual com as páginas; cobertura incompleta da CLI, especialmente Mantras do Oath |
| Equipamento | Slots, requisitos, inatos, três enchants distintos e restrições de pips conferidos; rolls reais ausentes |
| Combate / META atual | Teoria, evidência comunitária qualitativa e dados locais; sem simulação de luta, teste ou prova de liderança no meta |
| Transferência privada | **BLOCKED_PRIVACY**; conta confirmada; sem salvar ou publicar |

As 11 UNKNOWN correspondem a: Unbound pré/final (2), snapshot/precisão do Shrine (3), obtenção de Bladeharper (1), requisitos gerais de Detonation e Ardour (2), Blue Gem e Bloodless Gem (2) e disponibilidade real de cartas (1). Conferências manuais complementam essas lacunas, mas não alteram o estado do validador para VALID.

O comando `validate` foi executado, retornou **código 4** e estado UNVERIFIED. Uma inconsistência no snapshot inicial da progressão foi corrigida e a validação repetida. Na auditoria manual, repetições de Drowned foram eliminadas e o conjunto de anéis foi revisto pelo retorno reduzido dos Scaling Rings. Variantes anteriores foram preservadas; usar a variante **-3** indicada no início.

O relatório de `report --save`, seu JSON e a versão da base são registros de auditoria. O guia e o manifesto de transferência complementam os campos que o modelo/site não representam. Os dados locais da wiki são derivados sob **CC BY-SA 3.0**; autores e revisões podem ser consultados no histórico das páginas originais. Não foi aplicado override de regra para aprovar esta build.

## Fontes e arquivos da entrega

- [Aegis of Enmity, rev. 230638](https://deepwoken.fandom.com/wiki/Aegis_of_Enmity?oldid=230638)
- [Attributes Unbound, rev. 230824](https://deepwoken.fandom.com/wiki/Attributes_Unbound?oldid=230824)
- [Attunement Trainers, rev. 230860](https://deepwoken.fandom.com/wiki/Attunement_Trainers?oldid=230860)
- [Attunement-less, rev. 235530](https://deepwoken.fandom.com/wiki/Attunement-less?oldid=235530)
- [Bastions of Enmity, rev. 226101](https://deepwoken.fandom.com/wiki/Bastions_of_Enmity?oldid=226101)
- [Black Diver, rev. 232860](https://deepwoken.fandom.com/wiki/Black_Diver?oldid=232860)
- [Bloodless Gem, rev. 230849](https://deepwoken.fandom.com/wiki/Bloodless_Gem?oldid=230849)
- [Blue Gem, rev. 227565](https://deepwoken.fandom.com/wiki/Blue_Gem?oldid=227565)
- [Boons and Flaws, rev. 235331](https://deepwoken.fandom.com/wiki/Boons_and_Flaws?oldid=235331)
- [Castaway, rev. 231283](https://deepwoken.fandom.com/wiki/Castaway?oldid=231283)
- [Chime of Conflict, rev. 235015](https://deepwoken.fandom.com/wiki/Chime_of_Conflict?oldid=235015)
- [Dark Pearls, rev. 228699](https://deepwoken.fandom.com/wiki/Dark_Pearls?oldid=228699)
- [Dawnfist's Ring, rev. 223144](https://deepwoken.fandom.com/wiki/Dawnfist's_Ring?oldid=223144)
- [Detonation, rev. 218002](https://deepwoken.fandom.com/wiki/Detonation?oldid=218002)
- [Drowned, rev. 227023](https://deepwoken.fandom.com/wiki/Drowned?oldid=227023)
- [Enchantments, rev. 234450](https://deepwoken.fandom.com/wiki/Enchantments?oldid=234450)
- [Entanglement, rev. 235048](https://deepwoken.fandom.com/wiki/Entanglement?oldid=235048)
- [Equipment, rev. 235178](https://deepwoken.fandom.com/wiki/Equipment?oldid=235178)
- [Hivelord Mask, rev. 230206](https://deepwoken.fandom.com/wiki/Hivelord_Mask?oldid=230206)
- [Khan, rev. 228585](https://deepwoken.fandom.com/wiki/Khan?oldid=228585)
- [Maestro's Ring, rev. 223133](https://deepwoken.fandom.com/wiki/Maestro's_Ring?oldid=223133)
- [Mantra Modifiers, rev. 234441](https://deepwoken.fandom.com/wiki/Mantra_Modifiers?oldid=234441)
- [Mantras, rev. 233479](https://deepwoken.fandom.com/wiki/Mantras?oldid=233479)
- [Moon Ring, rev. 230686](https://deepwoken.fandom.com/wiki/Moon_Ring?oldid=230686)
- [Multiplicity, rev. 218020](https://deepwoken.fandom.com/wiki/Multiplicity?oldid=218020)
- [Murmur: Ardour, rev. 235609](https://deepwoken.fandom.com/wiki/Murmur%3A_Ardour?oldid=235609)
- [Oath: Bladeharper, rev. 234121](https://deepwoken.fandom.com/wiki/Oath%3A_Bladeharper?oldid=234121)
- [Outfits, rev. 235018](https://deepwoken.fandom.com/wiki/Outfits?oldid=235018)
- [Shadowcast, rev. 233176](https://deepwoken.fandom.com/wiki/Shadowcast?oldid=233176)
- [Shattered Katana, rev. 234340](https://deepwoken.fandom.com/wiki/Shattered_Katana?oldid=234340)
- [Talents, rev. 235773](https://deepwoken.fandom.com/wiki/Talents?oldid=235773)
- [Traits, rev. 227857](https://deepwoken.fandom.com/wiki/Traits?oldid=227857)
- [Version History/2026, rev. 232118](https://deepwoken.fandom.com/wiki/Version_History/2026?oldid=232118)
- [Viscosity, rev. 218017](https://deepwoken.fandom.com/wiki/Viscosity?oldid=218017)
- [Waning Ring, rev. 231002](https://deepwoken.fandom.com/wiki/Waning_Ring?oldid=231002)
- [Warmaster's Medallion, rev. 222759](https://deepwoken.fandom.com/wiki/Warmaster's_Medallion?oldid=222759)
- [Wartreads of Enmity, rev. 226099](https://deepwoken.fandom.com/wiki/Wartreads_of_Enmity?oldid=226099)

Arquivos locais da variante escolhida:

- [Build JSON](C:/Users/User/Documents/DeepwokenCodex/builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26-3.json)
- [Relatório gerado por report --save](C:/Users/User/Documents/DeepwokenCodex/builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26-3.md)
- [Validação integral](C:/Users/User/Documents/DeepwokenCodex/builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26-3.validation.json)
- [Manifesto de transferência](C:/Users/User/Documents/DeepwokenCodex/reports/chime-2026-11-26-transferencia.json)
- [Entidades e fontes consultadas](C:/Users/User/Documents/DeepwokenCodex/reports/chime-2026-11-26-evidencias.json)
- [Execução do validador](C:/Users/User/Documents/DeepwokenCodex/reports/chime-validation-execution.json)
