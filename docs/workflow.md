# Fluxo de Execução por Baixo dos Panos (`init`, `test` e `build`)

Esta página explica exatamente **o que o `dsct` faz com seus arquivos e pastas** ao executar `dsct init`, `dsct test` e `dsct build` — especialmente útil para entender a ordem dos casos de teste, o papel dos **testes manuais** (`tests/manual/`), o cache de compilação e o que pode ser descartado com segurança.

---

## Visão Geral do Ciclo

```mermaid
flowchart LR
    Init["dsct init"] --> Edit["Editar problem.json,\nsrc/, statement/, tests/"]
    Edit --> Test["dsct test\n(opcional)"]
    Test --> Build["dsct build"]
    Build --> Out["input/, output/, bin/,\nreport.html e PDF"]
    Out --> Export["dsct convert_to /\ndsct contest"]
    Export --> Clean["dsct clean\n(remove bin/)"]
```

---

## 1. `dsct init <dir>` (com `-i` ou `-g`)

O comando copia os templates embutidos do pacote para `<dir>` e prepara toda a árvore de diretórios:

```text
<dir>/
├── problem.json               # metadados (version preenchida automaticamente)
├── statement/                 # description.tex, input.tex, output.tex, notes.tex, preamble.tex, interactor.tex
├── input/                     # vazia (exceto 1.interactive se usar -i)
├── output/                    # vazia (exceto 1.interactive se usar -i)
├── src/                       # ac.cpp, checker.cpp, validator.cpp, generator.cpp, script.sh, testlib.h
│                              # + grader.cpp e grader.h (somente com -g)
│                              # + interactor.cpp (somente com -i)
└── tests/
    ├── manual/
    │   ├── samples/           # exemplos escritos à mão (vão para o início de input/)
    │   └── hidden/            # casos ocultos escritos à mão (vão para o fim de input/)
    ├── validator/
    │   ├── valid/             # entradas que o validator DEVE aceitar
    │   └── invalid/           # entradas que o validator DEVE rejeitar
    └── checker/
        ├── ok/                # saídas que o checker DEVE dar AC
        ├── wa/                # saídas que o checker DEVE dar WA
        ├── pe/                # saídas que o checker DEVE dar PE
        └── fail/              # casos que o checker DEVE dar FAIL
```

- Se `-g` **não** for passado, `src/grader.cpp` e `src/grader.h` são removidos.
- Se `-i` **não** for passado, `src/interactor.cpp` e `statement/interactor.tex` são removidos.
- Se `-i` for passado, são criados os arquivos `input/1.interactive` e `output/1.interactive` (usados apenas no enunciado — ignorados pelo julgamento e pela exportação para o MOJ).

---

## 2. `dsct test <dir>` (Testes Unitários)

Roda apenas os testes unitários opcionais de `validator` e `checker`, sem regerar `input/` nem `output/`:

1. Compila de forma incremental `bin/validator` e `bin/checker` (e `main_ac`, se necessário para os testes de `checker`).
2. Executa `bin/validator` sobre os arquivos de `tests/validator/valid/` e `tests/validator/invalid/`.
3. Executa `bin/checker` sobre os arquivos de `tests/checker/{ok,wa,pe,fail}/`.
4. Exibe o resumo no terminal.

> Pastas vazias em `tests/validator/` ou `tests/checker/` são simplesmente ignoradas.

---

## 3. `dsct build <dir>` — Pipeline Completo

Cada etapa abaixo mostra **o que entra**, **o que acontece** e **o que sai**.

```mermaid
flowchart TB
    S1["1. Compilação incremental\nsrc/ → bin/ + bin/.build_manifest.json"]
    S2["2. Testes unitários do validator\ntests/validator/{valid,invalid}/"]
    S3["3. Geração de entradas (input/)\nmanual/samples → script.sh → manual/hidden"]
    S4["4. Validação de entradas\nbin/validator em input/* + cobertura"]
    S5["5. Produção de saídas (output/)\nmain_ac (ou interactor) sobre input/*"]
    S6["6. Testes unitários do checker\ntests/checker/{ok,wa,pe,fail}/"]
    S7["7. Execução e checagem\ntodas as solutions → report.html + resumo CLI"]
    S8["8. Enunciado e tutorial PDF\nstatement/*.tex → pdflatex"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8
```

### Etapa 1 — Compilação incremental (`src/` → `bin/`)
- Compila ferramentas `testlib` (`bin/validator`, `bin/checker`, `bin/interactor`), geradores (`bin/<gerador>`) e soluções listadas em `problem.json` (`bin/<lang>/...`).
- Usa cache em **`bin/.build_manifest.json`**: arquivos que não mudaram não são recompilados.
- Em problemas `grader`:
  - Soluções C/C++ recebem `-I src/` e `-include grader.h` automaticamente (quando `src/grader.h` existe).
  - Soluções em C são compiladas com `gcc -c`, `src/grader.cpp` com `g++ -c`, e linkadas com `g++`.
- Rodar `dsct clean <dir>` apaga apenas `bin/` (não toca em `src/`, `input/`, `output/` nem `tests/`).

### Etapa 2 — Testes unitários do `validator`
- Executa `tests/validator/valid/` e `tests/validator/invalid/` (ignorável com flag `--no-validator-tests`).

### Etapa 3 — Geração de entradas (`input/`) — como entram os testes manuais!
Esta é a ordem exata em que o `dsct` monta a pasta `input/` (em `generate_inputs()` + `move_inputs()`):

```text
  tests/manual/samples/*   (ordenados)  ──┐
  saídas de src/script.sh  (geradores)  ──┼──► pasta temp (001, 002, 003, ...) ──► input/ (1, 2, 3, ...)
  tests/manual/hidden/*    (ordenados)  ──┘
```

1. **Testes manuais de exemplo (`tests/manual/samples/`):**
   - Arquivos regulares (não ocultos) são ordenados e copiados **primeiro** (índices `1, 2, ...`).
   - Se houver mais arquivos em `tests/manual/samples/` do que `build.io_samples` no `problem.json`, o `dsct` emite um aviso (`warning_log`).
2. **Testes gerados (`src/script.sh`):**
   - Cada linha de `src/script.sh` executa `bin/<gerador> <args>` em uma pasta temporária.
   - Se o gerador escrever **apenas no `stdout`**, essa saída vira o próximo caso.
   - Se for um **multigerador** (criar vários arquivos na pasta temporária), todos os arquivos gerados são movidos em ordem.
3. **Testes manuais ocultos (`tests/manual/hidden/`):**
   - Arquivos regulares (não ocultos) são ordenados e copiados **por último**.
4. **Substituição da pasta `input/` (`move_inputs()`):**
   - **Todos os arquivos de `input/` (exceto `*.interactive`) são apagados** e substituídos pelos arquivos recém-gerados, numerados `1, 2, 3, ...` (sem zeros à esquerda).

> **Dica importante:** nunca edite arquivos diretamente dentro de `input/` esperando que eles persistam após um novo `dsct build` — o `build` **limpa e recria** `input/` a cada execução. Para casos escritos à mão, coloque-os sempre em `tests/manual/samples/` (se forem exemplos públicos) ou `tests/manual/hidden/` (se forem casos ocultos).

### Etapa 4 — Validação das entradas (`bin/validator`)
- Roda `bin/validator --testOverviewLogFileName ...` sobre todos os arquivos de `input/` (exceto `*.interactive`).
- Coleta cobertura de limites e *features* do `testlib` e exibe o resumo no terminal.
- Calcula o hash SHA-1 de cada entrada e avisa (`warning_log`) se houver casos de teste idênticos.

### Etapa 5 — Produção das saídas (`output/`)
- Executa a solução `solutions.main_ac` sobre cada arquivo de `input/` e grava o resultado correspondente em `output/`.
- Em problemas interativos, executa `main_ac` conversando com `bin/interactor` via pipes.
- Em ambos os casos, o limite de *stack* (`RLIMIT_STACK`) é ajustado automaticamente para `problem.memory_limit_mb` (respeitando o *hard limit* do sistema).

### Etapa 6 — Testes unitários do `checker`
- Executa `tests/checker/{ok,wa,pe,fail}/` (ignorável com `--no-checker-tests`).

### Etapa 7 — Execução de todas as soluções e relatórios
- Executa todas as soluções listadas em `problem.json` (`main_ac`, `alternative_ac`, `wrong_answer`, `time_limit`, etc.) em paralelo sobre todos os casos de `input/`.
- Para problemas interativos, executa `bin/interactor` primeiro e, se sair com `0`, executa `bin/checker` sobre o `tout` gerado.
- Exibe a tabela de resumo no terminal (veredictos esperados vs obtidos, tempo e memória RSS) e gera o **`report.html`**.
- Em problemas `grader` com Python, remove ao final a pasta temporária `src/.grader_tmp/`.

### Etapa 8 — Geração do PDF (enunciado e tutorial)
- Monta os arquivos `.tex` a partir de `statement/` (incluindo os primeiros `build.io_samples` casos de `input/` e `output/`, ou `*.interactive` em problemas interativos) e compila com `pdflatex`.

---

## Resumo: o que editar vs o que é gerado automaticamente

| Pasta / arquivo | Tipo | Posso editar diretamente? |
|---|---|---|
| `problem.json`, `src/*`, `statement/*` | **Fonte** | Sim |
| `tests/manual/samples/*`, `tests/manual/hidden/*` | **Fonte** | Sim (copiados para `input/` a cada `build`) |
| `tests/validator/*`, `tests/checker/*` | **Fonte** | Sim |
| `input/1.interactive`, `output/1.interactive` | **Fonte** | Sim (preservados pelo `build`) |
| `input/1, 2, 3...` | **Gerado** | Não — recriado por `dsct build` |
| `output/1, 2, 3...` | **Gerado** | Não — recriado por `dsct build` |
| `bin/*`, `bin/.build_manifest.json` | **Cache / Gerado** | Não — removido por `dsct clean` |
| `report.html`, `debug.log`, `tool.log`, PDFs | **Gerado** | Não — recriados a cada execução |
