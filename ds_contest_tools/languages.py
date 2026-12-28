import os
from dataclasses import dataclass
from typing import Optional, Sequence

from .config import (
    JAVA_FLAG,
    JAVA_INTERPRETER,
    JAVA_VM_MEMORY_TEST_FOLDER,
    JAVA_VM_TEST_FILE,
    PYTHON3_INTERPRETER,
    PYTHON_VM_MEMORY_TEST_FILE_PATH,
)

CANONICAL_TOOLS: frozenset[str] = frozenset({'validator', 'checker', 'interactor'})
BOCA_CHECKER_NAME: str = 'checker-boca'
BOCA_CHECKER_FLAGS: tuple[str, ...] = ('-static', '-DBOCA_SUPPORT')


@dataclass(frozen=True)
class LanguageSpec:
    """Declarative specification for a supported programming language."""

    ext: str
    name: str
    compiler: Optional[str]
    interpreter: Optional[str]
    release_flags: tuple[str, ...]
    debug_flags: tuple[str, ...]
    needs_compile: bool


SUPPORTED_LANGUAGES: dict[str, LanguageSpec] = {
    'c': LanguageSpec(
        ext='c',
        name='C',
        compiler='gcc',
        interpreter=None,
        release_flags=('-Wall', '-O2'),
        debug_flags=('-Wall', '-g'),
        needs_compile=True,
    ),
    'cpp': LanguageSpec(
        ext='cpp',
        name='C++',
        compiler='g++',
        interpreter=None,
        release_flags=('-Wall', '-O2'),
        debug_flags=('-Wall', '-g'),
        needs_compile=True,
    ),
    'java': LanguageSpec(
        ext='java',
        name='Java',
        compiler='javac',
        interpreter=JAVA_INTERPRETER,
        release_flags=(),
        debug_flags=('-g',),
        needs_compile=True,
    ),
    'py': LanguageSpec(
        ext='py',
        name='Python 3',
        compiler=None,
        interpreter=PYTHON3_INTERPRETER,
        release_flags=(),
        debug_flags=(),
        needs_compile=False,
    ),
}


def split_source_name(filename: str) -> tuple[str, str]:
    """Split a source filename into ``(stem, ext)`` without the leading dot."""
    stem, ext = os.path.splitext(filename)
    return stem, ext.lstrip('.')


def get_language_spec(ext: str) -> Optional[LanguageSpec]:
    """Return the LanguageSpec for an extension (with or without leading dot)."""
    return SUPPORTED_LANGUAGES.get(ext.lstrip('.'))


def is_supported_extension(filename: str) -> bool:
    """Return whether a filename has a supported language extension."""
    _, ext = split_source_name(filename)
    return ext in SUPPORTED_LANGUAGES


def is_linker_flag(flag: str) -> bool:
    """Return whether a compiler flag is a linker library flag (e.g. ``-lm``)."""
    return flag.startswith('-l')


def split_compiler_flags(flags: Sequence[str]) -> tuple[list[str], list[str]]:
    """Split flags into ``(compile_flags, linker_flags)`` preserving order."""
    compile_flags: list[str] = []
    linker_flags: list[str] = []
    for flag in flags:
        if is_linker_flag(flag):
            linker_flags.append(flag)
        else:
            compile_flags.append(flag)
    return compile_flags, linker_flags


def get_artifact_dir(problem_dir: str, ext: str, root: bool = False) -> str:
    """Return the directory where the artifact for ``ext`` lives."""
    spec = get_language_spec(ext)
    if spec is None:
        raise ValueError(f'Unsupported language extension: {ext}')
    if not spec.needs_compile:
        return os.path.join(problem_dir, 'src')
    if root:
        return os.path.join(problem_dir, 'bin')
    return os.path.join(problem_dir, 'bin', spec.ext)


def get_artifact_path(problem_dir: str, filename: str, root: bool = False) -> str:
    """Return the expected artifact path for a source file."""
    stem, ext = split_source_name(filename)
    spec = get_language_spec(ext)
    if spec is None:
        raise ValueError(f'Unsupported language extension: {ext}')
    artifact_dir = get_artifact_dir(problem_dir, ext, root=root)
    if not spec.needs_compile:
        return os.path.join(artifact_dir, filename)
    if ext == 'java':
        return os.path.join(artifact_dir, f'{stem}.class')
    return os.path.join(artifact_dir, stem)


def build_compile_command(
    ext: str,
    sources: Sequence[str],
    output_path: str,
    output_dir: str,
    debug: bool = False,
    extra_flags: Sequence[str] = (),
    include_dirs: Sequence[str] = (),
    required_flags: Sequence[str] = (),
) -> list[str]:
    """Build the compiler command line for a target.

    When ``extra_flags`` is non-empty, it replaces the language's default
    release/debug flags. ``required_flags`` (e.g. BOCA flags) are always kept.
    """
    spec = get_language_spec(ext)
    if spec is None or not spec.needs_compile or spec.compiler is None:
        raise ValueError(f'Language extension is not compilable: {ext}')

    base_flags = tuple(extra_flags) if extra_flags else (spec.debug_flags if debug else spec.release_flags)
    combined_flags = (*base_flags, *required_flags)
    if ext in ('c', 'cpp'):
        compile_flags, linker_flags = split_compiler_flags(combined_flags)
        include_flags: list[str] = []
        for inc_dir in include_dirs:
            include_flags.extend(['-I', inc_dir])
        return [
            spec.compiler,
            *compile_flags,
            *include_flags,
            *sources,
            '-o',
            output_path,
            *linker_flags,
        ]
    if ext == 'java':
        return [
            spec.compiler,
            *combined_flags,
            '-d',
            output_dir,
            *sources,
        ]
    raise ValueError(f'Unsupported compilable language extension: {ext}')


def build_run_command(
    problem_dir: str,
    filename: str,
    *,
    exec_file_path: Optional[str] = None,
    source_path: Optional[str] = None,
) -> list[str]:
    """Build the command line used to execute a solution."""
    stem, ext = split_source_name(filename)
    spec = get_language_spec(ext)
    if spec is None:
        raise ValueError(f'Unsupported language extension: {ext}')

    if ext in ('c', 'cpp'):
        return [exec_file_path or get_artifact_path(problem_dir, filename)]
    if ext == 'java':
        class_dir = os.path.dirname(exec_file_path) if exec_file_path else get_artifact_dir(problem_dir, ext)
        return [spec.interpreter or JAVA_INTERPRETER, JAVA_FLAG, class_dir, stem]
    if ext == 'py':
        py_path = source_path or os.path.join(problem_dir, 'src', filename)
        return [spec.interpreter or PYTHON3_INTERPRETER, py_path]
    raise ValueError(f'Unsupported language extension: {ext}')


def get_vm_test_command(ext: str) -> Optional[list[str]]:
    """Return the VM baseline memory measurement command for ``ext``, if any."""
    clean_ext = ext.lstrip('.')
    if clean_ext in ('c', 'cpp'):
        return None
    if clean_ext == 'py':
        return [PYTHON3_INTERPRETER, PYTHON_VM_MEMORY_TEST_FILE_PATH]
    if clean_ext == 'java':
        return [JAVA_INTERPRETER, JAVA_FLAG, JAVA_VM_MEMORY_TEST_FOLDER, JAVA_VM_TEST_FILE]
    return None
