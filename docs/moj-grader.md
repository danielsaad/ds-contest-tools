# Problemas `grader` (Submissão de Função) no MOJ (`dsct convert_to moj`)

Este documento registra as decisões de arquitetura tomadas para exportar problemas `grader` (`problem.grader = true`) do `dsct` para o formato de **submissão de função** do **MOJ** (`scripts/<lang>/compile.sh` + `FUNCTION_LANGS` no `conf`).

Para um exemplo completo passo a passo (C++, C com `extern "C"` e Python), veja o [Guia Passo a Passo: Criando um Problema `grader`](grader-guide.md).

---

## 1. Diferença de Arquitetura: `dsct` vs MOJ

| Aspecto | `dsct` (`problem.grader = true`) | MOJ (`scripts/<lang>/compile.sh`) |
|---|---|---|
| **Mecanismo** | Linka `src/grader.cpp` + headers (`*.h`/`*.hpp`) com soluções `.c`/`.cpp`; em Python, renomeia a solução para `solution.py` e roda `src/main.py` | Cada `scripts/<lang>/compile.sh` (`0o755`) materializa o driver dentro de `/tmp/rwdir/`, compila/prepara junto com o arquivo do aluno e termina com `echo BIN=<executável>` |
| **C++** | `g++` compila `sol.cpp` + `grader.cpp` com `-I src/` | `g++ -lm -O2 -static -std=gnu++20 -I/tmp/rwdir *.cpp -o main -lm` |
| **C** | `gcc -c sol.c`, `g++ -c grader.cpp`, link final com `g++` | O template padrão do `moj fn` compila apenas `*.c` com `gcc` (não linka `grader.cpp` C++) |
| **Python** | `main.py` importa `solution` (solução renomeada para `solution.py`) | O template padrão concatena aluno + driver em `__judge_run.py` (mesmo namespace) |
| **Compõe com `checker`?** | Sim | **Sim** — ocupa apenas o slot `COMPILE`, preservando `scripts/compare.sh` |
| **Compõe com `interactive`?** | Não usado em conjunto | **Não** — `interactive` ocupa `scripts/<lang>` (symlinks para `c`) |

---

## 2. Decisões de Projeto

1. **Geração direta dos `compile.sh` (sem depender de `moj fn`):**
   - O `moj fn` apenas copia templates genéricos (`int soma(int a, int b)`) com zonas `EDIT-ME` para edição manual.
   - O `dsct` gera diretamente `scripts/{c,cpp,py}/compile.sh` (`0o755`) embutindo os arquivos reais do problema (`src/grader.cpp`, headers `.h`/`.hpp` exceto `testlib.h`, e `src/main.py`) via **base64** — evitando qualquer problema com caracteres especiais ou linhas `EOF` literais.

2. **Seleção de linguagens (`moj_config.function_langs` ou inferência das AC):**
   - Se `moj_config.function_langs` estiver definido no `problem.json`, ele define as linguagens alvo (funcionando como filtro).
   - Caso contrário, o `dsct` infere apenas as linguagens presentes em `solutions.main_ac` + `solutions.alternative_ac` (`.c` → `c`, `.cpp`/`.cc`/`.cxx` → `cpp`, `.py` → `py`). Isso evita liberar uma linguagem não testada no `dsct` (ex.: `c` quando o `grader.h` usa `std::vector` ou não tem `extern "C"`).
   - Quando `moj_config.function_langs` não está definido, o `conf` recebe automaticamente `FUNCTION_LANGS=<langs geradas>`.

3. **C linkado com `grader.cpp` via `g++`:**
   - O `scripts/c/compile.sh` gerado espelha o `ds_contest_tools/compiler.py`: compila a solução `.c` com `gcc -O2 -I/tmp/rwdir -c`, compila `__judge_grader.cpp` com `g++ -O2 -std=gnu++20 -I/tmp/rwdir -c`, e faz o link final com `g++ -O2 -static ... -o main -lm`.
   - Para que isso funcione de forma confiável, o `grader.h` deve declarar apenas interface compatível com C protegida por `#ifdef __cplusplus extern "C" { ... } #endif` (sem `std::vector`, referências, templates ou *overloads*).

4. **Python preservando `solution.py` + `main.py`:**
   - Em vez de concatenar (o que quebraria `import solution` / `from solution import ...`), o `scripts/py/compile.sh` copia o arquivo do aluno para `solution.py`, materializa `src/main.py` como `__judge_main.py` e imprime `BIN=__judge_main.py` — mantendo semântica idêntica ao `dsct`.

5. **Java e Rust fora do escopo por agora:**
   - Embora o `mojtools/fn/` tenha templates para `java` e `rs`, o próprio `dsct` atualmente **não** define convenção de arquivos nem etapa de compilação de *grader* para essas linguagens (apenas C/C++ com `grader.cpp` + `grader.h` e Python com `main.py`).
   - Se o `dsct` passar a suportar *grader* em Java/Rust no futuro, basta definir a convenção local em `compiler.py`/`toolchain.py` (ex.: `src/Judge.java` chamando `Main.<funcao>(...)` e `src/grader.rs` com `include!("solution.rs")`) e adicionar `_render_java_grader_compile_sh` / `_render_rs_grader_compile_sh` em `adjust_grader()` seguindo o mesmo padrão.

6. **Erros explícitos em vez de pacotes quebrados:**
   - `interactive = true` e `grader = true` juntos → aborta com `error_log` (incompatibilidade de slots no MOJ).
   - `grader = true` sem `src/grader.cpp` e sem `src/main.py` (ou sem nenhum driver gerado) → aborta com `error_log`.

7. **`SAMPLE=no` automático quando `build.io_samples == 0`:**
   - Problemas `grader` normalmente usam `io_samples = 0`. Em `render_moj_conf()`, se `moj_config.sample` não estiver definido explicitamente no `problem.json` e `build.io_samples == 0`, é emitido `SAMPLE=no` automaticamente no `conf`.

8. **Sentinela anti-IO (`424242`) opcional:**
   - A sentinela sugerida pela documentação do MOJ é uma convenção de autoria, não uma exigência do juiz. O `dsct` **não** altera `input/*`; quem quiser usá-la pode incluí-la diretamente no próprio `grader.cpp` e nos casos de teste.

---

## 3. Comandos da CLI `moj` para verificar após a conversão

```bash
dsct convert_to moj <grader_problem_dir> -o <moj_pkg_dir>
moj test <moj_pkg_dir> --run
moj push <moj_pkg_dir>
moj validate <problem_id>
```
