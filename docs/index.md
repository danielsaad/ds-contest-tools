# DS Contest Tools

Bem-vindo à documentação do **DS Contest Tools** (`dsct`), uma ferramenta de linha de comando para preparação de problemas e maratonas de programação competitiva baseada na biblioteca [`testlib`](https://github.com/MikeMirzayanov/testlib).

Com ela você pode estruturar problemas (comuns, com *grader* ou interativos), validar e testar `validator` e `checker`, compilar e julgar soluções em até **10 linguagens** sem depender de `make`, gerar cadernos em PDF em **4 formatos LaTeX** e exportar pacotes para **BOCA**, **Polygon**, **SQTPM** e **MOJ**.

## Por onde começar

- [Visão Geral](overview.md) — pré-requisitos, linguagens suportadas, tipos de problemas, estrutura do `problem.json` e testes unitários.
- [Fluxo de Execução](workflow.md) — o que acontece por baixo dos panos em `init`, `test` e `build` (incluindo testes manuais, `input/`, `output/` e `bin/`).
- [Instalação](installation.md) — instalação via `pip`, execução direta do repositório e instalação a partir do código-fonte.
- [Comandos](commands.md) — referência completa de `init`, `build`, `test`, `contest`, `convert_to`, `convert_from`, `set_keys`, `clean` e `update`.
- [Problemas Grader](grader-guide.md) e [Problemas Interativos](interactive-guide.md) — guias passo a passo com exemplos completos em C++, C e Python.
- [Notas de versão](release-notes.md) — histórico de mudanças de cada lançamento.
- [Documentação Técnica](documentation.md) — arquitetura dos diretórios, módulos e parsers.
- [Contribuindo](contributing.md), [Diretrizes de Pull Requests](pull-requests.md) e [Processo de Lançamento](release-process.md).

## Suporte e assistência

Se encontrar algum bug ou quiser sugerir melhorias, abra uma issue no [repositório do GitHub](https://github.com/danielsaad/ds-contest-tools/issues). Para dúvidas diretas, entre em contato pelos emails:

- `danielsaad@ifb.edu.br`
- `matheusloiolapinto@gmail.com`
- `leonamknupp@hotmail.com`

## Contribua e colabore

Sugestões, correções de bugs e novas funcionalidades são sempre bem-vindas! Confira as [diretrizes de contribuição](contributing.md) e de [Pull Requests](pull-requests.md).
