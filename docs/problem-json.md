# Configuração (`problem.json`)

Referência completa de todos os campos suportados no arquivo `problem.json` de um problema.

O template padrão criado por `dsct init` fica em `ds_contest_tools/files/problem.json`.

---

## `version`

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `version` | `string` | versão instalada | Versão do `ds-contest-tools` gravada automaticamente por `dsct init`. |

---

## `problem`

Metadados principais do problema.

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `problem.title` | `string` | `""` | Título do problema (obrigatório para gerar PDF e `.moj-id`). |
| `problem.event` | `string` | `""` | Nome do evento/competição exibido no cabeçalho do PDF e no `author` do MOJ. |
| `problem.time_limit` | `int | float` | `1.0` | Tempo-limite em segundos. |
| `problem.memory_limit_mb` | `int` | `256` | Limite de memória em MB (também usado como fallback de `MEMLIMITMB` no MOJ). |
| `problem.input_file` | `string` | `"stdin"` | Fonte de entrada do problema. |
| `problem.output_file` | `string` | `"stdout"` | Destino de saída do problema. |
| `problem.interactive` | `bool` | `false` | Indica se o problema é interativo (`src/interactor.cpp` e `statement/interactor.tex`). |
| `problem.grader` | `bool` | `false` | Indica se o problema usa *grader* (`src/grader.cpp` e `src/grader.h`). |
| `problem.subject` | `object` | `{"en_us": [""], "pt_br": [""], "es": [""]}` | Listas de tags/assuntos por idioma (`en_us`, `pt_br`, `es`). |

---

## `author`

Dados de autoria do problema.

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `author.name` | `string` | `""` | Nome completo do autor (exibido no PDF com `--author` e no `author` do MOJ). |
| `author.affiliation` | `string` | `""` | Instituição/afiliação do autor. |
| `author.country` | `string` | `""` | País do autor. |
| `author.email` | `string` | `""` | E-mail de contato do autor. |

---

## `build`

Opções padrão do comando `dsct build` (sobrescritas por flags de linha de comando).

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `build.run_generator` | `bool` | `true` | Executa geradores de `src/script.sh` e copia `tests/manual/{samples,hidden}/`. |
| `build.run_validator` | `bool` | `true` | Valida todos os arquivos de `input/` com `bin/validator`. |
| `build.run_validator_tests` | `bool` | `true` | Executa testes unitários em `tests/validator/{valid,invalid}/`. |
| `build.produce_outputs` | `bool` | `true` | Gera arquivos de `output/` executando `solutions.main_ac`. |
| `build.run_checker` | `bool` | `true` | Executa e avalia as soluções declaradas em `solutions`. |
| `build.run_checker_tests` | `bool` | `true` | Executa testes unitários em `tests/checker/{ok,wa,pe,fail}/`. |
| `build.run_all_solutions` | `bool` | `true` | Executa todas as soluções de `solutions`. |
| `build.run_specific_solution` | `string` | `""` | Nome de uma única solução em `src/` para executar quando `run_all_solutions` for `false`. |
| `build.generate_io_only` | `bool` | `false` | Gera apenas entradas e saídas (equivalente a `dsct build -i`). |
| `build.generate_pdf_only` | `bool` | `false` | Gera apenas os PDFs (equivalente a `dsct build -p`). |
| `build.cpu_count` | `int` | `0` | Número de *threads* para rodar soluções (`0` = 70% das *threads* disponíveis). |
| `build.build_pdf` | `bool` | `true` | Controla se o PDF é gerado ao final do `dsct build`. |
| `build.pdf_format` | `string` | `"ds-contest-tools"` | Formato LaTeX padrão do PDF (`ds-contest-tools`, `polygon`, `atcoder` ou `icpc`; alias `ds`). |
| `build.io_samples` | `int` | `3` | Quantidade de primeiros casos (`1..io_samples`) tratados como exemplos públicos no PDF, MOJ e Polygon. |
| `build.compiler_flags` | `object` | listas vazias | Flags customizadas por linguagem (`c`, `cpp`, `java`, `kt`, `rs`, `go`, `pas`, `hs`). Quando preenchida, substitui as flags padrão da linguagem. |

---

## `solutions`

Mapa de veredictos esperados para nomes de arquivos em `src/`.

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

---

## `polygon_config`

Configuração para integração com o Codeforces Polygon.

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `polygon_config.id` | `string` | `""` | ID numérico do problema no Polygon (salvo automaticamente no envio). |

---

## `boca_config`

Configuração utilizada na exportação para o BOCA (`dsct convert_to boca`).

| Campo | Tipo | Padrão | Descrição |
| --- | --- | --- | --- |
| `boca_config.time_limit` | `int` | `1` | Tempo-limite em segundos gravado em `limits/` (3× para `java`, `py2`, `py3`, `kt`). |
| `boca_config.number_of_repetitions` | `int | null` | `1` | Número de repetições por caso de teste (fallback `1`). |
| `boca_config.maximum_memory_mb` | `int | null` | `512` | Limite máximo de memória em MB (fallback `512`). |
| `boca_config.maximum_output_size_kb` | `int | null` | `24096` | Tamanho máximo de saída em KB (fallback `4096` se `null`). |

---

## `moj_config`

Configuração opcional utilizada na geração do arquivo `conf` em `dsct convert_to moj` (conforme a seção `conf` de [`PACOTE.html`](https://moj.naquadah.com.br/docs/PACOTE.html)).

A seção inteira é opcional: problemas sem `"moj_config"` geram apenas `MEMLIMITMB=<problem.memory_limit_mb>`. Todos os valores são validados antes de serem escritos no `conf` (que é lido via `source` no shell).

No template padrão criado por `dsct init`:

```json
"moj_config": {
    "calibra_factor": 2.0,
    "allow_parallel_test": true,
    "ulimits": {
        "u": 10000
    }
}
```

### Memória, processos e paralelismo

| Campo em `moj_config` | Chave no `conf` | Tipo | Validação / Observação |
| --- | --- | --- | --- |
| `memory_limit_mb` | `MEMLIMITMB` | `int | null` | `>= 1`. Quando omitido/`null`, usa `problem.memory_limit_mb`. |
| `stack_limit_mb` | `STACKLIMITMB` | `int | null` | `>= 1` (em MB; default MOJ: `128`). |
| `compile_memory_limit_mb` | `COMPILEMEMLIMIT` | `int | null` | `>= 1` (em MB; default MOJ: `2048`). |
| `ulimits.u` | `ULIMITS[-u]` | `int | null` | `>= 1` (máximo de processos; template: `10000`). |
| `ulimits.f` | `ULIMITS[-f]` | `int | null` | `>= 1` (tamanho máximo de arquivo escrito). |
| `allow_parallel_test` | `ALLOWPARALLELTEST` | `bool | null` | Emite `y` ou `n` (template: `true`). |
| `max_parallel_tests` | `MAXPARALLELTESTS` | `int | null` | `>= 1` (teto de testes simultâneos). |
| `cpu_needed` | `CPUNEEDED` | `int | null` | `1..64` (CPUs por teste para problemas paralelos). |
| `same_numa` | `SAMENUMA` | `bool | null` | Emite `y` ou `n` (uso com `cpu_needed > 1`). |

### Tempo-limite e calibração

| Campo em `moj_config` | Chave no `conf` | Tipo | Validação / Observação |
| --- | --- | --- | --- |
| `calibra_factor` | `TLMOD[calibrafactor]` | `number | null` | `> 0` (template: `2.0`). |
| `tl_method` | `TLMETHOD` | `"moj" | "kattis" | null` | Método de cálculo de tempo-limite. |
| `tl_clock` | `TLCLOCK` | `"wall" | "cpu" | null` | Relógio do tempo-limite. |
| `wall_tl` | `WALLTL` | `int | null` | `1..60` (teto de parede em segundos, usado com `tl_clock="cpu"`). |
| `tl_unified` | `TLUNIFIED` | `bool | null` | Emite `y` ou `n` (TL único para todas as linguagens). |
| `kattis.ac_to_time_limit` | `KATTIS_AC_TO_TIME_LIMIT` | `number | null` | `1..100`. |
| `kattis.time_limit_to_tle` | `KATTIS_TIME_LIMIT_TO_TLE` | `number | null` | `1..100`. |
| `kattis.time_resolution` | `KATTIS_TIME_RESOLUTION` | `number | null` | `> 0` e `<= 10`. |
| `tle_rerun` | `TLERERUN` | `bool | null` | Emite `y` ou `n` (reexecuta TLE próximo do limite). |
| `tle_rerun_band` | `TLERERUN_BAND` | `number | null` | `> 1`. |
| `calibration_tl` | `CALIBRATIONTL` | `number | null` | `> 0` (tempo-limite durante calibração). |
| `allow_tle_during_calibration` | `ALLOWTLEDURINGCALIBRATION` | `bool | null` | Emite `y` ou `n`. |

### Modificadores por linguagem

> Nomes de linguagem devem seguir `^[a-z0-9_]+$`. Aliases legados (`py2`, `py3`, `cc`, `cxx`, `c++`) geram `warning_log` recomendando os nomes canônicos (`py`, `cpp`).

| Campo em `moj_config` | Chave no `conf` | Tipo | Validação / Observação |
| --- | --- | --- | --- |
| `tl_drift` | `TLMOD[<lang>.drift]` | `dict[str, number]` | Valores `>= 0` (aceita `"default"`). Não é mais emitido por padrão. |
| `tl_sum` | `TLMOD[<lang>.sum]` | `dict[str, number]` | Valores `>= 0` (`"default"` não é suportado pelo MOJ). |
| `tl_mult` | `TLMOD[<lang>.mult]` | `dict[str, number]` | Valores `>= 0`. |
| `tl_override` | `TLOVERRIDE[<lang>]` | `dict[str, number]` | Valores `> 0` (aceita `"default"`). |

### Parada antecipada e opções especiais

| Campo em `moj_config` | Chave no `conf` | Tipo | Validação / Observação |
| --- | --- | --- | --- |
| `stop_when.wa` | `STOPWHEN_WA` | `bool | null` | Emite `y` ou `n` (para no primeiro WA). |
| `stop_when.tle` | `STOPWHEN_TLE` | `bool | null` | Emite `y` ou `n` (para no primeiro TLE). |
| `stop_when.re` | `STOPWHEN_RE` | `bool | null` | Emite `y` ou `n` (para no primeiro RE/MLE). |
| `sample` | `SAMPLE` | `bool | null` | Quando `false`, emite `SAMPLE=no`; caso contrário omite. |
| `function_langs` | `FUNCTION_LANGS` | `list[str] | null` | Lista de linguagens separada por vírgula (ex.: `["c", "py"]` → `FUNCTION_LANGS=c,py`). |
