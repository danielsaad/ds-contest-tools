# DS Contest Tools

[![PyPI](https://img.shields.io/pypi/v/ds-contest-tools)](https://pypi.org/project/ds-contest-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ds-contest-tools)](https://pypi.org/project/ds-contest-tools/)
[![Docs](https://img.shields.io/badge/docs-danielsaad.com-blue)](https://danielsaad.com/ds-contest-tools)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

Ferramentas de linha de comando (`dsct`) para preparação de problemas e maratonas de programação competitiva, por Daniel Saad.

Para guias detalhados e referência completa de comandos, acesse a [documentação](https://danielsaad.com/ds-contest-tools).

## Sumário

- [Introdução](#introdução)
- [Principais funcionalidades](#principais-funcionalidades)
- [Formato do pacote (estrutura de pastas)](#formato-do-pacote-estrutura-de-pastas)
- [Configuração (`problem.json`)](#configuração-problemjson)
  - [`version`](#version) · [`problem`](#problem) · [`author`](#author) · [`build`](#build) · [`solutions`](#solutions) · [`polygon_config`](#polygon_config) · [`boca_config`](#boca_config) · [`moj_config`](#moj_config-seção-opcional)
- [Fluxo de trabalho](#fluxo-de-trabalho)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Uso rápido](#uso-rápido)
- [Créditos e colaboradores](#créditos-e-colaboradores)
- [Licença e citação](#licença-e-citação)

## Introdução

Inspirada na suíte `ejtools` (Prof. Edson Alves, UnB/FGA), a `ds-contest-tools` adota o framework **Polygon** para a formatação e organização de problemas, utilizando a biblioteca [`testlib`](https://github.com/MikeMirzayanov/testlib) (Codeforces / Mike Mirzayanov) como base para geração, validação, interação e correção de casos de teste.

A ferramenta suporta importação/exportação para os seguintes juízes e sistemas:

- **BOCA** (exportação de pacotes individuais ou de maratona inteira, incluindo problemas interativos)
- **Polygon** (envio e importação via API ou pacote local)
- **SQTPM** (exportação)
- **MOJ** (exportação)

## Principais funcionalidades

- **Criação e build de problemas locais** (comuns, com *grader* e interativos) com `dsct init` e `dsct build`.
- **Sistema de build integrado (sem dependência de `make`):** compila em paralelo com cache incremental (`bin/.build_manifest.json`), layout híbrido em `bin/` (permitindo arquivos com mesmo nome base e extensões diferentes), flag `--debug` e flags customizáveis via `build.compiler_flags` no `problem.json`.
- **10 linguagens suportadas para soluções:** C (`.c`), C++ (`.cpp`), Java (`.java`), Python 3 (`.py`), Kotlin (`.kt`), Rust (`.rs`), Go (`.go`), JavaScript (`.js`), Pascal (`.pas`) e Haskell (`.hs`).
- **Testes unitários e cobertura do validador:** testes unitários opcionais para `validator` e `checker` via `tests/` (`dsct test`) e cobertura informativa de limites (`min`/`max`) e *features* da `testlib` estilo Polygon no terminal e no `report.html`.
- **Resumo de execução no terminal e relatório HTML:** exibe veredictos (`AC`, `WA`, `TLE`, `RE`, `MLE`, `PE`, etc.), tempo máximo e uso máximo de memória (RSS real do processo).
- **Geração de PDFs em 4 formatos LaTeX:** `ds-contest-tools`, `polygon`, `atcoder` e `icpc`, tanto para problemas isolados quanto para cadernos de maratona (`dsct contest`).

## Formato do pacote (estrutura de pastas)

Ao executar `dsct init <meu_problema>`, a ferramenta gera um pacote padronizado no estilo Polygon/testlib:

```text
meu_problema/
├── problem.json               # Metadados, autor, opções de build, soluções e configs de exportação
├── src/                       # Código-fonte do problema (ferramentas testlib, geradores e soluções)
│   ├── testlib.h              # Biblioteca testlib (0.9.52 com suporte a BOCA_SUPPORT)
│   ├── ac.cpp                 # Solução principal de referência (declarada em solutions.main_ac)
│   ├── checker.cpp            # Corretor testlib (compara saída da solução com a esperada)
│   ├── validator.cpp          # Validador testlib (verifica restrições das entradas)
│   ├── generator.cpp          # Gerador de casos de teste em C++
│   ├── script.sh              # Script no estilo Polygon listando as invocações dos geradores
│   ├── interactor.cpp         # (opcional, -i) Interator testlib para problemas interativos
│   ├── grader.cpp             # (opcional, -g) Implementação do grader para problemas com grader
│   └── grader.h               # (opcional, -g) Cabeçalho do grader
├── statement/                 # Enunciado modularizado em LaTeX
│   ├── preamble.tex           # Definições e macros LaTeX do problema
│   ├── description.tex        # Descrição do problema
│   ├── input.tex              # Formato da entrada
│   ├── output.tex             # Formato da saída
│   ├── interactor.tex         # (opcional, -i) Protocolo de interação
│   ├── notes.tex              # Notas e explicações dos exemplos
│   └── tutorial.tex           # Editorial / tutorial da solução
├── tests/                     # Casos manuais e testes unitários opcionais
│   ├── manual/
│   │   ├── samples/           # Exemplos manuais (copiados antes dos testes gerados)
│   │   └── hidden/            # Casos manuais ocultos (copiados após os testes gerados)
│   ├── validator/
│   │   ├── valid/             # Entradas que o validador deve aceitar (exit code 0)
│   │   └── invalid/           # Entradas que o validador deve rejeitar (exit code != 0)
│   └── checker/
│       ├── ok/                # Subpastas <caso>/{in,out[,ans]} com veredicto esperado OK
│       ├── wa/                # Subpastas <caso>/{in,out[,ans]} com veredicto esperado WA
│       ├── pe/                # Subpastas <caso>/{in,out[,ans]} com veredicto esperado PE
│       └── fail/              # Subpastas <caso>/{in,out[,ans]} com veredicto esperado FAIL
├── input/                     # Entradas geradas/copiadas (e *.interactive em problemas -i)
├── output/                    # Saídas oficiais geradas pela solução main_ac (e *.interactive)
└── bin/                       # Gerado no build (removido por dsct clean)
    ├── .build_manifest.json   # Cache incremental (comandos e hashes SHA-256)
    ├── validator, checker...  # Ferramentas testlib e geradores referenciados em src/script.sh
    └── <ext>/                 # Soluções compiladas por extensão (cpp/, c/, java/, rs/, go/, ...)
```

> Imagens referenciadas no enunciado ficam na raiz de `meu_problema/`.

## Configuração (`problem.json`)

O `problem.json` centraliza os metadados do problema, opções padrão de build, soluções esperadas e configurações de exportação. Todos os campos — incluindo os opcionais — estão listados abaixo (consulte também a [documentação online](https://danielsaad.com/ds-contest-tools/problem-json/)).

### `version`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `version` | `string` | versão instalada | Versão do `ds-contest-tools` gravada automaticamente por `dsct init`. |

### `problem`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `problem.title` | `string` | `""` | Título do problema (obrigatório para PDF e `.moj-id`). |
| `problem.event` | `string` | `""` | Nome do evento/competição exibido no cabeçalho do PDF e no `author` do MOJ. |
| `problem.time_limit` | `int \| float` | `1.0` | Tempo-limite em segundos. |
| `problem.memory_limit_mb` | `int` | `256` | Limite de memória em MB (fallback de `MEMLIMITMB` no MOJ). |
| `problem.input_file` | `string` | `"stdin"` | Fonte de entrada do problema. |
| `problem.output_file` | `string` | `"stdout"` | Destino de saída do problema. |
| `problem.interactive` | `bool` | `false` | Indica se o problema é interativo (`src/interactor.cpp` e `statement/interactor.tex`). |
| `problem.grader` | `bool` | `false` | Indica se o problema usa *grader* (`src/grader.cpp` e `src/grader.h`). |
| `problem.subject` | `object` | `{"en_us": [""], "pt_br": [""], "es": [""]}` | Listas de tags/assuntos por idioma (`en_us`, `pt_br`, `es`). |

### `author`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `author.name` | `string` | `""` | Nome completo do autor (usado no PDF com `--author` e no MOJ). |
| `author.affiliation` | `string` | `""` | Instituição/afiliação do autor. |
| `author.country` | `string` | `""` | País do autor. |
| `author.email` | `string` | `""` | E-mail de contato do autor. |

### `build`

Opções padrão do `dsct build` (podem ser sobrescritas por flags da CLI).

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `build.run_generator` | `bool` | `true` | Executa geradores de `src/script.sh` e copia `tests/manual/{samples,hidden}/`. |
| `build.run_validator` | `bool` | `true` | Valida todos os arquivos de `input/` com `bin/validator`. |
| `build.run_validator_tests` | `bool` | `true` | Executa testes unitários em `tests/validator/{valid,invalid}/`. |
| `build.produce_outputs` | `bool` | `true` | Gera arquivos de `output/` executando `solutions.main_ac`. |
| `build.run_checker` | `bool` | `true` | Executa e avalia as soluções declaradas em `solutions`. |
| `build.run_checker_tests` | `bool` | `true` | Executa testes unitários em `tests/checker/{ok,wa,pe,fail}/`. |
| `build.run_all_solutions` | `bool` | `true` | Executa todas as soluções de `solutions`. |
| `build.run_specific_solution` | `string` | `""` | Nome de uma única solução em `src/` para rodar quando `run_all_solutions` for `false`. |
| `build.generate_io_only` | `bool` | `false` | Gera apenas entradas e saídas (`dsct build -i`). |
| `build.generate_pdf_only` | `bool` | `false` | Gera apenas os PDFs (`dsct build -p`). |
| `build.cpu_count` | `int` | `0` | *Threads* para rodar soluções (`0` = 70% das *threads* disponíveis). |
| `build.build_pdf` | `bool` | `true` | Controla se o PDF é gerado ao final do `dsct build`. |
| `build.pdf_format` | `string` | `"ds-contest-tools"` | Formato LaTeX padrão (`ds-contest-tools`, `polygon`, `atcoder` ou `icpc`; alias `ds`). |
| `build.io_samples` | `int` | `3` | Quantidade de primeiros casos (`1..io_samples`) tratados como exemplos públicos no PDF, MOJ e Polygon. |
| `build.compiler_flags` | `object` | listas vazias | Flags customizadas por linguagem compilada (`c`, `cpp`, `java`, `kt`, `rs`, `go`, `pas`, `hs`). Quando preenchida, substitui as flags padrão. |

### `solutions`

Mapeamento de veredictos esperados para nomes de arquivos em `src/` (chaves em `snake_case`).

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `solutions.main_ac` | `string` | `""` | Solução correta principal usada para produzir `output/`. |
| `solutions.alternative_ac` | `list[string]` | `[]` | Outras soluções corretas (`AC`). |
| `solutions.wrong_answer` | `list[string]` | `[]` | Soluções esperadas com `WA`. |
| `solutions.time_limit` | `list[string]` | `[]` | Soluções esperadas com `TLE`. |
| `solutions.time_limit_or_ac` | `list[string]` | `[]` | Soluções esperadas com `AC` ou `TLE`. |
| `solutions.time_limit_or_memory_limit` | `list[string]` | `[]` | Soluções esperadas com `TLE` ou `MLE`. |
| `solutions.memory_limit` | `list[string]` | `[]` | Soluções esperadas com `MLE`. |
| `solutions.presentation_error` | `list[string]` | `[]` | Soluções esperadas com `PE`. |
| `solutions.runtime_error` | `list[string]` | `[]` | Soluções esperadas com `RE`. |

### `polygon_config`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `polygon_config.id` | `string` | `""` | ID numérico do problema no Codeforces Polygon (salvo automaticamente no envio). |

### `boca_config`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `boca_config.time_limit` | `int` | `1` | Tempo-limite em segundos gravado em `limits/` (3× para `java`, `py2`, `py3`, `kt`). |
| `boca_config.number_of_repetitions` | `int \| null` | `1` | Número de repetições por caso de teste (fallback `1`). |
| `boca_config.maximum_memory_mb` | `int \| null` | `512` | Limite máximo de memória em MB (fallback `512`). |
| `boca_config.maximum_output_size_kb` | `int \| null` | `24096` | Tamanho máximo de saída em KB (fallback `4096` se `null`). |

### `moj_config` (seção opcional)

Configuração opcional usada na geração do arquivo `conf` em `dsct convert_to moj`. Sem a seção `"moj_config"`, apenas `MEMLIMITMB=<problem.memory_limit_mb>` é emitido. No template padrão do `dsct init`, são incluídos `calibra_factor: 2.0`, `allow_parallel_test: true` e `ulimits: { "u": 10000 }`.

| Campo em `moj_config` | Chave no `conf` | Tipo | Validação / Observação |
| --- | --- | --- | --- |
| `memory_limit_mb` | `MEMLIMITMB` | `int \| null` | `>= 1` (fallback: `problem.memory_limit_mb`). |
| `stack_limit_mb` | `STACKLIMITMB` | `int \| null` | `>= 1` (MB; default MOJ: `128`). |
| `compile_memory_limit_mb` | `COMPILEMEMLIMIT` | `int \| null` | `>= 1` (MB; default MOJ: `2048`). |
| `ulimits.u` | `ULIMITS[-u]` | `int \| null` | `>= 1` (máximo de processos; template: `10000`). |
| `ulimits.f` | `ULIMITS[-f]` | `int \| null` | `>= 1` (tamanho máximo de arquivo escrito). |
| `allow_parallel_test` | `ALLOWPARALLELTEST` | `bool \| null` | Emite `y` ou `n` (template: `true`). |
| `max_parallel_tests` | `MAXPARALLELTESTS` | `int \| null` | `>= 1` (teto de testes simultâneos). |
| `cpu_needed` | `CPUNEEDED` | `int \| null` | `1..64` (CPUs por teste). |
| `same_numa` | `SAMENUMA` | `bool \| null` | Emite `y` ou `n` (uso com `cpu_needed > 1`). |
| `calibra_factor` | `TLMOD[calibrafactor]` | `number \| null` | `> 0` (template: `2.0`). |
| `tl_method` | `TLMETHOD` | `"moj" \| "kattis" \| null` | Método de cálculo de tempo-limite. |
| `tl_clock` | `TLCLOCK` | `"wall" \| "cpu" \| null` | Relógio do tempo-limite. |
| `wall_tl` | `WALLTL` | `int \| null` | `1..60` (teto de parede em segundos, com `tl_clock="cpu"`). |
| `tl_unified` | `TLUNIFIED` | `bool \| null` | Emite `y` ou `n` (TL único para todas as linguagens). |
| `kattis.ac_to_time_limit` | `KATTIS_AC_TO_TIME_LIMIT` | `number \| null` | `1..100`. |
| `kattis.time_limit_to_tle` | `KATTIS_TIME_LIMIT_TO_TLE` | `number \| null` | `1..100`. |
| `kattis.time_resolution` | `KATTIS_TIME_RESOLUTION` | `number \| null` | `> 0` e `<= 10`. |
| `tle_rerun` | `TLERERUN` | `bool \| null` | Emite `y` ou `n` (reexecuta TLE próximo do limite). |
| `tle_rerun_band` | `TLERERUN_BAND` | `number \| null` | `> 1`. |
| `calibration_tl` | `CALIBRATIONTL` | `number \| null` | `> 0` (tempo-limite durante calibração). |
| `allow_tle_during_calibration` | `ALLOWTLEDURINGCALIBRATION` | `bool \| null` | Emite `y` ou `n`. |
| `tl_drift` | `TLMOD[<lang>.drift]` | `dict[str, number]` | Valores `>= 0` (aceita `"default"`). |
| `tl_sum` | `TLMOD[<lang>.sum]` | `dict[str, number]` | Valores `>= 0` (`"default"` não é suportado pelo MOJ). |
| `tl_mult` | `TLMOD[<lang>.mult]` | `dict[str, number]` | Valores `>= 0`. |
| `tl_override` | `TLOVERRIDE[<lang>]` | `dict[str, number]` | Valores `> 0` (aceita `"default"`). |
| `stop_when.wa` | `STOPWHEN_WA` | `bool \| null` | Emite `y` ou `n` (para no primeiro WA). |
| `stop_when.tle` | `STOPWHEN_TLE` | `bool \| null` | Emite `y` ou `n` (para no primeiro TLE). |
| `stop_when.re` | `STOPWHEN_RE` | `bool \| null` | Emite `y` ou `n` (para no primeiro RE/MLE). |
| `sample` | `SAMPLE` | `bool \| null` | Quando `false`, emite `SAMPLE=no`; caso contrário omite. |
| `function_langs` | `FUNCTION_LANGS` | `list[str] \| null` | Lista separada por vírgula (ex.: `["c", "py"]` → `FUNCTION_LANGS=c,py`). |

## Fluxo de trabalho

O ciclo típico de preparação de um problema com o `dsct` segue as etapas abaixo:

```mermaid
flowchart LR
    Init["dsct init"] --> Edit["Editar problem.json,\nsrc/, statement/, tests/"]
    Edit --> Test["dsct test\n(opcional)"]
    Test --> Build["dsct build"]
    Build --> Out["PDF, report.html\ne resumo no terminal"]
    Out --> Export["dsct convert_to /\ndsct contest"]
    Export --> Clean["dsct clean\n(opcional)"]
```

Internamente, o comando `dsct build` executa o seguinte pipeline (cada etapa pode ser habilitada/desabilitada via `problem.json` ou flags da CLI):

1. **Compilação incremental:** compila ferramentas `testlib`, geradores e soluções em paralelo com cache em `bin/.build_manifest.json`.
2. **Geração de entradas:** copia `tests/manual/samples/`, executa `src/script.sh` com os geradores e copia `tests/manual/hidden/` para `input/`.
3. **Testes unitários e validação:** executa os testes de `tests/validator/` e valida todos os casos de `input/` com `bin/validator`, coletando cobertura de limites e *features* da `testlib` no estilo Polygon.
4. **Produção de saídas:** executa a solução `main_ac` para gerar os arquivos oficiais em `output/` (ou usa `interactor` em problemas interativos).
5. **Execução e checagem:** roda os testes de `tests/checker/` e todas as soluções listadas em `problem.json`, comparando veredictos esperados e obtidos, tempo e memória (RSS).
6. **Relatórios e PDF:** exibe a tabela de resumo no terminal (`tool.log`), gera o `report.html` e compila o enunciado em PDF no formato LaTeX configurado.

## Pré-requisitos

### Obrigatórios

- `python` >= 3.10
- `g++` >= 4.8 (para ferramentas `testlib` e soluções C++)
- `pdflatex` e `pdfjam` (para geração e junção de PDFs)
- `zip` (para empacotamento BOCA)

### Opcionais (exigidos apenas em processos específicos)

- `pandoc` — exigido na exportação para o **MOJ** (`dsct convert_to moj`), para converter o enunciado LaTeX em Markdown (`docs/enunciado.md`).
- `pdftoppm` (`poppler-utils`) — exigido na exportação para o **MOJ** apenas quando o enunciado referencia figuras `.pdf` (convertidas automaticamente para `.png` em `docs/`).
- `moj` (`moj-cli`) — exigido na exportação para o **MOJ** (`dsct convert_to moj`, resolvido por `--moj-bin`, variável de ambiente `MOJ_BIN` ou `PATH`).
- **Compiladores/interpretadores de soluções** (exigidos apenas quando o problema possui soluções na respectiva linguagem): `gcc` (C), `javac`/`java` (Java), `kotlinc`/`java` (Kotlin), `rustc` (Rust), `go` (Go), `node` (JavaScript), `fpc` (Pascal) e `ghc` (Haskell).

## Instalação

```bash
pip install ds-contest-tools
```

Para instalação a partir do código-fonte ou modo desenvolvimento (`pip install -e .`), consulte [Instalação](https://danielsaad.com/ds-contest-tools/installation/).

## Uso rápido

```bash
# 1. Inicializar um novo problema (use -i para interativo ou -g para grader)
dsct init meu_problema

# 2. Rodar testes unitários opcionais de validator e checker
dsct test meu_problema

# 3. Construir o problema (compilar, gerar/validar casos, testar soluções e gerar PDF)
dsct build meu_problema

# 4. Gerar caderno PDF e pacotes BOCA de uma maratona
dsct contest problema_a problema_b saida_maratona

# 5. Exportar um problema individual (boca, polygon, sqtpm ou moj)
dsct convert_to boca meu_problema

# 6. Limpar binários compilados e cache de build
dsct clean meu_problema
```

Execute `dsct --help` (ou `dsct <comando> --help`) para ver todas as opções disponíveis.

Para importar ou enviar problemas do **Polygon**, configure previamente suas chaves da API com `dsct set_keys`.

## Créditos e colaboradores

Criado por [Daniel Saad Nogueira Nunes](https://github.com/danielsaad) (IFB). Veja a lista completa na [página de créditos](docs/credits.md) ([versão online](https://danielsaad.com/ds-contest-tools/credits/)).

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/danielsaad">
        <img src="https://github.com/danielsaad.png?size=100" width="80px;" alt="Daniel Saad"/><br />
        <sub><b>Daniel Saad</b></sub>
      </a><br />
      <sub>Autor principal</sub>
    </td>
    <td align="center">
      <a href="https://github.com/loioladev">
        <img src="https://avatars.githubusercontent.com/u/101262037?v=4" width="80px;" alt="Matheus Loiola"/><br />
        <sub><b>Matheus Loiola</b></sub>
      </a><br />
      <sub>Mantenedor</sub>
    </td>
    <td align="center">
      <a href="https://github.com/lknupp">
        <img src="https://avatars.githubusercontent.com/u/61118487?v=4" width="80px;" alt="Leonam Knupp"/><br />
        <sub><b>Leonam Knupp</b></sub>
      </a><br />
      <sub>Mantenedor</sub>
    </td>
  </tr>
</table>

## Licença e citação

Este projeto é licenciado sob a **GNU General Public License v3.0 ou posterior (GPL-3.0-or-later)** — veja [LICENSE](LICENSE) para o texto integral.

Se você utilizar o `ds-contest-tools` em maratonas, disciplinas ou trabalhos acadêmicos, os metadados de citação estão disponíveis em [CITATION.cff](CITATION.cff) (ou pelo botão **Cite this repository** no GitHub).
