# Guia Passo a Passo: Criando um Problema `grader` (Submissão de Função)

Neste tipo de problema, o competidor implementa **apenas uma função** (sem `main`). Quem lê a entrada, chama a função e imprime o resultado é o **grader** do autor.

Abaixo está um exemplo completo e simples: **soma de dois números inteiros** (`soma(a, b)`), cobrindo **C++**, **C** e **Python**.

---

## 1. Inicialize o problema

```bash
dsct init -g soma
```

O comando cria o esqueleto padrão com `"grader": true` no `problem.json` e mantém os arquivos de grader em `src/`:

```text
soma/
├── problem.json
└── src/
    ├── grader.h        # declaração da função (interface entre grader e solução)
    ├── grader.cpp      # driver/main em C++ (papel do "main.cpp" no dsct)
    ├── ac.cpp          # solução modelo em C++ (a criar/editar)
    ├── ac.c            # solução modelo em C (opcional)
    ├── main.py         # driver/main em Python (opcional — não é criado pelo init)
    └── ac.py           # solução modelo em Python (opcional)
```

> **Importante:** no `dsct`, o arquivo que contém o `main` de C/C++ chama-se **`src/grader.cpp`** (não `main.cpp`). Já em Python, o driver chama-se **`src/main.py`**.

---

## 2. Declare a interface em `src/grader.h`

```c
#ifndef GRADER_H
#define GRADER_H

#ifdef __cplusplus
extern "C" {
#endif

int soma(int a, int b);

#ifdef __cplusplus
}
#endif

#endif
```

### Por que usar `extern "C"`?

No `dsct` (e na exportação para o MOJ), uma solução em C (`ac.c`) é compilada com **`gcc`**, enquanto o `grader.cpp` é compilado com **`g++`**, e os dois objetos são linkados juntos pelo **`g++`**.

O compilador C++ aplica ***name mangling*** (altera o nome interno do símbolo para codificar tipos/sobrecarga). Sem `extern "C"`, o `grader.cpp` procura por algo como `_Z4somaii`, enquanto o `ac.c` exporta apenas `soma` — causando erro de link (`undefined reference to 'soma(int, int)'`).

O bloco `#ifdef __cplusplus extern "C" { ... } #endif`:
- **Desativa o *name mangling*** quando compilado pelo `g++` (tanto em `grader.cpp` quanto em `ac.cpp`).
- **É ignorado** pelo `gcc` (que não entende `extern "C"` diretamente) ao compilar `ac.c`.

> **Atenção:** `extern "C"` não resolve *tudo* sozinho. Se você quiser aceitar soluções em C, a assinatura no `grader.h` precisa usar **apenas tipos compatíveis com C** (`int`, `long long`, `double`, ponteiros, `struct` simples). Recursos exclusivos de C++ (`std::vector`, `std::string`, referências `int&`, templates, sobrecarga) não funcionam com `extern "C"`.

---

## 3. Escreva o driver C/C++ em `src/grader.cpp`

Este é o arquivo que faz o papel de `main` para soluções em C e C++:

```cpp
#include "grader.h"
#include <iostream>

int main() {
    int a, b;
    if (std::cin >> a >> b) {
        std::cout << soma(a, b) << '\n';
    }
    return 0;
}
```

---

## 4. Escreva as soluções do autor (C++ e C)

Tanto o `dsct build` quanto os `compile.sh` gerados para o MOJ passam `-include grader.h` automaticamente ao compilar soluções em C e C++ (quando `src/grader.h` existe), então **incluir `#include "grader.h"` na solução é opcional** — desde que `grader.h` mantenha os *include guards* (`#ifndef GRADER_H ... #endif`).

### `src/ac.cpp` (somente a função)

```cpp
#include "grader.h" // opcional com -include grader.h

int soma(int a, int b) {
    return a + b;
}
```

### `src/ac.c` (somente a função)

```c
#include "grader.h" // opcional com -include grader.h

int soma(int a, int b) {
    return a + b;
}
```

---

## 5. Versão em Python (`src/main.py` e `src/ac.py`)

O `dsct init -g` **não** cria `src/main.py` automaticamente. Para suportar Python, crie os dois arquivos abaixo.

Na hora da execução, o `dsct` copia `src/main.py` e a solução `<sol>.py` para uma pasta temporária, **renomeia `<sol>.py` para `solution.py`** e executa `main.py`.

### `src/main.py` (o driver/grader em Python)

```python
import sys
from solution import soma


def main() -> None:
    data = sys.stdin.read().split()
    if len(data) >= 2:
        a, b = int(data[0]), int(data[1])
        print(soma(a, b))


if __name__ == "__main__":
    main()
```

### `src/ac.py` (somente a função)

```python
def soma(a: int, b: int) -> int:
    return a + b
```

---

## 6. Configure o `problem.json`

Principais campos para este exemplo:

```json
{
    "problem": {
        "title": "Soma (Grader)",
        "time_limit": 1.0,
        "memory_limit_mb": 256,
        "interactive": false,
        "grader": true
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

- `"io_samples": 0` é comum em problemas `grader`. Na exportação para o MOJ, isso também gera `SAMPLE=no` automaticamente no `conf` (a menos que você defina `"moj_config": { "sample": true }`).
- As linguagens liberadas em `FUNCTION_LANGS` no MOJ são inferidas automaticamente de `main_ac` + `alternative_ac` (neste caso: `c,cpp,py`), a menos que você defina `"moj_config": { "function_langs": [...] }` explicitamente.

---

## 7. Compile, teste e exporte para o MOJ

```bash
# Compilar e testar localmente no dsct (valida ac.cpp, ac.c e ac.py)
dsct build soma

# Exportar para o formato MOJ (gera scripts/{c,cpp,py}/compile.sh e conf)
dsct convert_to moj soma -o soma-moj
```

Veja os detalhes técnicos da conversão em [Problemas `grader` no MOJ](moj-grader.md).
