# Problemas Interativos no MOJ (`dsct convert_to moj`)

Este documento registra as decisões de arquitetura tomadas para suportar a exportação de problemas interativos baseados em `testlib.h` (`src/interactor.cpp`) do `dsct` para o formato **MOJ** (`mojtools/interactive`).

Para um exemplo completo passo a passo (busca binária contínua com `interactor.cpp` + `checker.cpp` usando `doubleCompare`), veja o [Guia Passo a Passo: Criando um Problema Interativo](interactive-guide.md).

---

## 1. Diferença de Arquitetura: `dsct` vs MOJ

### Como o `dsct` (Polygon / `testlib`) funciona

No `dsct`, o julgamento de um problema interativo é um **pipeline em duas etapas**:

```text
                    stdin / stdout (pipes)
  ┌────────────┐ ◄──────────────────────────► ┌────────────┐
  │  solução   │                              │ interactor │
  └────────────┘                              │  (testlib) │
                                              └─────┬──────┘
                                                    │ 1) código de saída (0 = ok, ≠0 = WA/PE/FAIL)
                                                    │ 2) arquivo opcional: tout (argv[2])
                                                    ▼
                                            se exit ≠ 0  ──► WA / PE / FAIL
                                            se exit == 0 ──► executa checker.cpp(in, tout, ans)
```

- O `interactor.cpp` pode:
  - **Caso 1:** decidir AC/WA diretamente (`quitf(_ok, ...)` / `quitf(_wa, ...)`) e deixar `tout` vazio; ou
  - **Caso 2:** gravar uma saída/transcrição em `tout` (`argv[2]`) e deixar o `src/checker.cpp` compará-la com `output/N`.
- Em `ds_contest_tools/checker.py`, o `checker.cpp` sempre roda quando o `interactor` termina com código `0`.

### Como o MOJ (`mojtools/interactive`) funciona

O driver interativo do MOJ (`mojtools/interactive/run.sh` + `prep.sh` + `compare.sh`) foi projetado para um modelo de **etapa única**:

```text
                    stdin / stdout (FIFOs)
  ┌────────────┐ ◄──────────────────────────► ┌────────────┐
  │  solução   │                              │  arbitro   │
  └────────────┘                              └─────┬──────┘
                                                    │ 1) exit deve ser SEMPRE 0
                                                    │ 2) última linha do stderr (ou /tmp/out)
                                                    ▼
                                            compare.sh lê /tmp/out:
                                              • vazio       ──► UE (erro do juiz)
                                              • "WRONG ..." ──► WA
                                              • outro texto ──► AC
```

| Aspecto | `dsct` / `testlib` | MOJ (`mojtools/interactive`) |
|---|---|---|
| **Quem decide AC/WA?** | `interactor.cpp` (exit code) **e opcionalmente** `checker.cpp` | Apenas `arbitro` (última linha do `stderr`) |
| **Como WA é sinalizado?** | `exit(1)` + `wrong answer ...` | `exit(0)` + última linha `WRONG <motivo>` |
| **Argumentos recebidos** | `<input> <output> [<answer>]` | Apenas `<input>` (`argv[1]`) |
| **Compilação / `testlib.h`** | `dsct` compila com `src/testlib.h` | `prep.sh` compila **um único arquivo** (`g++ -O2 -std=gnu++17 -static`, sem `-I` para `mojtools/testlib/`) |
| **Tratamento de `SIGPIPE`** | Tratado pelo SO / `testlib` | Regra 5½ recomenda `signal(SIGPIPE, SIG_IGN)` |

---

## 2. Como superamos essas diferenças

Nenhuma alteração é necessária no `src/interactor.cpp` nem no `src/checker.cpp` do problema. Durante `dsct convert_to moj`, o conversor monta uma ponte usando apenas mecanismos oficiais do `mojtools`:

```text
  MOJ executa: arbitro /tmp/in
               │
               ▼
  ┌──────────────────────────────────────────────────────────┐
  │ scripts/arbitro.cpp (wrapper gerado, processo pai)       │
  │   • signal(SIGPIPE, SIG_IGN)                             │
  │   • cria arquivo temporário: tout                        │
  │   • cria pipe para stderr e faz fork() ───────────┐      │
  │                                                   ▼      │
  │   ┌───────────────────────────────────────────────┐      │
  │   │ seu src/interactor.cpp (inalterado)           │      │◄──► solução (FIFOs stdin/stdout)
  │   │ + testlib.h inlineado                         │      │
  │   └───────────────────────┬───────────────────────┘      │
  │                           │ código de saída + stderr     │
  │   pai traduz o resultado:                                │
  │     • exit ≠ 0 (WA/PE)     ──► stderr: "WRONG <motivo>", exit 0
  │     • exit ≠ 0 (FAIL)/sinal──► exit 1 (UE)
  │     • exit 0 e tout != ∅   ──► copia tout para /tmp/out, exit 0
  │     • exit 0 e tout == ∅   ──► stderr: "__DSCT_INTERACTOR_OK__", exit 0
  └──────────────────────────────────────────────────────────┘
               │
               ▼
  scripts/compare.sh (wrapper via --keep-compare, roda no host):
    • vazio                    ──► exit 13 (UE)
    • "WRONG ..."              ──► exit 6  (WA)
    • "__DSCT_INTERACTOR_OK__" ──► exit 4  (AC)
    • outro conteúdo (tout)    ──► executa scripts/compare_checker.sh (moj checker)
```

---

## 3. Decisões de Projeto

1. **Inlining do `testlib.h` em `scripts/arbitro.cpp`:**
   - Embora o `mojtools` versione `mojtools/testlib/testlib.h` para `checker.cpp` e `validator.cpp`, o script `mojtools/interactive/prep.sh` faz bind apenas do arquivo único `scripts/arbitro.cpp` no `bwrap` e compila com `g++ -O2 -std=gnu++17 -static` sem flag `-I`.
   - Inlinear o `testlib.h` (removendo `#include "testlib.h"` do `interactor.cpp`) garante compilação autocontida e evita divergência de versão entre o `testlib.h` do problema e o do `mojtools`.
   - **TODO:** Remover o inlining de `testlib.h` quando versões futuras do MOJ (`mojtools/interactive/prep.sh`) passarem a compilar `scripts/arbitro.cpp` com `testlib.h` disponível no include path.
   - `#define main __dsct_interactor_main` é aplicado **após** o `testlib.h` e encerrado com `#undef main` **antes** do wrapper, para não afetar nenhum identificador fora do `interactor.cpp`.

2. **Wrapper com `fork()` (`ds_contest_tools/files/moj/arbitro_wrapper.cpp`):**
   - No `testlib`, `quitf(_wa, ...)` / `quitf(_pe, ...)` imprimem no `stderr` e chamam `exit()` diretamente, sem retornar ao chamador.
   - Com `fork()`, o processo filho herda os FIFOs `stdin`/`stdout` intactos enquanto seu `stderr` é capturado por pipe pelo processo pai, permitindo traduzir código de saída e mensagem para o contrato do MOJ (`WRONG ...` + `exit 0`, `__DSCT_INTERACTOR_OK__` + `exit 0`, ou `exit 1` para `FAIL`/sinal).
   - O arquivo temporário `tout` é sempre removido (`unlink`) ao final da execução.

3. **Preservação de `src/checker.cpp` com `--keep-compare`:**
   - `ds_contest_tools/moj.py` continua chamando `moj checker` normalmente quando `src/checker.cpp` existe.
   - Em seguida, move o `scripts/compare.sh` gerado para `scripts/compare_checker.sh`, instala um pequeno wrapper em `scripts/compare.sh` e chama `moj interactive <dir> <arbitro.cpp> --keep-compare`.
   - Assim, tanto o **Caso 1** (`tout` vazio) quanto o **Caso 2** (`tout` preenchido e validado pelo `checker.cpp`) funcionam automaticamente sem reescrever o problema.

4. **Chamada mínima ao `moj interactive`:**
   - Por padrão não são passados `--langs` nem `--score`: o `install-interactive.sh` cria symlinks para todas as linguagens suportadas pelo `mojtools` (uma linguagem sem o driver rodaria de forma não-interativa).

5. **Observações de compatibilidade:**
   - Como o `mojtools/interactive/prep.sh` compila com **`-std=gnu++17 -static`**, o `src/interactor.cpp` precisa ser compatível com C++17.
   - Em problemas interativos que aceitem Java/Kotlin, recomenda-se lembrar no enunciado de chamar `System.out.flush()` a cada resposta (a JVM ignora `stdbuf -oL`).

---

## 4. Comandos da CLI `moj` para verificar após a conversão

```bash
# 1. Converter (o install-interactive.sh já executa smoke test — procure "smoke OK")
dsct convert_to moj <problem_dir> -o <moj_pkg_dir>

# 2. Conferir ambiente local (mojtools e bwrap)
moj doctor

# 3. Executar soluções de referência localmente no sandbox do MOJ (requer bwrap)
moj test <moj_pkg_dir> --run

# 4. Enviar e validar/calibrar no juiz
moj push <moj_pkg_dir>
moj validate <problem_id>

# 5. Depurar uma solução no juiz real sem alterar estatísticas/histórico
moj testrun <problem_id> <moj_pkg_dir>/sols/good/<sol>
moj testrun <problem_id> <moj_pkg_dir>/sols/wrong/<sol>
```
