# DS Contest Tools

[![PyPI](https://img.shields.io/pypi/v/ds-contest-tools)](https://pypi.org/project/ds-contest-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ds-contest-tools)](https://pypi.org/project/ds-contest-tools/)
[![Docs](https://img.shields.io/badge/docs-danielsaad.com-blue)](https://danielsaad.com/ds-contest-tools)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

Ferramentas de linha de comando (`dsct`) para preparação de problemas e maratonas de programação competitiva, por Daniel Saad.

Para guias detalhados e referência completa de comandos, acesse a [documentação](https://danielsaad.com/ds-contest-tools).

## Introdução

Inspirada na suíte `ejtools` (Prof. Edson Alves, UnB/FGA), a `ds-contest-tools` adota a biblioteca [`testlib`](https://github.com/MikeMirzayanov/testlib) (Codeforces / Mike Mirzayanov) para geração, validação, interação e correção de casos de teste.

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

## Pré-requisitos

- `python` >= 3.10
- `g++` >= 4.8 (para ferramentas `testlib` e soluções C++)
- `pdflatex` e `pdfjam` (para geração e junção de PDFs)
- `zip` (para empacotamento BOCA)
- Compiladores/interpretadores opcionais, exigidos apenas quando o problema tiver soluções na respectiva linguagem: `gcc` (C), `javac`/`java` (Java), `kotlinc`/`java` (Kotlin), `rustc` (Rust), `go` (Go), `node` (JavaScript), `fpc` (Pascal) e `ghc` (Haskell).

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

## Licença e citação

Este projeto é licenciado sob a **GNU General Public License v3.0 ou posterior (GPL-3.0-or-later)** — veja [LICENSE](LICENSE) para o texto integral.

Se você utilizar o `ds-contest-tools` em maratonas, disciplinas ou trabalhos acadêmicos, os metadados de citação estão disponíveis em [CITATION.cff](CITATION.cff) (ou pelo botão **Cite this repository** no GitHub).
- **Autor principal:** Daniel Saad Nogueira Nunes (IFB)
- **Colaboradores:** Matheus Loiola Pinto Curado Silva, Leonam Knupp
