# Notas de versão

Todas as alterações notáveis neste projeto estão documentadas abaixo (espelhando o [`CHANGELOG.md`](https://github.com/danielsaad/ds-contest-tools/blob/master/CHANGELOG.md)).

O formato baseia-se em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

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
