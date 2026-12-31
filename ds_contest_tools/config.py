import os

# Diretório raiz do projeto (ds-contest-tools)
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COMMON_LATEX_SUPPORT_FILES = ['dsct-common.sty']

LATEX_FORMATS = {
    'ds-contest-tools': {
        'class_file': 'maratona.cls',
        'support_files': [*COMMON_LATEX_SUPPORT_FILES],
    },
    'polygon': {
        'class_file': 'polygon.cls',
        'support_files': [*COMMON_LATEX_SUPPORT_FILES, 'olymp.sty'],
    },
    'atcoder': {
        'class_file': 'atcoder.cls',
        'support_files': [*COMMON_LATEX_SUPPORT_FILES],
    },
    'icpc': {
        'class_file': 'icpc.cls',
        'support_files': [*COMMON_LATEX_SUPPORT_FILES],
    },
}
LATEX_CLASSES = tuple(LATEX_FORMATS)
DEFAULT_LATEX_CLASS = 'ds-contest-tools'

DEFAULT_PDF_OPTIONS = {
    'display_author': True,
    'display_limits': True,
    'problem_label': '',
    'page_numbers': False,
    'pagination': None,
    'tutorial_pagination': None,
    'event': True,
    'latex_class': DEFAULT_LATEX_CLASS
}

IGNORED_DIRS = [
    'boca', 'assets', 'latex', 'moj'
]

""" Java definitions """
JAVA_INTERPRETER = 'java'
JAVA_FLAG = '-classpath'

""" Python3 definitions """
PYTHON3_INTERPRETER = 'python3'

""" Other language compilers and runtimes """
KOTLIN_COMPILER = 'kotlinc'
RUST_COMPILER = 'rustc'
GO_COMPILER = 'go'
FPC_COMPILER = 'fpc'
GHC_COMPILER = 'ghc'
NODE_INTERPRETER = 'node'


def custom_key(str: str) -> tuple:
    """Sorts a string by its length and lexicographical order.

    Args:
        str: A string to be sorted.

    Returns:
        A tuple consisting of the length of the string and the string in lowercase.
    """
    return +len(str), str.lower()
