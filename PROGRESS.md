# Progresso

## Retorno à entrega local — 26/11/2026

- A pedido do usuário, AGENTS.md e README.md voltam a definir os arquivos Markdown de `report --save` como entrega principal, acompanhados dos JSONs e da versão da base. Multifaceted, otimização, validação, referências e preservação de variantes continuam obrigatórios.
- Retiradas as instruções de acesso, pesquisa, login, transferência e salvamento no Builder. Não executar navegador, Playwright ou comandos `site`, nem tentar acesso fora da sandbox no fluxo de builds. Autorizações anteriores de acesso/salvamento deixam de valer; retomada depende de novo pedido explícito.
- Scripts e documentação da automação preservados como legado, fora do fluxo de trabalho. As seções antigas abaixo são histórico e não instruções vigentes. Nenhuma build, fonte, regra ou implementação do motor foi alterada; nenhum acesso ao site foi realizado nesta mudança.
- Verificação documental e ajuda da CLI consultadas. Não há mudança de comportamento do código nem de cobertura; testes do motor não são necessários para esta alteração documental.

### Diagnóstico da rede do executor

- Confirmado `CODEX_SANDBOX_NETWORK_DISABLED=1` no ambiente de comandos, com identidade de sandbox Windows presente. Resolução DNS negada também para domínio de controle; falha reproduzida pelo Python 3.15 instalado pelo usuário e pelo worker Node. O usuário relatou sucesso HTTP 200 no PowerShell normal. Causa indicada: restrição de rede da sandbox; `NETWORK_DNS_BLOCKED` era o sintoma do Chrome, não evidência de defeito no DNS do Windows.
- Documentado teste da CLI via PowerShell normal, fora do executor restrito, sem mudar DNS/firewall/proxy nem copiar credenciais. Nenhuma configuração do sistema, implementação do motor ou build foi alterada neste diagnóstico. Compatibilidade real do adaptador continua pendente.

## Automação determinística — 26/11/2026

- Acrescentados `automation.py`, worker Node/Playwright e servidor MCP stdio opcional. Validador, otimizador, simulador e regras de atributos preservados. CLI `site prepare/apply/inspect/login/status/logout/recover/mcp`; contrato `{build, site}`, resolução de entidades SQLite, revalidação e manutenção de UNVERIFIED. Exceção a Multifaceted exige motivo explícito.
- DOM autenticado investigado no navegador integrado: atributos com aria-label, selects nativos, snapshots e exportação JSON. Recursos Nuxt e endpoints internos de leitura `/api/proxy/users/me`, `builds/tags`, `users/{id}` e notificações observados. Modal de importação recebe texto do jogo, não há confirmação de importação do JSON nativo. Exportação local v3 reutilizada como contrato. Não há contrato confirmado de API pública de escrita; escrita direta desabilitada.
- Perfil dedicado externo ao projeto, sem exportação de credenciais; cache somente de recursos JS/CSS públicos, lock de sessão, checkpoint de rascunho, recibos sem sobrescrita, pendência durável para salvamento incerto e reconciliação sem repetir submissão. Comparação DOM/export de todos os campos solicitados, incluindo snapshots e detalhes nativos. Screenshots apenas com diagnóstico de falha.
- Interceptação impede escrita sem privacidade explícita, com service workers bloqueados. Criação inicialmente Public/Unlisted não é aceita nem convertida depois. Nenhuma nova build foi salva, alterada remotamente ou publicada nesta tarefa. O fluxo privado no serviço ainda não está homologado.
- Adaptador completo de armazenamento é **experimental e condicionado à descoberta de um objeto v3 compatível**, sem chave presumida. Chrome headless real aplicou/recarregou/exportou JSON completo em fixture local, com talentos, Mantras, equipamento/pips, gemas e snapshots; também foi testado o bloqueio de uma criação implicitamente pública antes de sair do browser. Fallback por DOM limita-se a builds simples e interrompe campos complexos sem suporte, sem descarte silencioso.
- **28 testes Python passaram**, incluindo regressões do motor anterior; **5 testes Node passaram**, incluindo browser headless real. Uma execução medida levou 742 ms para aplicar/conferir 16 atributos e 2.066 ms para o fluxo completo de JSON da fixture; execução posterior mediu 582 ms e 1.593 ms. Zero chamadas a modelos ou intervenções da IA dentro do executor. Não há baseline visual equivalente nem telemetria de tokens; nenhum percentual de economia de produção é alegado.
- Execução real de `site inspect` pelo processo local retornou `NETWORK_DNS_BLOCKED` em 1.388 ms (1.680 ms incluindo processo), preservada em `reports/site-inspection-runtime.json`. Mesmo bloqueio impediu instalar dependências pela rede. Testes usaram Playwright 1.57.0 do runtime com Chrome instalado; manifesto opcional fixa 1.58.2, ainda sem instalação verificada. MCP SDK opcional não foi instalado/testado.
- README, AGENTS e [documentação detalhada](docs/site-automation.md) atualizados com comandos, limites, segurança, recuperação e comparação. [Exemplo técnico](examples/site-basic.json) e planos de preparação locais preservados; o exemplo não é recomendação de build. Homologação restante: armazenamento/serialização real, esquema das requisições de escrita privada, reautenticação no perfil dedicado e comparação de desempenho com carga idêntica no serviço.

## Exploração

- Espelho original clonado em `sources/deepwoken-wiki`. A pasta `wiki` fornecida foi preservada.
- README, frontmatter, redirects, fonte do exportador JSON, infoboxes, listas de talentos e páginas de regras examinados.
- Markdown com metadados por página é a entrada primária. O JSON de redirects complementa os aliases. O bundle JSON é derivado do mesmo Markdown.
- As categorias A–Z repetem talentos da página principal. A importação usa a página canônica e registra a origem por seção.

## Entregue

- Multifaceted registrado como requisito obrigatório nas builds criadas ou revisadas, com exceção apenas por pedido explícito do usuário. Instruções exigem registro na variante, conferência no builder e cálculo sem bônus raciais de atributos quando ativo. Alteração documental; motor, builds anteriores e sessão no site não foram modificados. O motor ainda não representa a opção explicitamente e a limitação de validação está documentada.

- Fluxo de privacidade corrigido conforme orientação do usuário: escolher a visibilidade após **Save & share**, concluir como privada e conferir o resultado. Pesquisa de builds no site prevista quando solicitada, com distinção entre referências de terceiros e validação local. Atualização documental; esse fluxo de salvamento não foi executado nesta alteração.

- Fluxo do Codex documentado para entregar builds no Deepwoken Builder após validação local, com conferência de conta, dados e privacidade antes do salvamento e link como entrega principal. Relatórios locais preservados para auditoria; não há integração automática na CLI.
- Raça registrada como preferência secundária: não exigir reroll por ganho marginal, preservando os efeitos raciais nos cálculos e explicitando dependências.

- Requisitos de Bladeharper revisados com base em Obtainment (revisão 234121). A confirmação da primeira vitória de Mind's Reflection fica a cargo do jogador.
- Requisitos e ficha do Messer básico (228761), requisitos de Black Diver (232860) e obtenção de Oathless (230501) revisados para o planejamento PvE.

- Importação e índice SQLite FTS5, consultas em texto e por alias, dependências, incompatibilidades, trilha de revisões e auditoria em JSON.
- Parser para os formatos encontrados no espelho com extração conservadora. Correções de regras revisadas em `data/overrides/`.
- Regras de pontos, bônus raciais, requisitos ternários, Shrine of Order, Silentheart, Versatile de Khan e subtotais de dano, HP, PEN e Posture.
- Geração de candidatas CP-SAT com restrições explícitas, comparação de regimes e validação independente. O solver informa limites, inviabilidade e estado por regime.
- Persistência em JSON, Markdown e relatório JSON, comparação de variantes, atualização local e revalidação em relatórios separados.
- CLI, documentação, exemplos executáveis e fluxo de uso do Codex no `AGENTS.md`.

## Verificação

- Multifaceted implementado em Request/Build, otimizador, validador, orçamento, caps, relatório e CLI de Shrine; devolução de5 pontos livres conforme Echoes rev.235045. **24 testes passaram**, incluindo orçamento independente e Versatile sem bônus raciais. Revisão [Umbra Multifaceted -2](builds/pvp/umbra-multifaceted-chime-revisada-2.json): 301 PASS, zero FAIL, 10 UNKNOWN, 2 WARNING; estado UNVERIFIED e código4. [Guia atualizado](reports/chime-mf-guia.md). As primeiras candidatas MF de325 pontos foram superadas após conferir a devolução dos5 pontos na fonte e no Builder; preservadas para auditoria.
- Build Multifaceted planejada e conferida como **Private**, com 330 pontos, snapshots, cartas planejadas, talentos do Oath, Mantras, arma, gemas e equipamento. Os dados técnicos exportados permanecem nos relatórios; capturas de tela, nome da conta e link privado foram removidos. O fluxo observado cria inicialmente um registro Public vazio antes de exibir o seletor; não repetir esse fluxo supondo que a seleção de privacidade ocorra antes da criação. Não houve teste em combate.

- Em 26/11/2026, pesquisa direcionada e planejamento de Chime 1v1 consolidados no [guia Umbra Duelist](reports/chime-2026-11-26-guia.md). Quatro pedidos JSON, oito candidatas preservadas, comparações pela CLI e simulação de Shrine executadas. A variante escolhida é [Umbra Duelist revisada -3](builds/pvp/umbra-duelist-chime-1v1-revisada-2026-11-26-3.json), salva com `report --save` na base `s1-2ad133d0b7c3ff862779`: **UNVERIFIED**, 301 PASS, zero FAIL, 11 UNKNOWN e 2 WARNING; `validate` retornou código 4. Plano com 50 cartas, equipamento completo, slots/níveis/modificadores auditados manualmente e custos pós-Shrine explicitados. Conditioned Runner excluído por aviso de bug; enchants repetidos e retorno reduzido de Scaling Rings corrigidos na revisão. Nenhum teste de combate ou certificação de META. Sem alteração do motor ou de regras; não houve nova execução da suíte de testes. [Evidências](reports/chime-2026-11-26-evidencias.json) preservam 86 entidades e 37 páginas-fonte.
- Builder novamente consultado em 26/11/2026. Menu **Save & share** oferece **Save & get share link**, **Download JSON** e **Export image**; descrição e **Settings** não apresentaram opção explícita de privacidade. Nenhuma build salva/publicada nessa consulta. [Manifesto de transferência](reports/chime-2026-11-26-transferencia.json) registra `BLOCKED_PRIVACY`, sem URL salva, e os campos adicionais que a CLI não representa. Variantes -1 e -2 mantidas como intermediárias superadas; usar -3.

- Em 26/11/2026, a interface de https://deepwoken.co/builder foi consultada: entrada **Log in with Discord**, botão **Save & share**, seções Stats/Talents/Mantras/Weapons/Equipment/Summary e snapshots Pre-Shrine/Post-Shrine. Os controles exibiram **Save & get share link**, mas nenhuma opção explícita de privacidade; privacidade e salvamento ainda não estavam verificados. A captura de tela foi removida por conter dados identificáveis da conta.

- **22 testes aprovados** com Python 3.12 e dados da revisão `d8cae9eaba4b9225476a52bd4b85774747f4af0f`.
- A [Messer Frostfire PvE](builds/pve/messer-frostfire-pve.md) foi otimizada, comparada com alternativas e revalidada após salvar na base `s1-2ad133d0b7c3ff862779`. O resultado foi `UNVERIFIED`, sem falhas, com oito verificações que dependem da criação ou da progressão em jogo.
- 2.541 páginas processadas, 1.017 com entidades extraídas e 2.309 entidades. O corpus estruturado inclui 803 Talents, 283 Weapons, 178 Mantras e 21 Oaths. O [relatório de auditoria](reports/import-audit.json) lista 854 registros para revisão.
- Executei importação idempotente, pesquisa FTS5, simulação, atualização offline, otimização, geração de relatórios, validação e comparação pela CLI. Os testes cobrem revisão de build, mudanças de página e preservação da build original ao revalidar.
- A candidata [Battleaxe de Felinor](builds/hybrid/battleaxe-de-felinor.md) ficou `VALID`. [Silentheart com Shrine](builds/pvp/silentheart-resiliente-3.md), [Silentheart sem Shrine](builds/pvp/silentheart-resiliente-4.md), [Flamecharm PvE](builds/pve/flamecharm-para-pve-2.md) e [Shrine com talentos em fases obrigatórias](builds/hybrid/exoskeleton-antes-do-shrine.md) ficaram `UNVERIFIED`. Silentheart com Flamecharm retornou inviabilidade.

## Limitações e próximos passos

- Confirmar no jogo as variações de Shrine com bônus racial participante, concessões iniciais de Attunement e redistribuição que atinge o piso de perda. Casos ambíguos permanecem estimados.
- Cobrir as rotas de aquisição de cartas, quests, Unbound, Attunements adicionais e exceções de progressão. Atualmente a rota modelada usa a progressão normal de Pathfinder.
- Ampliar os requisitos estruturados de equipamento, Mantras, Oaths e entidades históricas. O modelo preserva a descrição original e a auditoria lista as lacunas.
- Expandir sinergias e modelagem de combate. A pontuação é heurística e os valores de dano calculados são referências por golpe.

### Teste com build existente

- Executados `site prepare` e `site apply --allow-unverified` com `builds/pvp/umbra-multifaceted-alloyed-3.json`, sem alterar a variante e sem `--save`. Preparacao aprovada sem campos sem suporte; validacao local UNVERIFIED, 172 PASS, 6 UNKNOWN e 2 WARNING, base s1-2ad133d0b7c3ff862779. Plano: `reports/site-test-alloyed-plan.json`.
- Tentativa real headless interrompida na navegacao por NETWORK_DNS_BLOCKED: 1.712 ms no executor, 2.097 ms incluindo processo. Recibo: `reports/site-test-alloyed-attempt-01.json`. Nenhum campo aplicado no site nem build salva/publicada. A homologacao de producao continua pendente.
- Tentativa preliminar de combinar a variante Chime revisada com a exportacao antiga foi rejeitada corretamente: modificacoes referenciavam Mantras nao selecionados. Nao se alteraram as selecoes para forcar aprovacao; escolheu-se outra build existente autocontida.

### Reteste Playwright com build pronta — 26/11/2026

- Build existente `builds/pvp/umbra-multifaceted-alloyed-3.json`, preservada sem revisão mecânica. `site prepare` gerou `reports/site-test-alloyed-plan-03.json`: UNVERIFIED, 172 PASS, 6 UNKNOWN, 2 WARNING, nenhum campo sem suporte.
- Tentativa 03: PLAYWRIGHT_MISSING; localizado Playwright já instalado no runtime e informado por NODE_REPL_NODE_MODULE_DIRS. Tentativa 04 na sandbox: NETWORK_DNS_BLOCKED.
- Tentativas 05 e 06 executadas com aprovação fora da sandbox alcançaram o site, exportaram checkpoint e falharam com SITE_TIMEOUT na fase apply. Uma tentativa de fechar o menu com Escape não resolveu e foi revertida. Não há comprovação de preenchimento completo nem round-trip. Recibos novos preservados em reports/site-test-alloyed-attempt-03.json até -06.json.
- Inspeção real bem-sucedida em `reports/site-inspection-test-05.json`: 202 controles, 61 requisições, zero objetos de rascunho nativo v3 no armazenamento da inspeção isolada. users/me retornou 401 nesse contexto isolado; isso não comprova o estado de autenticação do perfil persistente. A causa exata do timeout de aplicação permanece pendente.
- Nenhuma tentativa usou --save; nenhuma build foi salva ou publicada no serviço. Acesso real por Playwright confirmado fora da sandbox; montagem completa ainda não homologada.

## Teste real de salvamento teste — 26/11/2026

- Execução atual sem sandbox: Playwright acessou deepwoken.co sem erro DNS. Dependência localizada no runtime via NODE_REPL_NODE_MODULE_DIRS, sem instalação ou cópia de credenciais.
- Corrigida corrida de hidratação da conta em site_worker.cjs: aguarda o link de perfil (até 10 segundos) antes de decidir AUTH_REQUIRED. `site status` confirmou o perfil conectado, sem salvamento pendente.
- Reutilizado reports/site-teste-20261126-input.json, nome teste e Multifaceted. Preparação atual: UNVERIFIED, 172 PASS, 6 UNKNOWN, 2 WARNING; nenhum campo unsupported.
- Tentativa privada reports/site-teste-save-atual-02.json parou com SITE_TIMEOUT na fase apply, antes da fase save. Repetição apenas de rascunho com diagnóstico também falhou nessa fase. Não houve salvamento ou link gerado. Inspeção isolada em reports/site-teste-inspect-atual-01.json: zero candidatos nativos v3; adaptador de produção continua não homologado.
- Testes de contrato: três testes passaram na execução inicial; dois testes de navegador foram ignorados sem variável de dependências. Execução completa com dependência do runtime registrada nesta tarefa.

- Resultado da execução completa: 5/5 testes de contrato passaram, incluindo Chrome headless em fixture. Isso não certifica compatibilidade com o site real.
