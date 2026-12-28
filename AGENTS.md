# AGENTS.md

Instruções e convenções para agentes de IA que trabalham neste repositório (`ds-contest-tools`).

## Regra Obrigatória: Atualização do `CHANGELOG.md` antes de qualquer commit

> **PROIBIDO realizar qualquer `git commit` sem antes atualizar o [`CHANGELOG.md`](CHANGELOG.md).**

- **Toda alteração commitada** deve ser registrada no `CHANGELOG.md`, nem que seja na seção `## [Não lançado]`.
- Antes de executar `git commit`, verifique `git diff --cached` (ou `git status`) e confirme que `CHANGELOG.md` foi modificado e incluído no stage do commit.
- Se não houver uma seção `## [Não lançado]` no topo (logo após o bloco de comentário HTML inicial), crie-a antes de adicionar a entrada.
- Siga o formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) já usado no arquivo:
  - Categorias (nível 3, use apenas as relevantes): `### Adicionado`, `### Modificado`, `### Descontinuado`, `### Removido`, `### Corrigido`, `### Segurança`.
  - Seja objetivo e cite os arquivos/funções afetados quando ajudar na clareza.
- Ao preparar um lançamento (release/tag), mova os itens de `## [Não lançado]` para uma nova seção `## [X.Y.Z] - DD/MM/AAAA` seguindo [Versionamento Semântico](https://semver.org/lang/pt-BR/).
- Caso o usuário peça para commitar alterações que ainda não estão no `CHANGELOG.md`, **atualize o `CHANGELOG.md` primeiro** (ou interrompa e avise) — nunca ignore esta regra.

## Regra Obrigatória: Atualização da Documentação a cada Release

> **PROIBIDO abrir PR de release (`Release vX.Y.Z`) ou lançar nova tag sem antes revisar e atualizar a documentação.**

- Sempre que uma nova versão (`vX.Y.Z`) for preparada, execute esta checklist **antes** de finalizar o PR de release:
  1. **Sincronizar [`docs/release-notes.md`](docs/release-notes.md)** com a nova seção `## [X.Y.Z] - DD/MM/AAAA` do [`CHANGELOG.md`](CHANGELOG.md).
  2. **Revisar [`README.md`](README.md) e `docs/`** (`commands.md`, `overview.md`, `documentation.md`, `installation.md`, `index.md`) verificando se novos subcomandos, flags, linguagens, formatos, chaves de `problem.json` ou mudanças de comportamento introduzidas desde a tag anterior estão refletidos corretamente.
  3. **Seguir o fluxo de [`docs/release-process.md`](docs/release-process.md):** criar a branch `release/vX.Y.Z` a partir da `master` (nunca commitar a release direto na `master`) e abrir PR com título `Release vX.Y.Z` para que o CI valide o `CHANGELOG.md`, crie a tag `vX.Y.Z` e publique no PyPI automaticamente.
- Caso o usuário peça para lançar uma release e a documentação esteja desatualizada em relação às mudanças de `## [Não lançado]`, **atualize a documentação (e `docs/release-notes.md`) antes de abrir o PR de release**.

## Estrutura do Projeto

- `ds_contest_tools/` — pacote principal Python (`requires-python >= 3.10`, CLI `dsct = ds_contest_tools:main`).
  - `parsers/` — subcomandos da CLI (`init`, `build`, `test`, `clean`, `contest`, `convert`, `set_keys`, etc.).
  - `models/` — modelos de dados (`problem.py`, `solution.py`, `build_options.py`, `statistics.py`, `tests.py`).
  - `languages.py` e `compiler.py` — registry declarativo de linguagens e sistema de build integrado (sem dependência de `make`, com manifesto incremental `bin/.build_manifest.json`).
  - `toolchain.py` — inicialização e pipeline de build do problema (`init_problem()`, geração de saídas, etc.).
  - `checker.py` — execução de soluções, interatores e resumo no CLI (`print_cli_summary`, `solution_status`, `run_binary`).
  - `unit_tests.py` — testes unitários opcionais para `validator` e `checker`.
  - `util/` — utilitários (`fileutils.py`, `htmlutils.py`, `jsonutils.py`, `latexutils.py`, `pdfutils.py`, `utils.py`).
  - `files/` — templates embutidos (`problem.json`, classes LaTeX, scripts BOCA/SQTPM e `src/testlib.h`).
- `docs/` e `mkdocs.yml` — documentação do projeto.
- `pyproject.toml` — empacotamento com `setuptools` e versionamento dinâmico via `setuptools-scm` (tags `vX.Y.Z`).

## Convenções de Código e Git

- **Idioma:** documentação, `CHANGELOG.md` e mensagens de commit em **português (pt-BR)**.
- **Mensagens de commit:** use o padrão Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `release:`, etc.), em português.
- **Co-autoria do agente nos commits:** todo commit realizado pelo agente deve incluir o trailer `Co-authored-by: Google Antigravity <antigravity@google.com>` no rodapé da mensagem (separado por uma linha em branco).
- **Versionamento:** não altere manualmente `ds_contest_tools/_version.py`; ele é gerado automaticamente pelo `setuptools-scm` a partir das tags Git (`^v(?P<version>.*)$`).
- **Multiprocessing:** o projeto usa semântica `spawn`. Evite depender de singletons herdados ou métodos privados com name-mangling (`__metodo`) em alvos serializados via `pickle`.
- **Segurança:** nunca faça commit de credenciais/chaves locais (como `secrets.json`) nem de artefatos temporários de build/logs (`debug.log`, `tool.log`).
