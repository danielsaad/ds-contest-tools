# Visão Geral

Estas ferramentas para preparação de *contests* são inspiradas na suíte `ejtools`, elaborada pelo Prof. Edson Alves (UnB/FGA), mas adotam a biblioteca [`testlib`](https://github.com/MikeMirzayanov/testlib) (utilizada no Codeforces e desenvolvida por Mike Mirzayanov) para geração, validação, interação e correção de casos de teste.

Atualmente, a ferramenta suporta exportação/conversão para os seguintes sistemas:

- **BOCA** (pacotes individuais e de maratona inteira)
- **Polygon** (envio e importação via API ou pacote local)
- **SQTPM**
- **MOJ**

## Pré-requisitos

Para executar a ferramenta é necessário ter instalado:

- `python` >= 3.10: linguagem principal da ferramenta;
- `g++` >= 4.8: compilação das ferramentas `testlib` (`validator`, `checker`, `interactor`, geradores) e soluções em C++;
- `pdflatex` e `pdfjam`: geração e junção de PDFs a partir dos arquivos `.tex`;
- `zip`: empacotamento no formato BOCA.

Os demais compiladores/interpretadores são **opcionais** e exigidos apenas quando um problema possui soluções na respectiva linguagem: `gcc` (C), `javac`/`java` (Java), `kotlinc`/`java` (Kotlin), `rustc` (Rust), `go` (Go), `node` (JavaScript), `fpc` (Pascal) e `ghc` (Haskell).

## Linguagens suportadas

A ferramenta possui um **sistema de build integrado** (sem dependência de `make`), com compilação paralela e cache incremental registrado em `bin/.build_manifest.json`. As soluções são organizadas em subdiretórios por extensão dentro de `bin/`, permitindo ter arquivos com o **mesmo nome base e extensões diferentes** (ex.: `sol.c`, `sol.cpp`, `sol.py`, `sol.go`) sem colisão:

| Linguagem | Extensão | Compilador / Runtime | Flags padrão (release / `--debug`) |
| --- | --- | --- | --- |
| C | `.c` | `gcc` | `-Wall -O2` / `-Wall -g` |
| C++ | `.cpp` | `g++` | `-Wall -O2` / `-Wall -g` |
| Java | `.java` | `javac` / `java` | *(nenhuma)* / `-g` |
| Python 3 | `.py` | `python3` | — |
| Kotlin | `.kt` | `kotlinc` / `java` | *(nenhuma)* / *(nenhuma)* |
| Rust | `.rs` | `rustc` | `-O` / `-g` |
| Go | `.go` | `go` | *(nenhuma)* / `-gcflags=all=-N -l` |
| JavaScript | `.js` | `node` | — |
| Pascal | `.pas` | `fpc` | `-O2` / `-g` |
| Haskell | `.hs` | `ghc` | `-O2` / `-g` |

O limite de memória avalia o consumo real (RSS) do processo em todas as linguagens, seguindo o comportamento padrão dos juízes online (BOCA, Polygon, Codeforces).

## Categorias de problemas

A ferramenta oferece suporte para três categorias de problemas (definidas por `problem.grader` e `problem.interactive` no `problem.json` ou pelas flags `-g` e `-i` no `dsct init`):

### Problemas comuns

Problemas tradicionais com entrada/saída padrão (`stdin`/`stdout`), sem interação dinâmica ou *grader*.

### Problemas com Grader

Problemas em que o competidor implementa funções específicas em vez do programa completo. Ao inicializar com `dsct init -g`, são criados `src/grader.cpp` e `src/grader.h`:

- Para soluções em **C++**, o sistema de build compila cada solução diretamente junto com `src/grader.cpp` (incluindo os headers `src/*.h` no rastreamento de dependências do cache incremental).
- Para soluções em **Python**, crie `src/main.py` importando o módulo `solution` (a ferramenta isola cada execução em uma pasta temporária `src/.grader_tmp/py/<nome>/`).

### Problemas interativos

Problemas em que a solução troca mensagens dinamicamente com um programa interator. Ao inicializar com `dsct init -i`, são criados `src/interactor.cpp`, `statement/interactor.tex` e os arquivos de exemplo `.interactive` em `input/` e `output/`.

- O **interator** (`src/interactor.cpp`) segue o padrão `testlib` em C++ e é compilado em `bin/interactor`.
- As **soluções** podem ser escritas em qualquer uma das linguagens suportadas e se comunicam com `bin/interactor` via `os.pipe()`.

## Preparação dos problemas

A preparação de um problema envolve etapas independentes que podem ser habilitadas ou desabilitadas via `problem.json` ou flags da CLI:

1. **Configuração do `problem.json`**
2. **Elaboração do enunciado** (`statement/*.tex`)
3. **Elaboração das soluções** (`src/` + seção `solutions` do `problem.json`)
4. **Elaboração dos casos de teste** (`src/script.sh` + geradores em C++, ou casos manuais em `input/`)
5. **Elaboração do validador e do corretor** (`src/validator.cpp` e `src/checker.cpp`, com testes unitários opcionais em `tests/`)

### Configuração do `problem.json`

O arquivo `problem.json` criado pelo `dsct init` grava automaticamente a versão da ferramenta em `version` e contém as seguintes seções:

- **`problem`**: metadados do problema (`title`, `event`, `time_limit`, `memory_limit_mb`, `input_file`, `output_file`, `interactive`, `grader`, `subject`).
- **`author`**: `name`, `affiliation`, `country`, `email`.
- **`build`**: comportamento padrão do `dsct build` (sobrescritos por flags da CLI quando informadas):
  - `run_generator`, `run_validator`, `run_validator_tests`, `produce_outputs`, `run_checker`, `run_checker_tests`: habilitam/desabilitam cada etapa.
  - `run_all_solutions`, `run_specific_solution`: controla quais soluções executar.
  - `generate_io_only`, `generate_pdf_only`, `build_pdf`: controla geração de IO e PDF.
  - `cpu_count`: threads para execução de soluções (`0` = 70% das threads disponíveis).
  - `pdf_format`: classe LaTeX padrão (`ds-contest-tools`, `polygon`, `atcoder` ou `icpc`).
  - `io_samples`: quantidade de casos de exemplo incluídos no PDF.
  - `compiler_flags`: dicionário opcional por linguagem compilada (`c`, `cpp`, `java`, `kt`, `rs`, `go`, `pas`, `hs`). Quando uma lista está preenchida, substitui as flags padrão da linguagem.
- **`solutions`**: mapeamento por veredicto esperado (`main-ac`, `alternative-ac`, `wrong-answer`, `time-limit`, `time-limit-or-ac`, `time-limit-or-memory-limit`, `memory-limit`, `presentation-error`, `runtime-error`).
- **`polygon_config`** e **`boca_config`**: configurações específicas de exportação.

### Elaboração do enunciado

Os textos do enunciado ficam divididos em arquivos LaTeX dentro de `statement/` (`description.tex`, `input.tex`, `output.tex`, `notes.tex`, `tutorial.tex`, `preamble.tex` e `interactor.tex` quando aplicável). A ferramenta suporta 4 formatos de PDF (`ds-contest-tools`, `polygon`, `atcoder` e `icpc`).

### Elaboração das soluções

Toda solução deve estar na pasta `src/` e ser listada na seção `solutions` do `problem.json`, sempre com uma solução principal em `main-ac`. É permitido ter soluções com o mesmo nome base e extensões diferentes (por exemplo, `sol.cpp`, `sol.c`, `sol.py`, `sol.go`).

### Elaboração dos casos de teste

Para gerar casos de teste automaticamente, escreva um ou mais geradores em C++ em `src/` e liste as invocações em `src/script.sh`:

```bash
multigenerator
generator 100 123
generator 100 987
```

A ferramenta suporta tanto geradores únicos (que escrevem o caso na saída padrão) quanto multigeradores (que criam vários arquivos no diretório de execução). Se preferir manter casos manuais em `input/`, use `-ng` (`--no-generator`) ou `build.run_generator: false` para não sobrescrevê-los.

### Validador, corretor e testes unitários

- **Validador (`src/validator.cpp`)**: verifica se todas as entradas em `input/` obedecem às restrições do problema.
  - **Cobertura de limites e *features* (estilo Polygon):** quando o validador usa `registerValidation(argc, argv)` e nomeia variáveis nas leituras da `testlib` (ex.: `inf.readInt(1, 100000, "n")`) ou declara *features* (`validator.addFeature(...)`), a ferramenta passa `--testOverviewLogFileName` automaticamente durante a validação e exibe, de forma informativa (sem abortar o build), quais variáveis atingiram os limites mínimo e máximo e em quais casos de teste — tanto em tabela no terminal (`tool.log`) quanto no `report.html`.
- **Corretor (`src/checker.cpp`)**: compara a saída de cada solução com a saída esperada (`output/`).
- **Testes unitários opcionais (`tests/`)**: criados automaticamente como boilerplate pelo `dsct init` e executados tanto no `dsct build` quanto isoladamente via `dsct test`:
  - `tests/validator/valid/` e `tests/validator/invalid/`: cada arquivo é passado na entrada padrão do `bin/validator`, verificando retorno `0` (em `valid/`) ou diferente de `0` (em `invalid/`).
  - `tests/checker/{ok,wa,pe,fail}/<caso>/`: cada pasta de caso contém `in`, `out` e, opcionalmente, `ans`. Quando `ans` é omitido, a ferramenta gera uma resposta temporária executando `main-ac` (inclusive via `bin/interactor` em problemas interativos). Em caso de falha, o build é abortado após exibir a tabela completa no terminal e no `tool.log`.

### Resumo no terminal e relatório HTML

Ao final da execução das soluções, a ferramenta gera um relatório visual em HTML e imprime um resumo direto no terminal (e em texto plano no `tool.log`) com as colunas `Solution`, `Expected`, `Achieved`, `Match` (`OK` / `MISMATCH`), `Tests`, `Max Time` e `Max Mem`, usando abreviações padrão (`AC`, `WA`, `TLE`, `RE`, `MLE`, `PE`, etc.).

### Biblioteca Testlib

A `testlib` (versão `0.9.52` embutida em `src/testlib.h`, com suporte a `BOCA_SUPPORT`) facilita a escrita de geradores, validadores, interatores e corretores especiais. Consulte o [repositório oficial da testlib](https://github.com/MikeMirzayanov/testlib) para exemplos e referência completa.
