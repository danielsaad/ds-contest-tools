# Notas de versão

Todas as alterações notáveis neste projeto estão documentadas abaixo (espelhando o [`CHANGELOG.md`](https://github.com/danielsaad/ds-contest-tools/blob/master/CHANGELOG.md)).

O formato baseia-se em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [2.3.1] - 31/12/2026

### Modificado

- Movidos os templates LaTeX (`maratona.cls`, `polygon.cls`, `olymp.sty`, `atcoder.cls` e `icpc.cls`) para `ds_contest_tools/files/latex/` e eliminada a cópia desses arquivos para o diretório do problema/saída durante `dsct init`, `dsct build` e `dsct contest`: o `pdflatex` agora resolve os templates diretamente do pacote instalado via `TEXINPUTS` (`build_texinputs_env()` e `verify_latex_assets()` em `ds_contest_tools/util/pdfutils.py`, mantendo precedência para arquivos locais em `.`).

### Corrigido

- Desacoplados os pacotes LaTeX comuns (`inputenc`, `ifthen`, `url`, `seqsplit`, `amsmath`, `amssymb`, `amsthm`, `graphicx`, `wrapfig`, `xcolor`, `colortbl`, `tabularx` e `hyperref`) para o arquivo compartilhado `ds_contest_tools/files/latex/dsct-common.sty` exigido por todos os `.cls` (`maratona.cls`, `polygon.cls`, `atcoder.cls` e `icpc.cls`), garantindo suporte uniforme a comandos como `\includegraphics`, tabelas `tabularx`, cores e matemática em todos os formatos de PDF.
- Adicionadas as pastas internas `latex` e `moj` em `IGNORED_DIRS` (`ds_contest_tools/config.py`) para que `dsct init` não copie arquivos internos de LaTeX ou de conversão MOJ para novos diretórios de problema.

## [2.3.0] - 31/12/2026

### Adicionado

- Adicionada a página `docs/workflow.md` explicando o fluxo interno de `dsct init`, `dsct test` e `dsct build` (ordem de geração de `input/` com `tests/manual/samples/`, `src/script.sh` e `tests/manual/hidden/`, `output/`, `bin/`, cache incremental e tabela de pastas fonte vs geradas), linkada em `mkdocs.yml` e `docs/index.md`.

### Modificado

- Renomeada a seção de configuração do MOJ no schema de `problem.json` (`ds_contest_tools/files/problem.json`, `ds_contest_tools/moj.py` e documentação) de `moj` para `moj_config`, alinhando com `polygon_config` e `boca_config`.

## [2.2.1] - 30/12/2026

### Adicionado

- Adicionada a flag `-include grader.h` automaticamente na compilação de soluções `grader` em C e C++ (quando `src/grader.h` existe) tanto no `dsct build` (`ds_contest_tools/compiler.py`) quanto nos `compile.sh` gerados para o MOJ (`ds_contest_tools/moj.py`), além de *include guards* e `extern "C"` no template `ds_contest_tools/files/src/grader.h`.

## [2.2.0] - 30/12/2026

### Adicionado

- Adicionado guia passo a passo para criação e formatação de problemas interativos em `docs/interactive-guide.md` (exemplo de busca binária contínua separando `src/interactor.cpp` e `src/checker.cpp` com `doubleCompare`, além de soluções `ac.cpp`, `ac.c` e `ac.py`) e linkado no `mkdocs.yml` e em `docs/moj-interactive.md`.
- Adicionado guia passo a passo para criação e formatação de problemas `grader` em `docs/grader-guide.md` (exemplo completo de soma de dois números com `src/grader.h`, `extern "C"`, `src/grader.cpp`, `src/ac.cpp`, `src/ac.c`, `src/main.py` e `src/ac.py`) e linkado no `mkdocs.yml` e em `docs/moj-grader.md`.
- Suporte à exportação de problemas `grader` (`problem.grader = true`, submissão de função) em `dsct convert_to moj`: gera diretamente `scripts/{c,cpp,py}/compile.sh` (`0o755`) com `grader.cpp`, headers locais (exceto `testlib.h`) e `main.py` embutidos via base64 (`adjust_grader()` em `ds_contest_tools/moj.py`), infere `FUNCTION_LANGS` das soluções AC quando `moj.function_langs` não está definido, emite `SAMPLE=no` automaticamente quando `build.io_samples == 0` e `moj.sample` está omitido, aborta em `interactive + grader` ou ausência de `grader.cpp`/`main.py`, e preserva `scripts/compare.sh` (`moj checker`). Documentação de decisões em `docs/moj-grader.md` (incluindo Java/Rust fora do escopo por enquanto).
- Suporte à exportação de problemas interativos (`problem.interactive = true`) em `dsct convert_to moj`: gera um `arbitro.cpp` autocontido (`testlib.h` inlineado + `src/interactor.cpp` + wrapper `fork()`/`SIGPIPE` em `ds_contest_tools/files/moj/arbitro_wrapper.cpp`) via `build_moj_arbitro_source()` e `adjust_interactor()` em `ds_contest_tools/moj.py`, invocando `moj interactive` e preservando o comparador de `src/checker.cpp` com `--keep-compare` quando `tout` é gravado. Documentação de arquitetura e decisões adicionada em `docs/moj-interactive.md`.
- Configurado automaticamente o limite de *stack* (`RLIMIT_STACK`) dos processos de execução durante o `dsct build` para o valor de `problem.memory_limit_mb` do `problem.json` (`make_stack_limit_preexec()` em `ds_contest_tools/util/utils.py`, aplicado em `produce_outputs()` em `toolchain.py` e `run_binary()` em `checker.py`, respeitando o *hard limit* do sistema quando finito).

### Modificado

- Migrado o tema da documentação no `mkdocs.yml` de `readthedocs` para `mkdocs-material` (com modo claro/escuro, botão de copiar código, suporte a diagramas Mermaid, largura máxima ampliada via `docs/stylesheets/extra.css` e dependências centralizadas em `docs/requirements.txt` / `.github/workflows/deploy-docs.yml`).
- Migrado o armazenamento das chaves da API do Polygon (`secrets.json`) para `~/.config/ds-contest-tools/secrets.json` (respeitando `XDG_CONFIG_HOME`, com permissões `0700`/`0600`) em `ds_contest_tools/util/utils.py`, `ds_contest_tools/parsers/set_keys.py`, `ds_contest_tools/parsers/convert.py` e `ds_contest_tools/polygon_connection.py`, mantendo fallback de leitura para o caminho legado dentro do pacote.
- Adicionado o e-mail de contato de Leonam Knupp (`leonamknupp@hotmail.com`) na seção **Suporte e assistência** e o comando `update` na lista de comandos de `docs/index.md`.

### Corrigido

- Ajustadas as permissões de `scripts/compare.sh` e `scripts/compare_checker.sh` gerados por `_wrap_compare_for_interactive()` (`ds_contest_tools/moj.py`) de `0o700` para `0o755`, alinhando com o padrão dos pacotes MOJ (`-rwxr-xr-x`).
- Declarado `[tool.setuptools.packages.find]` com `include = ["ds_contest_tools*"]` no `pyproject.toml`, corrigindo erro de *flat-layout discovery* ao executar `pip install -e .` quando há diretórios locais extras na raiz do repositório.

## [2.1.0] - 29/12/2026

### Adicionado

- Adicionada verificação automática de nova versão no PyPI antes dos comandos da CLI (`ds_contest_tools/updater.py`), com cache local de 24h (`~/.cache/ds-contest-tools/version_check.json`, permissões `0700`/`0600`), timeout curto (`1,5s`), falha silenciosa offline e opt-out via `DSCT_NO_UPDATE_CHECK=1`, `CI=true` ou saída não-TTY.
- Adicionado subcomando `dsct update` (`ds_contest_tools/parsers/update.py`) para atualizar o pacote diretamente via `pip`/`pipx`, com detecção de instalação em modo editável.

### Modificado

- Atualizado `README.md` com sumário de navegação, destaque para o uso do framework Polygon com base na `testlib`, formato completo do pacote (estrutura de pastas), referência completa de campos (inclusive opcionais) do `problem.json`, diagrama do fluxo de trabalho, separação de pré-requisitos obrigatórios e opcionais (`pandoc` e `moj-cli` para exportação MOJ) e seção de créditos/colaboradores com links para o GitHub.

## [2.0.0] - 28/12/2026

### Modificado

- **BREAKING CHANGE:** Uniformizadas todas as chaves de `solutions` no `problem.json` para `snake_case` (`main_ac`, `alternative_ac`, `wrong_answer`, `time_limit`, `time_limit_or_ac`, `time_limit_or_memory_limit`, `memory_limit`, `presentation_error`, `runtime_error`) em `ds_contest_tools/files/problem.json`, `checker.py`, `moj.py`, `parsers/test.py`, `polygon_converter.py`, `polygon_submitter.py`, `sqtpm.py`, `toolchain.py`, `util/htmlutils.py` e documentação (`docs/problem-json.md`, `docs/commands.md`, `docs/overview.md`) (#123). Problemas antigos precisam ter as chaves de `solutions` atualizadas de hífen (`-`) para underscore (`_`).

## [1.7.1] - 28/12/2026

### Corrigido

- Removido escape indevido `\|` dentro de *code spans* nas tabelas de `docs/problem-json.md`, evitando que a barra invertida literal apareça no HTML gerado pelo MkDocs.

## [1.7.0] - 28/12/2026

### Adicionado

- Documentação completa de todos os campos do `problem.json` em `docs/problem-json.md` (incluindo todas as opções de `moj` mapeadas para o `conf` do MOJ) e atualizações em `docs/commands.md` e `docs/documentation.md`.
- Suporte ao campo `"moj"` no schema do `problem.json` para geração validada do arquivo `conf` via `render_moj_conf()` (`ds_contest_tools/moj.py`), eliminando parâmetros hardcoded em `fill_conf()`, com defaults enxutos no template `ds_contest_tools/files/problem.json` (`calibra_factor: 2.0`, `allow_parallel_test: true`, `ulimits.u: 10000`, sem `tl_drift`).
- Criação automática de `.moj-id` com `title` e `format: "md"` em `adjust_title()` (`ds_contest_tools/moj.py`) quando o arquivo ainda não existir (preservando os demais campos quando já existir).
- Integração do fluxo de conversão MOJ em `ds_contest_tools/moj.py` (`#108`): geração de `docs/enunciado.md` via `pandoc` com filtro Lua embutido (`ds_contest_tools/files/moj/moj_convert_filters.lua`) e remoção de seções vazias, ajuste de `src/checker.cpp` via CLI `moj` (resolvida por `--moj-bin` > `MOJ_BIN` > `PATH`, abortando se `pandoc` ou `moj` não estiverem disponíveis), atualização de `title` em `.moj-id` e remoção condicional de `sols/good/sol.py` apenas quando não for uma solução `main-ac`/`alternative-ac`.
- Suporte a arquivos de testes manuais em `tests/manual/samples/` (copiados antes dos testes gerados) e `tests/manual/hidden/` (copiados após os testes gerados) em `generate_inputs()` (`ds_contest_tools/toolchain.py`), criação do boilerplate dessas pastas em `init_problem()` e aviso (`warning_log`) quando `tests/manual/samples/` tiver mais arquivos do que `build.io_samples` (#69).

### Removido

- Removida a cópia de arquivos originais (`copy_originals()` / pasta `original/`) em `ds_contest_tools/moj.py` (#108).

### Corrigido

- Evitada a duplicação de testes públicos (`sample*`) em `copy_tests()` (`ds_contest_tools/moj.py`): os primeiros `io_samples` testes são copiados apenas como `sample1..sampleN`, e os testes privados restantes são renumerados a partir de `1` (com zero-padding), ignorando `*.interactive` (#116).
- Diferenciadas as mensagens de erro/timeout de compilação do `pdflatex` entre enunciado (`statement`) e tutorial (`tutorial`), incluindo o nome do arquivo `.tex` e referência ao `debug.log`, e reduzida a execução redundante de 6 para 2 passes máximos em `generate_pdf()` (`ds_contest_tools/util/pdfutils.py`) (#67).
- Corrigida a compilação de soluções em C (`.c`) em problemas `grader` (`ds_contest_tools/compiler.py` e `ds_contest_tools/languages.py`), compilando a solução com `gcc -c` e `src/grader.cpp` com `g++ -c` em `bin/c/.build/<stem>/` (preservando as flags de cada linguagem) e realizando a linkagem com `g++` (#79).
- Escapado o caractere `-` como `{-}` nos exemplos de entrada e saída gerados por `LatexFormatter` (`ds_contest_tools/core/latex_formatter.py`), impedindo que sequências como `--` e `---` sejam convertidas em ligaduras tipográficas (*en-dash* / *em-dash*) pelo compilador LaTeX (#82).
- Incluído `statement/preamble.tex` no preâmbulo dos arquivos `.tex` gerados (enunciado e tutorial) quando o arquivo existir e tiver conteúdo (`has_lines`), adicionando `StatementFiles.PREAMBLE` (`ds_contest_tools/enumarate/statement_files.py`) e inserindo `\input{statement/preamble}` entre `\documentclass{...}` e `\begin{document}` em `LatexFormatter.__write_preamble()` (`ds_contest_tools/core/latex_formatter.py`) (#111).

## [1.6.1] - 28/12/2026

### Adicionado

- Adicionada no `AGENTS.md` convenção exigindo o trailer `Co-authored-by: Google Antigravity <antigravity@google.com>` nos commits realizados pelo agente.

## [1.6.0] - 28/12/2026

### Adicionado

- Cobertura informativa de limites (`min`/`max`) e *features* do validador estilo Polygon (`validator_overview.py`), passando `--testOverviewLogFileName` ao `bin/validator` durante `validate_inputs()`, exibindo tabela de cobertura no terminal/`tool.log` e seção dedicada no `report.html`, sem abortar o build quando algum limite não é atingido.

### Corrigido

- Corrigida a exibição das páginas de detalhe dos casos de teste (`test-info-*.html`) geradas pelo `report.html`: corrigido o caminho quebrado de `app.js` (embutido inline em `DOMContentLoaded`), codificados parâmetros de query com `urllib.parse.urlencode`, escapado o código-fonte com `html.escape` e usados os nomes reais dos arquivos de `input/` nos links.

## [1.5.0] - 28/12/2026

### Adicionado

- Adicionado arquivo `CITATION.cff` na raiz do repositório com Daniel Saad Nogueira Nunes (IFB) como autor principal e Matheus Loiola Pinto Curado Silva e Leonam Knupp como colaboradores, ativando o botão *Cite this repository* no GitHub.
- Adicionado workflow `.github/workflows/deploy-docs.yml` para publicar automaticamente a documentação MkDocs na branch `gh-pages` a cada nova tag `vX.Y.Z` (ou via `workflow_dispatch`), integrado ao disparo automático de `.github/workflows/tag-release.yml` e documentado em `docs/release-process.md`.
- Adicionada no `AGENTS.md` política obrigatória de revisão e atualização da documentação (`README.md`, `docs/` e sincronização de `docs/release-notes.md`) sempre que uma nova release/tag for preparada.

### Modificado

- Alterada a licença do projeto de MIT para **GNU GPL v3 (`GPL-3.0-or-later`)** em `LICENSE`, `pyproject.toml`, `README.md`, `docs/license.md` e `docs/documentation.md` (versões `<= 1.4.0` já publicadas permanecem sob MIT).
- Revisão geral do `README.md` e da documentação em `docs/` (`index.md`, `installation.md`, `overview.md`, `commands.md`, `documentation.md` e `release-notes.md`), alinhando todas as páginas com os recursos atuais da ferramenta.

### Removido

- Removida a medição basal de memória da VM (`vm_memory_usage`, `Solution.__measure_vm_usage()`, `Solution._execute_command()`, `languages.get_vm_test_command()` e os assets `VmMemoryTest.{java,class}`, `vm_memory_test.py` e `vm_memory_test.js`). O monitoramento em `checker.py` e o relatório HTML em `util/htmlutils.py` agora utilizam exclusivamente o RSS real do processo, alinhado ao comportamento de juízes online.

## [1.4.0] - 28/12/2026

### Adicionado

- Testes unitários opcionais para `validator` e `checker` (`tests/validator/{valid,invalid}/` e `tests/checker/{ok,wa,pe,fail}/<caso>/{in,out[,ans]}`), com geração temporária de `ans` via `main-ac` (inclusive via `bin/interactor` em problemas interativos).
- Subcomando dedicado `dsct test [--validator | --checker] [--debug] <problem_dir>`.
- Chaves `run_validator_tests` / `run_checker_tests` no `problem.json` e flags `-nvt`/`--no-validator-tests` e `-nct`/`--no-checker-tests` no `dsct build`.
- Registry declarativo de linguagens (`languages.py`) e sistema de build integrado (`compiler.py`), substituindo o `Makefile` por compilação paralela (`ThreadPoolExecutor`), cache incremental em `bin/.build_manifest.json` (`cmd` + `sha256` das dependências) e remoção automática de artefatos órfãos.
- Suporte à chave opcional `build.compiler_flags` (`c`, `cpp`, `java`, `kt`, `rs`, `go`, `pas`, `hs`) no `problem.json`: quando preenchida, substitui as flags padrão da linguagem (posicionando flags `-l...` após os fontes em `gcc`/`g++` e preservando `-static -DBOCA_SUPPORT` no `checker-boca`).
- Flag `--debug` em `dsct build` e `dsct test` para compilar em modo debug sem criar `bin/debug/`.
- Suporte às linguagens **Kotlin** (`.kt`), **Rust** (`.rs`), **Go** (`.go`), **JavaScript** (`.js`), **Pascal** (`.pas`) e **Haskell** (`.hs`), com medição de memória basal para Node.js (`vm_memory_test.js`) e reutilização de `VmMemoryTest` (JVM) para Kotlin.

### Modificado

- Layout híbrido de `bin/`: ferramentas `testlib` (`validator`, `checker`, `interactor`), `checker-boca` e geradores C++ ficam na raiz de `bin/`; soluções ficam em subdiretórios por extensão (`bin/cpp/`, `bin/c/`, `bin/java/`, `bin/kt/`, `bin/rs/`, `bin/go/`, `bin/pas/`, `bin/hs/`), permitindo arquivos com mesmo nome base e extensões diferentes.
- `bin/checker-boca` compilado sob demanda apenas na exportação BOCA (`boca.py`, `contest.py`); fator de tempo (3×) aplicado também a `kt`.
- Diretórios intermediários isolados (`.build/<stem>`) para `fpc` e `ghc` e tratamento amigável para compiladores ausentes no `PATH`.
- `init_problem()` cria o boilerplate de `input/`, `output/` e `tests/`; modo *grader* não cria mais `src/handler/` e isola temporários Python em `src/.grader_tmp/py/<stem>/`.
- Removida a dependência obrigatória de `make` em `verify_binaries()`.

### Removido

- Removido o template `ds_contest_tools/files/Makefile` (problemas antigos que ainda possuam `Makefile` continuam funcionando normalmente).

## [1.3.0] - 27/12/2026

### Adicionado

- Resumo das soluções no terminal (`print_cli_summary`) ao final do build (`Solution`, `Expected`, `Achieved`, `Match`, `Tests`, `Max Time`, `Max Mem`) com cópia em texto plano no `tool.log`.

### Modificado

- `init_problem()` grava automaticamente a versão atual do pacote no campo `version` do `problem.json`.

### Corrigido

- Cálculo de `max_memory_usage` em `solution_status()`.

## [1.2.4] - 27/12/2026

### Modificado

- Atualizado o `testlib.h` embutido para a versão `0.9.52` (mantendo `BOCA_SUPPORT`).

### Corrigido

- Execução de problemas interativos em `produce_outputs()` e `run_binary()` via `os.pipe()`.
- Deadlock de interactors no `testlib.h`.
- Erro de serialização (`pickle`) no `multiprocessing` em Python 3.14+/3.15 (`Solution._execute_command`).

## [1.2.3] - 01/12/2026

### Modificado

- Ajustes em `config.py` para impressão de autor, evento e limites.

## [1.2.2] - 01/12/2026

### Modificado

- `pdflatex` em `pdfutils.py` passa a executar 2×.
- Comandos executados convertidos de strings para listas.

## [1.2.1] - 01/12/2026

### Corrigido

- Semântica de `multiprocessing` alterada de `fork` para `spawn`.

## [1.2.0] - 28/11/2026

### Adicionado

- Nome padrão `dscontest` para o formato de submissão de arquivos.
- Formatos de PDF `polygon`, `atcoder` e `icpc`.

## [1.1.0] - 31/08/2026

### Adicionado

- Opção `-v`/`--version` na CLI.
- Comando base alterado de `dscontest` para `dsct`.
- Esteira de CI/CD para publicação no PyPI e documentação do processo de lançamento.

## [1.0.0] - 30/08/2026

### Adicionado

- Publicação inicial e esteira de CI/CD para validação de PRs e publicação no PyPI.
