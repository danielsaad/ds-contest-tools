import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Optional

from .languages import (
    BOCA_CHECKER_FLAGS,
    BOCA_CHECKER_NAME,
    CANONICAL_TOOLS,
    SUPPORTED_LANGUAGES,
    build_compile_command,
    get_artifact_dir,
    get_artifact_path,
    get_intermediate_build_dir,
    get_language_spec,
    split_compiler_flags,
    split_source_name,
)
from .logger import debug_log, error_log, info_log
from .util.jsonutils import parse_json
from .util.utils import check_problem_metadata, verify_path

MANIFEST_FILENAME = '.build_manifest.json'
ON_DEMAND_KEYS = frozenset({os.path.join('bin', BOCA_CHECKER_NAME)})


@dataclass(frozen=True)
class BuildTarget:
    """Represents a single compilable target inside a problem directory."""

    key: str
    ext: str
    output_path: str
    output_dir: str
    cmd: list[str]
    deps: tuple[str, ...]
    source_label: str
    intermediate_dir: Optional[str] = None
    pre_cmds: tuple[tuple[str, ...], ...] = ()


def _sha256_file(path: str, cache: dict[str, str]) -> str:
    """Compute and cache the SHA-256 hex digest of a file."""
    if path not in cache:
        digest = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                digest.update(chunk)
        cache[path] = digest.hexdigest()
    return cache[path]


def _manifest_path(problem_dir: str) -> str:
    return os.path.join(problem_dir, 'bin', MANIFEST_FILENAME)


def load_manifest(problem_dir: str) -> dict:
    """Load the build manifest, returning an empty dict if missing or invalid."""
    path = _manifest_path(problem_dir)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_manifest(problem_dir: str, manifest: dict) -> None:
    """Atomically write the build manifest inside ``bin/``."""
    bin_dir = os.path.join(problem_dir, 'bin')
    os.makedirs(bin_dir, exist_ok=True)
    path = _manifest_path(problem_dir)
    fd, tmp_path = tempfile.mkstemp(dir=bin_dir, prefix='.build_manifest.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, sort_keys=True)
            f.write('\n')
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def _extract_solution_files(problem_json: dict) -> set[str]:
    """Return the set of all solution filenames declared in ``problem.json``."""
    result: set[str] = set()
    for value in problem_json.get('solutions', {}).values():
        if isinstance(value, str):
            if value:
                result.add(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and item:
                    result.add(item)
    return result


def _extract_generator_stems(src_dir: str) -> set[str]:
    """Return generator executable stems referenced by ``src/script.sh``."""
    script_path = os.path.join(src_dir, 'script.sh')
    if not os.path.isfile(script_path):
        return set()
    stems: set[str] = set()
    with open(script_path, 'r', encoding='utf-8') as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith('#'):
                continue
            token = os.path.basename(line.split()[0])
            stem, _ = split_source_name(token)
            if stem:
                stems.add(stem)
    return stems


def _extract_compiler_flags(problem_json: dict) -> dict[str, list[str]]:
    """Read and validate optional ``build.compiler_flags`` from ``problem.json``."""
    build_cfg = problem_json.get('build', {})
    raw_flags = build_cfg.get('compiler_flags', {}) if isinstance(build_cfg, dict) else {}
    if raw_flags is None:
        return {}
    if not isinstance(raw_flags, dict):
        error_log("Variable 'compiler_flags' in 'build' must be an object in problem.json.")
    flags_by_lang: dict[str, list[str]] = {}
    for lang, flags in raw_flags.items():
        if lang not in SUPPORTED_LANGUAGES:
            error_log(f"Unsupported language '{lang}' in 'build.compiler_flags' in problem.json.")
        if not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
            error_log(
                f"Variable 'compiler_flags.{lang}' in 'build' must be a list of strings in problem.json.")
        flags_by_lang[lang] = list(flags)
    return flags_by_lang


def discover_targets(
    problem_dir: str,
    problem_json: dict,
    no_checker: bool = False,
    debug: bool = False,
) -> list[BuildTarget]:
    """Discover all compilable targets for a problem using the hybrid ``bin/`` layout."""
    src_dir = os.path.join(problem_dir, 'src')
    src_files = sorted(
        f for f in os.listdir(src_dir)
        if os.path.isfile(os.path.join(src_dir, f))
    )
    grader = bool(problem_json.get('problem', {}).get('grader', False))
    solutions = _extract_solution_files(problem_json)
    generator_stems = _extract_generator_stems(src_dir)
    extra_flags_by_lang = _extract_compiler_flags(problem_json)

    testlib_path = os.path.join(src_dir, 'testlib.h')
    has_testlib = os.path.isfile(testlib_path)

    grader_cpp = os.path.join(src_dir, 'grader.cpp')
    has_grader_h = os.path.isfile(os.path.join(src_dir, 'grader.h'))
    grader_headers = sorted(
        os.path.join(src_dir, f) for f in src_files
        if f.endswith('.h') and f != 'testlib.h'
    )

    targets: list[BuildTarget] = []
    for fname in src_files:
        stem, ext = split_source_name(fname)
        spec = get_language_spec(ext)
        if spec is None or not spec.needs_compile:
            continue

        if grader and fname == 'grader.cpp':
            continue
        if no_checker and fname == 'checker.cpp':
            continue

        src_path = os.path.join(src_dir, fname)
        is_grader_solution = grader and ext in ('c', 'cpp') and fname in solutions
        is_root = (
            ext == 'cpp'
            and not is_grader_solution
            and (stem in CANONICAL_TOOLS or stem in generator_stems)
        )

        output_dir = get_artifact_dir(problem_dir, ext, root=is_root)
        output_path = get_artifact_path(problem_dir, fname, root=is_root)
        intermediate_dir = get_intermediate_build_dir(output_dir, fname, is_grader=is_grader_solution)
        sources = [src_path, grader_cpp] if is_grader_solution else [src_path]
        include_dirs = [src_dir] if is_grader_solution else []

        deps: list[str] = list(sources)
        if is_grader_solution:
            deps.extend(grader_headers)
        if ext == 'cpp' and has_testlib:
            deps.append(testlib_path)
        unique_deps = tuple(sorted(set(deps)))

        pre_cmds: tuple[tuple[str, ...], ...] = ()
        if is_grader_solution and ext == 'c':
            c_spec = get_language_spec('c')
            cpp_spec = get_language_spec('cpp')
            assert c_spec is not None and c_spec.compiler is not None
            assert cpp_spec is not None and cpp_spec.compiler is not None
            assert intermediate_dir is not None

            c_flags = tuple(extra_flags_by_lang.get('c', ())) or (
                c_spec.debug_flags if debug else c_spec.release_flags)
            cpp_flags = tuple(extra_flags_by_lang.get('cpp', ())) or (
                cpp_spec.debug_flags if debug else cpp_spec.release_flags)
            c_compile_flags, c_linker_flags = split_compiler_flags(c_flags)
            cpp_compile_flags, cpp_linker_flags = split_compiler_flags(cpp_flags)
            linker_flags = list(dict.fromkeys([*c_linker_flags, *cpp_linker_flags]))

            sol_obj = os.path.join(intermediate_dir, f'{stem}.o')
            grader_obj = os.path.join(intermediate_dir, 'grader.o')
            auto_inc = ('-include', 'grader.h') if has_grader_h else ()
            pre_cmds = (
                (c_spec.compiler, *c_compile_flags, '-I', src_dir, *auto_inc, '-c', src_path, '-o', sol_obj),
                (cpp_spec.compiler, *cpp_compile_flags, '-I', src_dir, '-c', grader_cpp, '-o', grader_obj),
            )
            cmd = [cpp_spec.compiler, sol_obj, grader_obj, '-o', output_path, *linker_flags]
        else:
            cmd = build_compile_command(
                ext=ext,
                sources=sources,
                output_path=output_path,
                output_dir=output_dir,
                debug=debug,
                extra_flags=extra_flags_by_lang.get(ext, ()),
                include_dirs=include_dirs,
                intermediate_dir=intermediate_dir,
            )
            if is_grader_solution and has_grader_h:
                cmd.extend(['-include', 'grader.h'])
        key = os.path.relpath(output_path, problem_dir)
        targets.append(
            BuildTarget(
                key=key,
                ext=ext,
                output_path=output_path,
                output_dir=output_dir,
                cmd=cmd,
                deps=unique_deps,
                source_label=os.path.join('src', fname),
                intermediate_dir=intermediate_dir,
                pre_cmds=pre_cmds,
            )
        )
    return targets


def _run_compile(target: BuildTarget) -> tuple[BuildTarget, Optional[subprocess.CompletedProcess], Optional[str]]:
    for step_cmd in (*target.pre_cmds, tuple(target.cmd)):
        try:
            proc = subprocess.run(
                list(step_cmd),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except FileNotFoundError:
            compiler = step_cmd[0] if step_cmd else '<unknown>'
            return target, None, f"Compiler '{compiler}' is not installed or not found in PATH."
        if proc.returncode != 0:
            return target, proc, None
    return target, proc, None


def compile_targets(
    problem_dir: str,
    targets: list[BuildTarget],
    prune_orphans: bool = True,
    max_workers: Optional[int] = None,
) -> tuple[int, int]:
    """Compile stale targets in parallel and update ``bin/.build_manifest.json``.

    Returns ``(compiled_count, skipped_count)``.
    """
    manifest = load_manifest(problem_dir)
    hash_cache: dict[str, str] = {}

    if prune_orphans:
        active_keys = {t.key for t in targets}
        orphan_keys = [
            key for key in list(manifest.keys())
            if key not in active_keys and key not in ON_DEMAND_KEYS
        ]
        for key in orphan_keys:
            orphan_path = os.path.join(problem_dir, key)
            if os.path.isfile(orphan_path):
                try:
                    os.remove(orphan_path)
                except OSError:
                    pass
            manifest.pop(key, None)

    target_hashes: dict[str, dict[str, str]] = {}
    stale_targets: list[BuildTarget] = []
    skipped = 0

    for target in targets:
        deps_map = {
            os.path.relpath(dep, problem_dir): _sha256_file(dep, hash_cache)
            for dep in target.deps
        }
        target_hashes[target.key] = deps_map

        entry = manifest.get(target.key)
        pre_cmds_list = [list(c) for c in target.pre_cmds]
        up_to_date = (
            os.path.isfile(target.output_path)
            and isinstance(entry, dict)
            and entry.get('cmd') == target.cmd
            and entry.get('pre_cmds', []) == pre_cmds_list
            and entry.get('deps') == deps_map
        )
        if up_to_date:
            skipped += 1
        else:
            os.makedirs(target.output_dir, exist_ok=True)
            if target.intermediate_dir:
                os.makedirs(target.intermediate_dir, exist_ok=True)
            stale_targets.append(target)

    if not stale_targets:
        if prune_orphans:
            save_manifest(problem_dir, manifest)
        return 0, skipped

    workers = max_workers or max(os.cpu_count() or 1, 1)
    compiled = 0
    failures: list[str] = []

    with ThreadPoolExecutor(max_workers=min(workers, len(stale_targets))) as executor:
        futures = [executor.submit(_run_compile, target) for target in stale_targets]
        for future in as_completed(futures):
            target, proc, err_msg = future.result()
            if err_msg is not None:
                failures.append(f"{target.source_label}: {err_msg}")
                continue
            if proc.stdout:
                debug_log(f"[{target.source_label}]\n{proc.stdout}")
            if proc.stderr:
                debug_log(f"[{target.source_label}]\n{proc.stderr}")
            if proc.returncode != 0:
                details = proc.stderr.strip() or f'return code {proc.returncode}'
                failures.append(f"{target.source_label}: {details}")
            else:
                new_entry = {
                    'cmd': target.cmd,
                    'deps': target_hashes[target.key],
                }
                if target.pre_cmds:
                    new_entry['pre_cmds'] = [list(c) for c in target.pre_cmds]
                manifest[target.key] = new_entry
                compiled += 1

    save_manifest(problem_dir, manifest)

    if failures:
        error_log("Compilation failed:\n" + "\n".join(failures))

    return compiled, skipped


def build_problem_executables(
    problem_dir: str,
    no_checker: bool = False,
    debug: bool = False,
) -> tuple[int, int]:
    """Build all problem executables incrementally without using a Makefile."""
    json_path = os.path.join(problem_dir, 'problem.json')
    verify_path(json_path)
    verify_path(os.path.join(problem_dir, 'src', 'testlib.h'))
    if not no_checker:
        verify_path(os.path.join(problem_dir, 'src', 'checker.cpp'))

    problem_json = parse_json(json_path)
    check_problem_metadata(problem_json)

    mode = 'debug' if debug else 'release'
    info_log(f"Compiling executables ({mode})")
    targets = discover_targets(problem_dir, problem_json, no_checker=no_checker, debug=debug)
    compiled, skipped = compile_targets(problem_dir, targets, prune_orphans=True)
    debug_log(f"Build finished: {compiled} compiled, {skipped} up-to-date.")
    return compiled, skipped


def ensure_boca_checker(problem_dir: str) -> str:
    """Compile ``bin/checker-boca`` on demand in release mode and return its path."""
    checker_src = os.path.join(problem_dir, 'src', 'checker.cpp')
    testlib_path = os.path.join(problem_dir, 'src', 'testlib.h')
    json_path = os.path.join(problem_dir, 'problem.json')
    verify_path(checker_src)
    verify_path(testlib_path)

    extra_flags: list[str] = []
    if os.path.isfile(json_path):
        problem_json = parse_json(json_path)
        extra_flags = _extract_compiler_flags(problem_json).get('cpp', [])

    bin_dir = os.path.join(problem_dir, 'bin')
    output_path = os.path.join(bin_dir, BOCA_CHECKER_NAME)
    cmd = build_compile_command(
        ext='cpp',
        sources=[checker_src],
        output_path=output_path,
        output_dir=bin_dir,
        debug=False,
        extra_flags=extra_flags,
        required_flags=BOCA_CHECKER_FLAGS,
    )
    target = BuildTarget(
        key=os.path.join('bin', BOCA_CHECKER_NAME),
        ext='cpp',
        output_path=output_path,
        output_dir=bin_dir,
        cmd=cmd,
        deps=tuple(sorted({checker_src, testlib_path})),
        source_label=os.path.join('src', 'checker.cpp'),
    )
    info_log("Ensuring BOCA checker binary")
    compile_targets(problem_dir, [target], prune_orphans=False)
    return output_path


def clean_executables(problem_dir: str) -> None:
    """Remove all compiled binaries and the build manifest."""
    bin_dir = os.path.join(problem_dir, 'bin')
    if os.path.exists(bin_dir):
        shutil.rmtree(bin_dir, ignore_errors=True)
