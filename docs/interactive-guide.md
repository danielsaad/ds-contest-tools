# Guia Passo a Passo: Criando um Problema Interativo

Neste tipo de problema, a solução do competidor **conversa em tempo real** com o **interator** do autor via `stdin`/`stdout`.

O exemplo abaixo é uma **busca binária contínua** ("Encontre o número real $x$"): o competidor deve descobrir um número real secreto $x \in [0, 10^9]$ com erro absoluto ou relativo $\le 10^{-6}$, em até $Q$ consultas. Ele mostra de forma clara o papel separado de **`src/interactor.cpp`** (protocolo de comunicação) e **`src/checker.cpp`** (critério de tolerância em ponto flutuante).

---

## 1. Inicialize o problema

```bash
dsct init -i encontre-x
```

O comando cria o esqueleto padrão com `"interactive": true` no `problem.json` e mantém os arquivos específicos de problemas interativos:

```text
encontre-x/
├── problem.json
├── input/
│   ├── 1.interactive       # exemplo de interação exibido no enunciado
│   └── 1                   # caso real (secreto): ex. "3.1415926535 60"
├── output/
│   └── 1.interactive       # saída de exemplo exibida no enunciado
├── statement/
│   └── interactor.tex      # seção "Interação" do enunciado
└── src/
    ├── interactor.cpp      # conduz as perguntas e grava a resposta final em tout
    ├── checker.cpp         # valida tout com tolerância de ponto flutuante (testlib)
    ├── ac.cpp              # solução modelo em C++
    ├── ac.c                # solução modelo em C (opcional)
    └── ac.py               # solução modelo em Python (opcional)
```

---

## 2. Protocolo e entrada secreta

- **Entrada (`input/1`):** `x max_q` (ex.: `3.1415926535 60`).
- **Comunicação:**
  1. O interator envia `max_q` (número máximo de consultas).
  2. A solução pode perguntar até `max_q` vezes: `? y` (com $0 \le y \le 10^9$).
     - O interator responde `>` (se $x > y$), `<` (se $x < y$) ou `=` (se $|x - y| \le 10^{-9}$).
  3. Ao terminar, a solução envia `! y` (palpite final) e encerra.
  4. O interator grava `y` em `tout` e sai com código `0`.

> **Regra de ouro (flush):** em problemas interativos, a solução **precisa descarregar o buffer de saída** após cada linha (`std::endl` / `std::flush` em C++, `fflush(stdout)` em C, `flush=True` em Python, `System.out.flush()` em Java/Kotlin). Sem *flush*, os dois processos ficam esperando um pelo outro até dar *Time Limit Exceeded*.

---

## 3. Escreva o interator (`src/interactor.cpp`)

O `interactor.cpp` cuida **apenas do protocolo** (contar consultas, responder `<`/`>`/`=`, rejeitar comandos inválidos) e grava o palpite final em `tout`:

```cpp
#include "testlib.h"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    registerInteraction(argc, argv);

    double x = inf.readDouble();
    int max_q = inf.readInt();

    // Envia o limite de consultas para a solução
    std::cout << max_q << std::endl;

    int queries = 0;
    while (true) {
        std::string cmd = ouf.readToken();
        if (cmd == "?") {
            queries++;
            if (queries > max_q) {
                quitf(_wa, "excedeu o limite de %d consultas", max_q);
            }
            double y = ouf.readDouble(0.0, 1e9, "y");
            if (std::fabs(x - y) <= 1e-9) {
                std::cout << "=" << std::endl;
            } else if (x > y) {
                std::cout << ">" << std::endl;
            } else {
                std::cout << "<" << std::endl;
            }
        } else if (cmd == "!") {
            double ans_sol = ouf.readDouble(0.0, 1e9, "resposta");
            // Grava a resposta final para o checker.cpp validar
            tout << std::fixed << std::setprecision(12) << ans_sol << '\n';
            tout.flush();
            return 0;
        } else {
            quitf(_wa, "comando invalido: '%s' (esperado '?' ou '!')", cmd.c_str());
        }
    }
}
```

> **Dica:** no `dsct`, `std::cout << ... << std::endl;` já faz o `flush` automaticamente. Se usar `'\n'`, lembre de chamar `std::cout.flush()`.

---

## 4. Escreva o checker (`src/checker.cpp`)

Quando o `interactor.cpp` sai com código `0`, o `dsct` executa o `src/checker.cpp` passando o arquivo `tout` como `ouf`. Aqui isolamos a regra de tolerância em ponto flutuante com `doubleCompare` do `testlib`:

```cpp
#include "testlib.h"

static constexpr double EPS = 1e-6;

int main(int argc, char* argv[]) {
    registerTestlibCmd(argc, argv);

    double esperado = inf.readDouble();
    double obtido = ouf.readDouble();

    if (!doubleCompare(esperado, obtido, EPS)) {
        quitf(_wa, "esperado %.10f, obtido %.10f", esperado, obtido);
    }
    quitf(_ok, "resposta dentro da tolerancia (eps=%.1e)", EPS);
}
```

*(Note como separar `interactor.cpp` e `checker.cpp` deixa cada arquivo focado em uma única responsabilidade — e ainda permite testar o checker isoladamente em `tests/checker/`.)*

---

## 5. Escreva as soluções do autor

### `src/ac.cpp`

```cpp
#include <iomanip>
#include <iostream>
#include <string>

int main() {
    int max_q;
    if (!(std::cin >> max_q)) return 0;

    double lo = 0.0, hi = 1e9;
    for (int i = 0; i < max_q; i++) {
        double mid = (lo + hi) / 2.0;
        std::cout << "? " << std::fixed << std::setprecision(10) << mid << std::endl;

        std::string resp;
        if (!(std::cin >> resp)) return 0;
        if (resp == "=") {
            lo = hi = mid;
            break;
        } else if (resp == ">") {
            lo = mid;
        } else {
            hi = mid;
        }
    }

    std::cout << "! " << std::fixed << std::setprecision(10) << (lo + hi) / 2.0 << std::endl;
    return 0;
}
```

### `src/ac.c`

```c
#include <stdio.h>

int main(void) {
    int max_q;
    if (scanf("%d", &max_q) != 1) return 0;

    double lo = 0.0, hi = 1e9;
    char resp[4];
    for (int i = 0; i < max_q; i++) {
        double mid = (lo + hi) / 2.0;
        printf("? %.10f\n", mid);
        fflush(stdout);

        if (scanf("%3s", resp) != 1) return 0;
        if (resp[0] == '=') {
            lo = hi = mid;
            break;
        } else if (resp[0] == '>') {
            lo = mid;
        } else {
            hi = mid;
        }
    }

    printf("! %.10f\n", (lo + hi) / 2.0);
    fflush(stdout);
    return 0;
}
```

### `src/ac.py`

```python
import sys


def main() -> None:
    line = sys.stdin.readline()
    if not line:
        return
    max_q = int(line)

    lo, hi = 0.0, 1e9
    for _ in range(max_q):
        mid = (lo + hi) / 2.0
        print(f"? {mid:.10f}", flush=True)

        resp = sys.stdin.readline().strip()
        if not resp:
            return
        if resp == "=":
            lo = hi = mid
            break
        elif resp == ">":
            lo = mid
        else:
            hi = mid

    print(f"! {(lo + hi) / 2.0:.10f}", flush=True)


if __name__ == "__main__":
    main()
```

---

## 6. Configure o `problem.json`

Principais campos:

```json
{
    "problem": {
        "title": "Encontre X",
        "time_limit": 1.0,
        "memory_limit_mb": 256,
        "interactive": true,
        "grader": false
    },
    "build": {
        "io_samples": 0
    },
    "solutions": {
        "main_ac": "ac.cpp",
        "alternative_ac": ["ac.c", "ac.py"],
        "wrong_answer": [],
        "time_limit": []
    }
}
```

- Os arquivos `input/1.interactive` e `output/1.interactive` descrevem apenas a interação exibida no enunciado (são ignorados pelo julgamento e pela exportação de testes no MOJ).
- Como este exemplo usa `tout` + `checker.cpp`, ao rodar `dsct convert_to moj` o `dsct` preserva automaticamente o comparador de `checker.cpp` usando `--keep-compare`.

---

## 7. Compile, teste e exporte para o MOJ

```bash
# Compilar e julgar localmente no dsct (valida ac.cpp, ac.c e ac.py)
dsct build encontre-x

# Exportar para o formato MOJ (gera arbitro.cpp, driver interativo e mantém checker.cpp)
dsct convert_to moj encontre-x -o encontre-x-moj
```

> **Compatibilidade com o MOJ:**
> - O `mojtools/interactive/prep.sh` compila `scripts/arbitro.cpp` com **`-std=gnu++17 -static`**, portanto evite recursos exclusivos de C++20 no `src/interactor.cpp`.
> - Em soluções Java/Kotlin, avise no `statement/interactor.tex` para chamar `System.out.flush()` a cada resposta (a JVM ignora `stdbuf -oL`).

Veja os detalhes técnicos da conversão em [Problemas Interativos no MOJ](moj-interactive.md).
