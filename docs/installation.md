# Instalação

O `ds-contest-tools` requer **Python >= 3.10** em ambiente Unix/Linux. Confira também os [pré-requisitos](overview.md#pre-requisitos) de compiladores e LaTeX.

## Utilizando o `pip` (recomendado)

Para instalar a versão publicada no PyPI:

```bash
pip install ds-contest-tools
```

Após a instalação, o comando `dsct` ficará disponível no terminal. Verifique com:

```bash
dsct --version
```

## Instalação em modo desenvolvimento (editável)

Se você pretende modificar o código-fonte localmente e testar as mudanças imediatamente com o comando `dsct`:

```bash
git clone https://github.com/danielsaad/ds-contest-tools.git
cd ds-contest-tools
pip install -e .
```

## Executando direto do repositório clonado

Também é possível executar a CLI sem instalar o pacote utilizando `run.py`:

```bash
git clone https://github.com/danielsaad/ds-contest-tools.git
cd ds-contest-tools
python3 run.py build -a example
```

## Empacotando a partir do código-fonte

Para gerar e instalar a wheel localmente:

```bash
pip install build
git clone https://github.com/danielsaad/ds-contest-tools.git
cd ds-contest-tools
python3 -m build
pip install dist/ds_contest_tools-*.whl
```
