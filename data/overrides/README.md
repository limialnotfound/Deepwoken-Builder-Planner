# Correções locais

Cada arquivo JSON mapeia um ID de entidade a uma revisão da página e a um objeto `set` com os campos revisados. A importação valida os modelos, preserva o texto original e registra substituições aplicadas como `reviewed`. Se mudar a revisão de origem, a auditoria registra a correção em `stale_overrides` para revisão.

- `oath:silentheart` usa a soma de atributos de arma e a alternativa entre Charisma e Agility do infobox, além do encontro com Dreadstar da seção Obtainment.
- `origin:castaway` é uma opção padrão de Pathfinder conforme a abertura da página.
- `talent:chain-of-perfection` registra a condição de Echo por boss solo sem dano e associa o efeito a PvE.
- `weapon:messer` usa a primeira coluna da ficha combinada (10 Medium Weapon, 20 de dano, escala 5 e 6 de Posture Damage). Alloyed Messer tem uma entidade própria.
- `armor:black-diver` usa os requisitos de Power 15 e 10 Willpower do campo `stat_req`.
- `oath:oathless` usa a condição de obtenção confirmada pelo jogador. A seção Obtainment descreve a rota com os discípulos, o desbloqueio permanente e o mínimo de 10 minutos no personagem.

Consulte a seção e a revisão originais antes de alterar um requisito. Use IDs de entidade nas dependências e incompatibilidades e nomes completos nos atributos.
