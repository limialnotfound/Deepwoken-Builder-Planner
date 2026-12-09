# Deepwoken Builder Planner

> [!WARNING]
> **Projeto incompleto e abandonado.** Há funcionalidades experimentais, limitações e erros conhecidos; os resultados podem estar incorretos ou desatualizados. O autor não pretende continuar o desenvolvimento nem corrigir esses problemas. Use por sua conta e confira as informações no jogo e nas fontes originais.

> [!NOTE]
> Apesar do nome, este repositório não é o site oficial Deepwoken Builder. É um conjunto independente de ferramentas locais e arquivos de dados para planejar e revisar builds de *Deepwoken*.

## Sobre

O projeto foi desenvolvido pensando no **Codex**, que pode ler os arquivos, interpretar um pedido em linguagem natural e usar a CLI local para consultar entidades, gerar candidatas e validar builds. As regras determinísticas do programa fazem verificações sobre a base local; a IA organiza o planejamento e explica as escolhas. A validação não garante que uma build funcione em todas as situações do jogo.

O código Python inclui uma CLI chamada `deepwoken`, uma base SQLite construída a partir de páginas da wiki, consultas e auditoria de dados, simulação de Shrine of Order, otimização de atributos/talentos, validação e geração de relatórios Markdown. Há também uma integração experimental com navegador/Playwright preservada como legado; ela não é necessária para o fluxo local e não deve ser tratada como integração estável.

## Requisitos

- Python 3.12 ou superior.
- Git, para obter o espelho da wiki se ele não vier incluído no checkout.
- PowerShell nos exemplos desta página. Em outros sistemas, adapte os caminhos dos executáveis da venv.
- Node.js e Playwright são dependências do código legado de automação do site, não do fluxo local de consulta e validação.

## Instalação

Na pasta do projeto, crie um ambiente virtual e instale o pacote:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

O projeto ignora a base SQLite gerada e o espelho `sources/deepwoken-wiki/`. Se esses dados não estiverem disponíveis no checkout, obtenha o espelho usado pelo importador e gere a base:

```powershell
git clone https://github.com/pocamind/deepwoken-wiki.git sources/deepwoken-wiki
.\.venv\Scripts\deepwoken.exe doctor
.\.venv\Scripts\deepwoken.exe import
```

Por padrão, a CLI procura o espelho em `sources/deepwoken-wiki/`; outro caminho pode ser informado com `--source` antes do subcomando. A disponibilidade e a revisão dos dados dependem dos arquivos que estiverem presentes localmente. A importação não transforma dados incompletos da wiki em fatos confirmados.

Nos exemplos abaixo, `deepwoken` representa o executável instalado no ambiente virtual. No PowerShell deste projeto, também é possível chamar `./scripts/deepwoken.ps1` no lugar dele; esse script tenta localizar o Python da venv e depois o comando `python` do sistema.

## Exemplos da CLI

```powershell
# Pesquisar e consultar entidades
deepwoken search pen --category talent --limit 12
deepwoken show weapon "Shattered Katana" --json
deepwoken talents dependencies "Conditioned Runner"

# Simular Shrine of Order usando um arquivo de exemplo
deepwoken shrine simulate examples/shrine.json --race Felinor --json

# Otimizar um pedido JSON existente e validar uma build
deepwoken optimize examples/silentheart.json --seconds 12 --limit 2 --json
deepwoken validate builds/hybrid/battleaxe-de-felinor.json --output reports/battleaxe.md

# Comparar builds e gerar um relatório local
deepwoken compare builds/pvp/silentheart-resiliente-3.json builds/pvp/silentheart-resiliente-4.json
deepwoken report builds/pvp/silentheart-resiliente-3.json --save
```

Os caminhos de exemplo acima são relativos à raiz do projeto. A CLI também oferece `--help`; opções globais como `--root`, `--source` e `--db` devem vir antes do subcomando. `--json` solicita saída estruturada, útil para agentes. Confira o JSON de entrada e a saída antes de usar ou compartilhar qualquer build.

Os pedidos e builds são arquivos JSON; `examples/` contém exemplos de entrada e `builds/` contém builds salvas no projeto. `report --save` gera arquivos locais, incluindo Markdown e dados auxiliares. O formato e os campos aceitos podem ser conferidos nesses arquivos e em `src/deepwoken/models.py`.

## Uso com Codex e outras IAs

O fluxo foi escrito para um agente que consiga ler arquivos locais e executar comandos no terminal. No Codex, abra a pasta do projeto e descreva a build desejada. Em outros assistentes com acesso a computador, terminal e arquivos, uma adaptação possível é:

1. Abrir a raiz do projeto e ler este README, `docs/mechanics.md` e os exemplos JSON relevantes.
2. Confirmar que a instalação e a importação local da base foram concluídas.
3. Consultar dados com `deepwoken search`, `deepwoken show` e os comandos `talents` pertinentes, em vez de inventar requisitos.
4. Criar uma cópia de um JSON de exemplo compatível com o pedido; otimizar, comparar e validar usando a CLI.
5. Examinar o estado e as ressalvas da validação. `UNVERIFIED` significa que há pontos não confirmados; não deve ser apresentado como aprovação completa.
6. Gerar o relatório com `deepwoken report ... --save` e revisar os arquivos resultantes antes de entregá-los.

Essas instruções são um roteiro, não uma configuração pronta para qualquer IA. Cada produto tem permissões, sintaxe de terminal, acesso a arquivos e comportamento diferentes; os passos podem exigir adaptação. Dê ao agente apenas acesso aos arquivos e ações necessários, e confira comandos, alterações e resultados. O software local não depende de uma IA, mas interpretar objetivos de build e produzir uma explicação útil é uma tarefa do agente.

## Limitações e estado

- O projeto está **incompleto**, contém erros e não recebe manutenção. O autor **não pretende continuar o desenvolvimento**.
- A base e as regras podem estar desatualizadas ou ter lacunas de extração. A auditoria e as referências ajudam a identificar incertezas, mas não cobrem tudo.
- Algumas condições do jogo, cartas aleatórias e interações exigem confirmação manual. Uma validação local não simula integralmente o jogo, DPS real, combate, equipamentos e todas as regras.
- Otimização e pontuações dependem dos dados e prioridades fornecidos; uma candidata não é garantia de que seja a melhor build possível.
- A integração de navegador/Playwright é experimental e foi preservada como legado. Dependências opcionais e compatibilidade com o serviço real não estão homologadas. A documentação em `docs/site-automation.md` registra o histórico técnico e as ressalvas; comandos `site` não são necessários para o fluxo local.
- Os arquivos existentes em `reports/`, `builds/` e `examples/` são artefatos e amostras do projeto, não uma promessa de que todos representam dados atuais ou resultados sem erros.

Para detalhes sobre regras modeladas, fontes e cobertura conhecida, consulte [`docs/mechanics.md`](docs/mechanics.md), [`PROGRESS.md`](PROGRESS.md), [`data/overrides/README.md`](data/overrides/README.md) e o código em [`src/deepwoken/`](src/deepwoken/).

## Dados e atribuição

O importador usa o espelho local `sources/deepwoken-wiki/` por padrão. O conteúdo pode ser obtido de `pocamind/deepwoken-wiki`. A documentação do projeto identifica as extrações da wiki como conteúdo sob [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Consulte as páginas de origem e suas revisões, registradas nos dados importados, para atribuição e contexto. *Deepwoken* e seus elementos pertencem aos respectivos titulares; este projeto é independente e não é afiliado ao jogo.



