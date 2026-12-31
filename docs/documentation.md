# Documentação Técnica

Esta página descreve a organização do repositório, a estrutura de um problema e o papel de cada módulo da `ds-contest-tools`.

## Estrutura do repositório

- `LICENSE`: Licença GNU GPL v3 (`GPL-3.0-or-later`) do projeto.
- `CITATION.cff`: Metadados de citação do repositório (autor principal e colaboradores).
- `README.md`: Apresentação e guia rápido do repositório.
- `CHANGELOG.md`: Registro cronológico de alterações seguindo *Keep a Changelog* e *SemVer*.
- `pyproject.toml`: Empacotamento (PEP 621), dependências (`requests`, `psutil`), entry point `dsct = ds_contest_tools:main` e versionamento dinâmico via `setuptools-scm` (tags `vX.Y.Z`).
- `MANIFEST.in`: Regras de inclusão de arquivos estáticos no pacote.
- `ds_contest_tools/`: Código-fonte principal e templates embutidos (`files/` e `Maratona/`).
- `run.py`: Wrapper para executar a CLI diretamente do repositório sem instalar o pacote.
- `legacy_converter.py` / `moj_contest.py`: Scripts auxiliares para conversão de formatos legados e maratonas MOJ.
- `docs/` e `mkdocs.yml`: Documentação estática construída com MkDocs.

## Estrutura de um problema

Ao executar `dsct init <problem_dir>`, a ferramenta cria a seguinte estrutura:

- `problem.json`: Metadados do problema, autor, opções de `build` (incluindo `compiler_flags`), mapa de `solutions`, `polygon_config`, `boca_config` e `moj_config`. Veja a referência completa em [Configuração (`problem.json`)](problem-json.md).
- `src/`: Arquivos-fonte do problema:
  - `testlib.h`: Biblioteca `testlib` (`0.9.52` com customizações de `BOCA_SUPPORT`).
  - `validator.cpp`, `checker.cpp` e `interactor.cpp` (quando interativo): ferramentas `testlib` em C++ com nomes padronizados.
  - `grader.cpp` e `grader.h` (quando *grader*): estrutura do *grader* em C++.
  - `script.sh` e geradores C++: definição dos casos de teste gerados automaticamente.
  - Soluções em qualquer uma das 10 linguagens suportadas (declaradas em `problem.json`).
- `statement/`: Arquivos `.tex` do enunciado (`description.tex`, `input.tex`, `output.tex`, `notes.tex`, `tutorial.tex`, `preamble.tex` e `interactor.tex` para interativos). Imagens usadas no enunciado ficam na raiz do problema.
- `input/` e `output/`: Casos de teste de entrada e saída (além de arquivos `.interactive` de exemplo para problemas interativos).
- `tests/`: Testes manuais e testes unitários opcionais para ferramentas do problema:
  - `tests/manual/samples/` (exemplos manuais copiados antes dos gerados) e `tests/manual/hidden/` (testes manuais privados copiados após os gerados)
  - `tests/validator/{valid,invalid}/`
  - `tests/checker/{ok,wa,pe,fail}/<caso>/{in,out[,ans]}`
- `bin/`: Pasta gerada durante o build (removida pelo `dsct clean`), com layout híbrido:
  - Ferramentas `testlib` (`validator`, `checker`, `interactor`), `checker-boca` (compilado sob demanda na exportação BOCA) e geradores C++ referenciados em `src/script.sh` ficam na raiz de `bin/`.
  - Soluções e demais fontes ficam em subdiretórios por extensão (`bin/cpp/`, `bin/c/`, `bin/java/`, `bin/kt/`, `bin/rs/`, `bin/go/`, `bin/pas/`, `bin/hs/`), permitindo arquivos com mesmo nome base e extensões diferentes.
  - `bin/.build_manifest.json` registra o comando e o hash SHA-256 das dependências de cada artefato para build incremental, poda de artefatos órfãos e detecção automática de trocas entre `release` e `--debug`.

Os templates LaTeX suportados (`maratona.cls`, `polygon.cls` + `olymp.sty`, `atcoder.cls` e `icpc.cls`, compartilhando os pacotes comuns em `dsct-common.sty`) residem em `ds_contest_tools/files/latex/` e são resolvidos diretamente pelo `pdflatex` via `TEXINPUTS` durante a compilação dos PDFs, sem copiá-los para o diretório do problema.

## Estrutura dos parsers (`ds_contest_tools/parsers/`)

Cada subcomando da CLI possui um módulo próprio em `ds_contest_tools/parsers/` (`init.py`, `build.py`, `test.py`, `contest.py`, `convert.py`, `set_keys.py`, `clean.py`, `update.py`) com duas funções principais:

- `add_parser(subparsers)`: registra o subcomando e seus argumentos no `argparse`.
- `cli_handler(...)`: valida caminhos/dependências via `common.py` e invoca os módulos de negócio.

`common.py` centraliza utilitários compartilhados pelos parsers, incluindo `setup_and_validate_paths()` e `verify_binaries()` (que verifica `pdflatex`, `g++` e `zip`).

## Módulos principais

### Pipeline de build e execução

- **`builder.py`**: Mescla as opções da CLI com a seção `build` do `problem.json` (`load_build_config`, `resolve_options`) e orquestra `execute_build()`.
- **`languages.py`**: Registry declarativo (`LanguageSpec`) das 10 linguagens suportadas (`c`, `cpp`, `java`, `py`, `kt`, `rs`, `go`, `js`, `pas`, `hs`), centralizando compiladores, interpretadores, flags de release/debug, caminhos de artefatos, diretórios intermediários (`pas`/`hs`) e comandos de compilação e execução.
- **`compiler.py`**: Sistema de build integrado (sem dependência de `make`). Descobre fontes em `src/`, compila em paralelo com `ThreadPoolExecutor`, mantém cache incremental via `bin/.build_manifest.json`, remove artefatos órfãos, trata compiladores ausentes no `PATH` e fornece `ensure_boca_checker()` e `clean_executables()`.
- **`toolchain.py`**: Inicialização de problemas (`init_problem()`), geração e validação de entradas (`generate_inputs()`, `validate_inputs()`), produção de saídas (`produce_outputs()`), preparação de temporários Python em modo *grader* e orquestração de `run_programs()`.
- **`checker.py`**: Execução paralela das soluções com `multiprocessing` (semântica `spawn`), suporte a interatores via `os.pipe()`, monitoramento de tempo e memória (`memory_monitor`), verificação via `bin/checker` e resumo no terminal (`print_cli_summary`).
- **`unit_tests.py`**: Execução e tabela de resultados dos testes unitários de `validator` e `checker` (`run_validator_tests`, `run_checker_tests`, `print_unit_test_summary`).
- **`validator_overview.py`**: Parsing e agregação dos logs `--testOverviewLogFileName` gerados pela `testlib` durante `validate_inputs()` (`ValidatorOverview`, `print_validator_overview_cli`), alimentando tanto a tabela informativa no terminal quanto a seção de cobertura de limites/*features* no `report.html`.

### Exportadores, conversores e maratonas

- **`boca.py`**: Empacotamento de problemas para o BOCA (`boca_pack`, `boca_zip`), compilando `bin/checker-boca` sob demanda e gerando limites (com fator 3× para `java`, `kt`, `py2`, `py3`).
- **`contest.py`**: Construção de maratonas completas (`build_contest_pdf`, `build_boca_packages`, `build_input_output`, `verify_problem`).
- **`polygon_connection.py`**, **`polygon_converter.py`** e **`polygon_submitter.py`**: Comunicação autenticada com a API do Polygon, importação de pacotes (online ou locais) e envio de problemas.
- **`sqtpm.py`** e **`moj.py`**: Exportação de problemas para SQTPM e MOJ (`moj.py` integra `pandoc` + `ds_contest_tools/files/moj/moj_convert_filters.lua`, CLI `moj`, geração validada de `conf` via `render_moj_conf()` e criação/atualização de `.moj-id`).

### Modelos, enums, núcleo e utilitários

- **`models/`**: Modelos de dados (`problem.py`, `solution.py`, `build_options.py`, `statistics.py`, `tests.py`).
- **`enumarate/`**: Enumerações de veredictos, status e arquivos de enunciado (`problem_answer.py`, `status.py`, `statement_files.py`).
- **`core/latex_formatter.py`**: Formatação de snippets e estrutura LaTeX para os diferentes templates.
- **`util/`**: Utilitários de arquivos (`fileutils.py`), relatório HTML (`htmlutils.py`), JSON (`jsonutils.py`), LaTeX (`latexutils.py`), PDF (`pdfutils.py`) e validações gerais (`utils.py`).
- **`config.py`**, **`metadata.py`**, **`logger.py`**, **`updater.py`** e **`ds_contest_tools.py`**: Constantes/configurações, singleton de caminhos (`Paths`), logging (`tool.log` e `debug.log`), verificação automática de atualizações/autoatualização (`dsct update`) e ponto de entrada da CLI.
