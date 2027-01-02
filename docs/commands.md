# Comandos

Referência completa dos comandos e opções da CLI `dsct`.

## Opções globais

Uso: `dsct [-h] [-v] <comando> ...`

- **-h, --help**: Exibe a ajuda geral ou de um subcomando específico (`dsct <comando> --help`).
- **-v, --version**: Exibe a versão instalada do `ds-contest-tools`.

---

## `init`

Inicializa um problema com os arquivos, templates e diretórios boilerplate (`src/`, `statement/`, `input/`, `output/`, `tests/manual/{samples,hidden}`, `tests/validator/{valid,invalid}`, `tests/checker/{ok,wa,pe,fail}` e `problem.json` com a versão atual do pacote).

Uso: `dsct init [-i] [-g] <problem_dir>`

Opções:

- **-i, --interactive**: Inicializa um problema interativo, criando `src/interactor.cpp`, `statement/interactor.tex` e os arquivos `.interactive` de exemplo em `input/` e `output/`.
- **-g, --grader**: Inicializa um problema com *grader*, mantendo `src/grader.cpp` e `src/grader.h`.

---

## `build`

Compila os fontes (via sistema de build integrado com cache incremental em `bin/.build_manifest.json`), executa testes unitários opcionais, gera e valida os casos de teste, produz saídas com `main_ac`, verifica as soluções com o *checker* e gera os PDFs.

As opções não informadas na linha de comando herdam os valores da seção `build` do `problem.json` (por exemplo, `run_all_solutions`, `cpu_count` e `pdf_format`).

Uso: `dsct build [opções] <problem_dir>`

Opções de modo (mutuamente exclusivas):

- **-a, --all**: Executa todas as soluções declaradas em `problem.json`.
- **-s, --specific `<solucao>`**: Executa apenas a solução especificada (nome completo do arquivo em `src/`, ex.: `sol.cpp` ou `sol.py`).
- **-p, --pdf**: Gera apenas os PDFs do problema.
- **-i, --io**: Gera apenas os arquivos de entrada e saída do problema.

Outras opções:

- **-c, --cpu-count `<qtde-threads>`**: Define a quantidade de *threads* usadas na execução das soluções. Padrão: `build.cpu_count` do `problem.json` (`0` = 70% das *threads* disponíveis).
- **-nv, --no-validator**: Pula a validação dos casos de teste em `input/`.
- **-nvt, --no-validator-tests**: Pula os testes unitários do `validator` em `tests/validator/`.
- **-ng, --no-generator**: Pula a execução do gerador (`src/script.sh`), preservando casos de teste já existentes em `input/`.
- **-no, --no-output**: Pula a geração dos arquivos de saída em `output/`.
- **-nc, --no-checker**: Pula a execução e verificação das soluções.
- **-nct, --no-checker-tests**: Pula os testes unitários do `checker` em `tests/checker/`.
- **-ngvoc**: Compila apenas os executáveis e gera os PDFs (equivalente a pular gerador, validador, saídas e checker).
- **-lc, --latex-class `<formato>`**: Define o formato LaTeX do PDF. Valores aceitos: `ds-contest-tools` (padrão, usa `maratona.cls`), `polygon`, `atcoder` e `icpc`. Padrão: `build.pdf_format` do `problem.json` ou `ds-contest-tools`.
- **--page-numbers**: Numera as páginas dos PDFs no rodapé (`Página X de Y`, ou `Page X of Y` no formato `polygon`).
- **--limits**: Força a exibição dos limites de tempo e memória no cabeçalho do PDF (por padrão, `DEFAULT_PDF_OPTIONS['display_limits']` já é `True`).
- **--debug**: Compila os executáveis em modo debug nos mesmos caminhos em `bin/` (sem criar `bin/debug/`). O manifesto `bin/.build_manifest.json` detecta automaticamente a troca entre `release` e `--debug` e recompila apenas o necessário.

### Flags de compilação (`build.compiler_flags`)

O `problem.json` inicializado pelo `dsct init` inclui a chave opcional `build.compiler_flags`:

```json
"compiler_flags": {
    "c": [],
    "cpp": [],
    "java": [],
    "kt": [],
    "rs": [],
    "go": [],
    "pas": [],
    "hs": []
}
```

Quando uma lista em `build.compiler_flags` está **preenchida**, ela é passada exatamente como está, **substituindo** as flags padrão da linguagem. Apenas quando a lista está vazia (ou ausente em problemas antigos) são usadas as flags padrão:

- `c` / `cpp`: `-Wall -O2` (release) / `-Wall -g` (debug)
- `java`: nenhuma (release) / `-g` (debug)
- `kt`: nenhuma (release/debug)
- `rs`: `-O` (release) / `-g` (debug)
- `go`: nenhuma (release) / `-gcflags=all=-N -l` (debug)
- `pas` / `hs`: `-O2` (release) / `-g` (debug)

Para C e C++, flags de linker iniciadas por `-l` (como `-lm`) são posicionadas automaticamente após os arquivos-fonte. Na compilação sob demanda do `checker-boca`, as flags `-static` e `-DBOCA_SUPPORT` são sempre mantidas.

---

## `test`

Compila os binários necessários e executa os testes unitários opcionais de `validator` e/ou `checker` localizados em `tests/`.

Uso: `dsct test [--validator | --checker] [--debug] <problem_dir>`

Opções:

- **--validator**: Executa apenas os testes unitários do `validator` (`tests/validator/{valid,invalid}/`).
- **--checker**: Executa apenas os testes unitários do `checker` (`tests/checker/{ok,wa,pe,fail}/`).
- **--debug**: Compila os executáveis necessários em modo debug.

---

## `contest`

Gera um diretório de maratona a partir de *n* problemas, produzindo o caderno em PDF (`maratona.pdf` e `tutoriais.pdf`, quando houver), pacotes BOCA e/ou cópias organizadas de entrada/saída.

Uso: `dsct contest [opções] <problem_dir [problem_dir...]> <contest_dir>`

Opções:

- **-p, --pdf**: Gera apenas os PDFs da maratona.
- **-i, --io**: Gera apenas os arquivos de entrada/saída dos problemas da maratona.
- **--author**: Força a exibição do nome do autor no cabeçalho dos PDFs.
- **--no-event**: Omite o nome do evento (`problem.event`) no cabeçalho dos PDFs da maratona e dos pacotes BOCA.
- **--page-numbers**: Numera as páginas dos PDFs da maratona (numeração contínua) e dos pacotes BOCA (numeração individual por problema).
- **--limits**: Força a exibição dos limites de tempo e memória no cabeçalho dos PDFs.
- **-nv, --no-verify**: Não verifica nem recompila automaticamente problemas com `input/` ou `output/` ausentes antes de gerar a maratona.
- **-lc, --latex-class `<formato>`**: Define o formato LaTeX dos PDFs (`ds-contest-tools`, `polygon`, `atcoder` ou `icpc`).

---

## `convert_to`

Converte um problema para um dos formatos suportados:

- **`boca`**: Gera o pacote compactado `.zip` pronto para importação no BOCA (compilando `bin/checker-boca` sob demanda para problemas não-interativos).
- **`polygon`**: Envia o problema para o Polygon via API (atualizando metadados, enunciado, arquivos-fonte, soluções, casos de teste e script gerador).
- **`sqtpm`**: Exporta o problema no formato SQTPM em um novo diretório.
- **`moj`**: Exporta o problema no formato MOJ (gera `docs/enunciado.md` via `pandoc` com filtro Lua embutido, convertendo figuras `.pdf` referenciadas no enunciado para `.png` via `pdftoppm`, `conf` a partir da seção `moj_config` do `problem.json` com `SAMPLE=no` automático quando `io_samples == 0`, testes sem duplicação de `sample*`, adapta `src/checker.cpp` via CLI `moj`, gera `scripts/{c,cpp,py}/compile.sh` e `FUNCTION_LANGS` para problemas `grader`, empacota `src/interactor.cpp` para problemas interativos via `moj interactive` preservando o checker com `--keep-compare` e cria/atualiza `.moj-id`). Requer `pandoc` no `PATH`, a CLI `moj` (resolvida por `--moj-bin` > `MOJ_BIN` > `PATH`) e `pdftoppm` (`poppler-utils`) quando houver figuras `.pdf` no enunciado. Veja [Problemas Interativos no MOJ](moj-interactive.md) e [Problemas `grader` no MOJ](moj-grader.md).

Uso: `dsct convert_to [-o <diretorio_ou_id>] [-m] [--moj-bin <caminho>] {boca,polygon,sqtpm,moj} <problem_dir>`

Opções:

- **-o, --output_dir `<destino>`**: Diretório de saída para o problema convertido ou ID do problema no Polygon (salvo no `problem.json` para envios futuros). Por padrão, salva no próprio diretório do problema (exceto `polygon`, que envia online).
- **-m, --manual_tests**: Envia os casos de teste para o Polygon manualmente, sem usar o script gerador.
- **--moj-bin `<caminho>`**: Caminho para o binário da CLI `moj` (sobrescreve a variável de ambiente `MOJ_BIN` e o `PATH`).

---

## `convert_from`

Converte um problema externo para o formato da ferramenta.

- **`polygon`**: Baixa o pacote Linux mais recente do Polygon (usando a API) ou lê um pacote local e o converte para o formato `ds-contest-tools`.

Uso: `dsct convert_from [-l] {polygon} <problem_dir> <package_dir>`

Opções:

- **-l, --local**: Converte um pacote local do Polygon (`FULL` ou `STANDARD`) sem consultar a API. Nesse modo, informe o caminho do pacote em `<package_dir>` e renomeie os arquivos de origem para o padrão da ferramenta (`validator.cpp`, `checker.cpp` e `interactor.cpp`).

---

## `set_keys`

Configura e armazena localmente as chaves de API do Polygon (`api_key` e `secret_key`) em `~/.config/ds-contest-tools/secrets.json` (respeitando `XDG_CONFIG_HOME`, com permissões `0700`/`0600`), usadas nos comandos `convert_to polygon` e `convert_from polygon`.

Uso: `dsct set_keys`

---

## `clean`

Remove o diretório `bin/` com todos os executáveis compilados e o manifesto `bin/.build_manifest.json`.

Uso: `dsct clean <problem_dir>`

---

## `update`

Consulta o PyPI (ignorando o cache local) e atualiza o `ds-contest-tools` no ambiente Python ativo via `pip` ou `pipx`. Quando instalado em modo editável (`pip install -e .`), exibe aviso orientando a atualizar o repositório com `git pull`.

Uso: `dsct update`

> **Verificação automática:** antes dos demais comandos, a CLI verifica se há versão mais nova no PyPI usando cache local de 24h (`~/.cache/ds-contest-tools/version_check.json`) com timeout curto (`1,5s`) e falha silenciosa quando offline. Para desativar, defina `DSCT_NO_UPDATE_CHECK=1` (também é ignorada automaticamente quando `CI=true` ou em saídas não-TTY).
