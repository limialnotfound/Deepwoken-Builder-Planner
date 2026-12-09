# Automação do Deepwoken Builder — legado

> **Fora do fluxo desde 26/11/2026, a pedido do usuário.** Entregue builds nos arquivos Markdown locais, conforme AGENTS.md e README.md. Não execute os comandos abaixo, não abra o site e não solicite execução fora da sandbox durante o planejamento ou a entrega. Este documento preserva apenas o histórico técnico; retomar a integração exige novo pedido explícito do usuário.

## Estado em 26/11/2026

Diagnóstico posterior: o processo de comandos desta sessão está com `CODEX_SANDBOX_NETWORK_DISABLED=1` e identidade de sandbox Windows presente. `Resolve-DnsName` retornou acesso negado para deepwoken.co e example.com; o Python 3.15 instalado pelo usuário também falhou em `socket.getaddrinfo`. O usuário relatou HTTP 200 ao executar Playwright no PowerShell normal. A evidência aponta para a restrição de rede da sandbox, não para cookies ou defeito no DNS do computador. O código `NETWORK_DNS_BLOCKED` registra o sintoma observado pelo Chrome; não identifica sozinho a causa.

Para testar o serviço real, execute a CLI no PowerShell normal do usuário, fora do executor restrito: `./scripts/deepwoken.ps1 site inspect --output reports/site-inspection-user.json --json`. Esse comando apenas inspeciona, sem salvar builds. A sessão restrita não pode remover essa limitação. Trocar interpretador, copiar cookies ou alterar a variável de ambiente não concede permissões de rede. Não alterar DNS, hosts, firewall ou proxy para contornar a sandbox.

O validador, o otimizador, o simulador de Shrine e suas regras foram preservados. `automation.py` reaproveita `Build`, `Repository`, `validate()` e `build_markdown()`. O executor é um processo Node/Playwright separado, chamado uma vez com JSON em stdin. Não há chamadas a modelos, interpretação de screenshots ou decisões da IA dentro dele.

**A integração de produção ainda não está certificada.** O Chrome headless inicia, mas o ambiente de execução local recebe `ERR_NAME_NOT_RESOLVED` ao acessar deepwoken.co. A instalação pela rede também falhou por DNS. Os testes usaram o Playwright 1.57.0 já disponível no runtime e Chrome instalado. O manifesto de instalação fixa Playwright 1.58.2; essa instalação não foi executada aqui. A inspeção autenticada do DOM foi feita pelo navegador integrado. Não houve nova criação, alteração remota ou publicação de build.

### Evidências e inferências

| Item | Observado | Consequência |
|---|---|---|
| Aplicação dinâmica | Recursos `/_nuxt/*.js`, controles hidratados e seções Stats/Talents/Mantras/Weapons/Equipment/Summary | Vue/Nuxt é uma inferência pelos recursos e atributos `data-v-*`; não depender de estado interno do framework |
| Atributos | 16 inputs com `aria-label`, incluindo `Medium Wep.`; checkbox `Multifaceted no racial stat bonus` | Seletores semânticos e leitura dos valores aplicados |
| Configuração | Selects nativos dentro de `.meta-control`, sem rótulo acessível próprio | Fallback delimitado pelo texto do campo; mudança de DOM interrompe a execução |
| Importação | Modal `Import build from Deepwoken` recebe texto gerado no jogo | Não presumir que ele aceite o JSON nativo exportado |
| Exportação | Menu `Save & share` → `Download JSON`; arquivo local `reports/chime-mf-builder-export.json` com `version: 3` | Contrato nativo conhecido para atributos, snapshots, talentos, Mantras, estrelas, equipamento e modificadores |
| API de leitura | Recursos `/api/proxy/users/me`, `/api/proxy/builds/tags`, `/api/proxy/users/{id}` e notificações | Há uma API interna usada pelo frontend. Isso não comprova contrato público, estabilidade ou autorização para qualquer endpoint |
| API de criação/alteração | Método, corpo, CSRF, semântica de privacidade e resposta não confirmados | Escrita direta via API desabilitada. Não adivinhar endpoints nem reproduzir requisições desconhecidas |
| Armazenamento | O site apresenta rascunhos locais; nomes de chaves e schema interno ainda não confirmados | Adaptador de armazenamento condicional, experimental, não um mapeamento comprovado do site |
| Privacidade | Exportação anterior registra `meta.visibility: private` e `meta.private: true`; PROGRESS registra criação inicialmente pública em um fluxo anterior | Não repetir criação pública para depois trocar a visibilidade. Exigir prova atual e impedir escrita insegura antes de ela sair do browser |

Origem das observações: [builder](https://deepwoken.co/builder), interface autenticada consultada nesta tarefa, exportação local e registros anteriores de PROGRESS. A consulta da build existente apresentou inicialmente um indicador `Unlisted build` durante carregamento; isso não foi tratado como prova de privacidade. Nenhuma configuração foi alterada.

## Instalação e sessão

Na raiz do projeto, com Node 20+ e Python configurado conforme o README:

```powershell
npm install --prefix scripts/site
./scripts/deepwoken.ps1 site login
./scripts/deepwoken.ps1 site status --json
```

`login` abre Chrome visível por até oito minutos. O usuário faz o login normal no site. O executor não digita credenciais nem resolve CAPTCHA. A execução comum é headless. Ela usa um **perfil dedicado**, não copia a sessão do Firefox nem do navegador integrado. Um login nesses navegadores não autentica automaticamente o executor.

O perfil fica em `%LOCALAPPDATA%/DeepwokenAutomation/profile`. `DEEPWOKEN_SITE_HOME` permite escolher outro diretório externo ao projeto. Não apontar para um perfil pessoal já aberto nem para uma pasta sincronizada. O perfil contém material de autenticação gerenciado pelo próprio navegador: não anexar, versionar ou compartilhar. Em Windows, as permissões efetivas são as ACLs herdadas do diretório do usuário; `mode` do Node não substitui ACLs. Não se exportam cookies/tokens para o projeto ou para stdout.

Variáveis opcionais: `DEEPWOKEN_NODE` para o executável Node; `DEEPWOKEN_BROWSER_CHANNEL=msedge` para Edge instalado; padrão `chrome`. Não é necessário instalar o navegador empacotado do Playwright para esses canais.

```powershell
./scripts/deepwoken.ps1 site logout --json
```

Logout limpa cookies e armazenamento local/da sessão do perfil dedicado. Não revoga sessões no servidor, não remove bancos IndexedDB e não altera o navegador pessoal.

## Contrato de entrada e execução

Aceita uma Build existente ou um envelope `{"build": <Build>, "site": <detalhes nativos>}`. Não é um Request para otimização: execute `optimize`, compare e revise antes. [Exemplo executável](../examples/site-basic.json).

`site` permite somente `equipment`, `weaponStars`, `motif`, `content`, `thumbnail` e `favoritedTalents`. Arma, raça, Oath, atributos, talentos, Mantras, boons/flaws e Multifaceted vêm da Build validada e não podem ser sobrescritos. Equipamentos devem corresponder às entidades da Build, incluindo multiplicidades. Os detalhes nativos de gemas, pips, níveis e qualidade não passam a ser mecanicamente validados por essa integração; as ressalvas permanecem explícitas. Modificadores do modelo local exigem representação nativa explícita em `site.content.mantraModifications`.

```powershell
./scripts/deepwoken.ps1 site prepare examples/site-basic.json --output reports/site-plan.json --json
./scripts/deepwoken.ps1 site inspect --output reports/site-inspection.json --json
./scripts/deepwoken.ps1 site apply examples/site-basic.json --allow-unverified --output reports/site-attempt-01.json --json
```

`prepare` roda novamente o validador local, resolve IDs/aliases na base, gera descrição com progressão/fontes/ressalvas e calcula fingerprint determinístico. `INVALID` bloqueia; `UNVERIFIED` mantém esse estado. A aplicação de uma build inconclusiva exige `--allow-unverified`. Isso permite a transferência com ressalvas, sem certificar sua validade. Multifaceted só pode ser dispensado com `--without-multifaceted "pedido explícito e motivo"`, registrado no plano. A raça é preservada.

`apply` prepara novamente o plano a partir da Build de entrada, evitando confiar em um selo de validação antigo. `--output` escreve recibo de auditoria com criação exclusiva: **não reutilizar o nome de uma tentativa anterior**. O recibo preserva URL/fingerprint/estado de validação sem modificar ou sobrescrever a variante de entrada. Guarde-o junto dos registros da variante. Sem `--save`, altera somente o rascunho do perfil dedicado.

### Adaptadores e conferência

1. Baixa o JSON do rascunho atual e cria um checkpoint externo ao projeto.
2. Insere um marcador pelo campo Build name e aguarda a aplicação persistir esse marcador.
3. Busca exclusivamente objetos JSON de localStorage com a estrutura de build nativa v3. Não retorna valores arbitrários, cookies nem tokens.
4. Havendo exatamente um objeto compatível, preserva o envelope e substitui os campos da build; recarrega pelo fluxo normal da página. **Esse caminho foi testado em fixture, mas ainda precisa ser confirmado no armazenamento real do site.**
5. Sem esse contrato, tenta o fallback por DOM para builds simples. Talentos/Mantras/armas/equipamentos complexos produzem `NATIVE_DRAFT_ADAPTER_UNAVAILABLE`, sem descarte silencioso e sem salvar uma transferência parcial.
6. Confere atributos e Multifaceted no DOM e compara todos os campos solicitados com um novo JSON exportado, incluindo snapshots, seleção de cartas, equipamento e modificadores. Listas de talentos/Mantras são comparadas sem depender da ordem; multiplicidades e detalhes de equipamento são preservados.

IndexedDB, formatos comprimidos, envelopes sem `version: 3`, múltiplos rascunhos compatíveis e mudanças de schema não são presumidos. Precisam de adaptador específico após a investigação real. O executor não usa internals privados de Vue, coordenadas ou cliques derivados de screenshots.

## Salvamento privado e recuperação

```powershell
./scripts/deepwoken.ps1 site apply caminho/transferencia.json --allow-unverified --save --account NOME_DA_CONTA --output reports/site-attempt-02.json --json
```

O fluxo abre `Save & share` e `Save & get share link`. Se a UI oferecer `Private` antes da escrita, seleciona essa opção. A interceptação bloqueia toda escrita no serviço que não carregue visibilidade privada explícita em um corpo JSON reconhecido. Service workers ficam bloqueados para não contornar a interceptação. Não existe fallback que crie Public ou Unlisted. Se o fluxo atual criar primeiro uma build pública vazia, a requisição será abortada com `PRIVACY_UNSAFE_WRITE_BLOCKED`.

A única forma de escrita potencialmente admitida pelo guard é criação via POST na coleção `/api/proxy/builds`, com corpo privado reconhecido. Isso é uma restrição de segurança, não uma confirmação desse endpoint de escrita. PATCH/PUT e caminhos de builds existentes são bloqueados: atualização remota precisa de contrato e opção explícita próprios antes de ser habilitada. Editar um rascunho não autoriza sobrescrever uma variante salva por causa de um ID antigo no envelope local.

O sucesso exige URL com ID, reload, novo export consistente, metadata privada e indicação `Private` na interface. Esses seletores/contratos de salvamento ainda precisam de teste de produção; mudança de texto, formato de corpo ou localização da privacidade bloqueia o resultado em vez de assumir sucesso.

Não se repetem submissões após timeout. Antes da submissão é criado `save.pending.json` no diretório externo da sessão. Uma tentativa incerta bloqueia novos salvamentos para evitar duplicatas. Se o usuário localizar a build na conta, é possível reconciliá-la sem escrita:

```powershell
./scripts/deepwoken.ps1 site recover 'https://deepwoken.co/builder?id=ID' --account NOME_DA_CONTA --json
```

A reconciliação exige conta esperada, campos correspondentes e privacidade comprovada. Se não houver build correspondente, não remova a pendência até investigar a conta. Checkpoints `draft-*.json` permitem restaurar manualmente o rascunho anterior; ainda não existe restauração automática do armazenamento. A nova aplicação pode ser repetida para reparar um rascunho após falha, mas um salvamento incerto exige reconciliação. Um lock impede concorrência no perfil; se o processo morrer abruptamente, confirme que não há executor/browser usando o perfil antes de remover o lock remanescente.

## Cache, diagnóstico e saída

Cache externo de JS/CSS públicos de `/_nuxt/`, identificado pela URL completa e TTL de 24 horas. Não armazena respostas da API, HTML autenticado ou headers. A base de entidades continua sendo o SQLite existente. O cache não elimina a necessidade de verificar o contrato do site após atualizações.

`inspect` usa contexto isolado, registra controles, opções, scripts e requisições com método/path/status, além de contagens de armazenamento e nomes de bancos IndexedDB. Não captura corpos de autenticação nem prova sozinho uma API pública. O arquivo completo fica local; stdout só retorna resultado estruturado. `apply --diagnostics` salva screenshot **somente na falha**, no diretório da sessão. Não usa screenshots para decidir ações. Capturas podem conter dados da conta; revise antes de compartilhar.

| Código | Ação |
|---|---|
| `PREPARED` | Plano gerado; conferir `unsupported` e `validation` |
| `DRAFT_VERIFIED` | Campos conferidos no rascunho; nada salvo no serviço |
| `SAVED_PRIVATE` | Salvamento e privacidade conferidos pelo contrato do executor |
| `AUTH_REQUIRED` / `ACCOUNT_MISMATCH` | Fazer login/conferir a conta dedicada |
| `NETWORK_DNS_BLOCKED` | Corrigir acesso de rede do ambiente; não é erro de regra da build |
| `NATIVE_DRAFT_ADAPTER_UNAVAILABLE` / `SITE_CONTRACT_CHANGED` | Inspecionar o novo contrato; não continuar visualmente dentro do motor |
| `ROUNDTRIP_MISMATCH` | Campos divergentes listados; não salvar |
| `PRIVACY_UNSAFE_WRITE_BLOCKED` | Escrita não saiu do browser; não criar Public como alternativa |
| `SAVE_OUTCOME_UNKNOWN` / `PENDING_SAVE_REQUIRES_RECOVERY` | Reconciliar, sem repetir submissão |
| `SESSION_BUSY` | Outro processo usa a sessão ou deixou lock após interrupção |

Saída de automação é JSON compacto. Códigos CLI: 0 sucesso, 2 entrada/ambiente inválido, 4 transferência bloqueada ou não concluída. O campo `validation.state` permanece separado do êxito operacional. Não imprimir erros brutos do browser, requests ou stderr, que podem conter dados sensíveis.

## MCP opcional

CLI é a interface principal: já atende scripts, outros agentes e outras IAs sem acoplamento a fornecedor. MCP agrega descoberta de ferramentas e schema, mas não acelera os cliques em relação à mesma CLI. O executor continua determinístico.

```powershell
python -m pip install -e '.[mcp]'
./scripts/deepwoken.ps1 site mcp
```

Servidor `FastMCP` via stdio, sem porta HTTP e sem acesso remoto. Ferramentas `site_status`, `site_prepare`, `site_apply_draft`, limitadas a arquivos dentro da raiz do projeto. Escrita remota não é exposta como ferramenta MCP nesta versão. A dependência opcional não pôde ser instalada/testada neste ambiente; o código é importado somente em `site mcp` e não afeta a CLI existente.

Exemplo de configuração de cliente MCP no Windows (ajuste o caminho para sua instalação):

```json
{"mcpServers":{"deepwoken-site":{"command":"powershell.exe","args":["-NoProfile","-File","C:/Users/User/Documents/DeepwokenCodex/scripts/deepwoken.ps1","site","mcp"]}}}
```

## Testes e comparação

```powershell
python -m pytest
node --test tests/site_contract.cjs
```

O teste Node usa a dependência local em `scripts/site/node_modules` ou a do runtime. A suíte exercita interceptação de privacidade, diferenças de conteúdo, reconhecimento de armazenamento e Chrome headless real contra fixture local. Não é um teste end-to-end do serviço de terceiros.

Medições observadas nesta tarefa, uma execução de cada cenário (não medianas):

| Critério | Fluxo visual anterior | Novo executor |
|---|---|---|
| 16 atributos: aplicar e conferir, com teste de divergência | Sem medição equivalente registrada | 742 ms na fixture; lançamento do browser fora desse intervalo |
| JSON completo: aplicar, recarregar, exportar e conferir | Sem medição equivalente registrada | 2.066 ms na fixture, incluindo inicialização do executor/browser |
| Intervenções da IA durante execução | Quantidade não registrada | 0; uma chamada inicia o processo |
| Chamadas a modelos dentro do motor | Não se aplica | 0 |
| Tokens do fluxo inteiro | Telemetria não disponível | Não medidos; entrada/saída da chamada ainda ocupam contexto |
| Tempo e salvamento no deepwoken.co | Há histórico, mas sem carga/instrumentação comparável | Bloqueados por DNS; nenhum ganho percentual demonstrado em produção |

O teste de JSON completo inclui talentos, Mantras, snapshots, equipamento/pips e gemas. Ele usa uma página que implementa explicitamente o contrato v3 esperado, não comprova que o site real use esse mesmo armazenamento. Para comparação de produção, execute o mesmo JSON e a mesma conferência em ambos os métodos, registre tempo monotônico, chamadas de ferramenta que exigiram decisão da IA e tokens reais da plataforma. Compare separadamente sessão fria/quente e mantenha privacidade/erros como critérios de sucesso; não conte uma falha rápida como aceleração.

Referências oficiais: [Playwright Library](https://playwright.dev/docs/library), [Authentication](https://playwright.dev/docs/auth), [BrowserType/persistent context](https://playwright.dev/docs/api/class-browsertype), [canais de browser](https://playwright.dev/docs/browsers).
