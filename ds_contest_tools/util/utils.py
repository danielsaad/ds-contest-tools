import os
import shutil
from datetime import datetime
from operator import mod
from subprocess import CompletedProcess
from typing import Optional, Union

try:
    import resource
except ImportError:  # pragma: no cover - non-Unix fallback
    resource = None

from ..logger import convert_to_string, debug_log, error_log, setup_logger
from ..metadata import Paths


def deep_merge_dicts(a: dict, b: dict, path=[]):
    for key in b:
        if key in a:
            if isinstance(a[key], dict) and isinstance(b[key], dict):
                deep_merge_dicts(a[key], b[key], path + [str(key)])
            elif a[key] != b[key]:
                a[key] = b[key]
        else:
            a[key] = b[key]
    return a


def get_io_samples(problem_metadata: dict) -> Optional[int]:
    """Return io_samples from 'build' or, in legacy problem.json files, from the root."""
    return problem_metadata.get('build', {}).get('io_samples', problem_metadata.get('io_samples'))


def convert_idx_to_string(idx: int) -> str:
    """Convert an integer to a string from alphabet [A-Z] using radix 26.

    Args:
        idx (int): The integer to be converted.

    Returns:
        The string representing the integer in base 26.
    """
    ans: str = ''
    while True:
        rem: int = mod(idx, 26)
        ans += chr(ord('A')+rem)
        idx //= 26
        if idx == 0:
            break
    return ans


def convert_to_bytes(x) -> bytes:
    """Convert a string to bytes.

    Args:
        x: The string to be converted.

    Returns:
        The bytes representation of the string.
    """
    if isinstance(x, bytes):
        return x
    return bytes(str(x), 'utf8')


def check_subprocess_output(p: CompletedProcess, message: str) -> None:
    """Check if the output of the function 'subprocess.run' is ok.

    Args:
        p: The completed process returned by the 'subprocess.run' function.
        message: The message to be printed in case of an error.
    """
    stdout = convert_to_string(p.stdout)
    stderr = convert_to_string(p.stderr)
    if len(stdout) > 0:
        debug_log(stdout)
    if len(stderr) > 0:
        debug_log(stderr)

    if p.returncode:
        error_log(f"{message} (return code: {p.returncode}).")


def instance_paths(problem_dir: Union[str, list], output_dir: Optional[str] = '') -> None:
    """Initialize metadata dictionary and logs.

    Args:
        problem_dir: The path(s) to the problem directory(ies).
        output_dir: The path to the output directory.
    """
    if isinstance(problem_dir, list):
        problem_dir = [os.path.abspath(s) for s in problem_dir]
    else:
        problem_dir = os.path.abspath(problem_dir)
    output_dir = os.path.abspath(output_dir) if output_dir else ''
    tmp_output_root_dir = os.path.join(
        '/', 'tmp', f'ds-contest-tools-{generate_timestamp()}')
    Paths(problem_dir, output_dir, tmp_output_root_dir)
    setup_logger('tool', 'tool.log')
    setup_logger('debug', 'debug.log')


def verify_solutions(solutions_dict: dict) -> None:
    """Verify if solutions exists in the src folder.

    Args:
        solutions_dict: Dictionary containing the solutions of the problem.
    """
    problem_folder: Union[list, str] = Paths().get_problem_dir()
    problem_names: set = set()
    # Ignore verification due to creation of contest
    if isinstance(problem_folder, list):
        return
    for _, solutions in solutions_dict.items():
        # Verify main solution
        if isinstance(solutions, str):
            solutions = [solutions]

        # Verify others solutions
        for file in solutions:
            if file in problem_names:
                error_log(
                    f'Solution {file} is duplicated in problem.json.')
            problem_names.add(file)
            verify_path(os.path.join(problem_folder, 'src', file))
            verify_file(os.path.join(problem_folder, 'src', file))
            verify_supported_languages(file)


def verify_file(filepath: str) -> None:
    if not os.path.isfile(filepath):
        error_log(f'Solution in problem.json cannot be empty.')


def verify_supported_languages(solution_file: str):
    from ..languages import is_supported_extension
    if not is_supported_extension(solution_file):
        error_log(
            f'Programming language for solution {solution_file} is not supported or has an invalid extension')


def check_problem_metadata(problem_metadata: dict, require_limits: bool = True) -> None:
    """Check variables inside problem.json for type errors.

    Args:
        problem_metadata: The problem.json file as a dictionary.
        require_limits: Whether the time and memory limits must be defined.
    """
    verify_solutions(problem_metadata['solutions'])

    expected_types = {
        'problem': {'time_limit': (int, float), 'memory_limit_mb': int, 'interactive': bool, 'grader': bool},
    }
    optional = set() if require_limits else {'time_limit', 'memory_limit_mb'}
    for key in expected_types:
        if key not in problem_metadata:
            error_log(f"Variable {key} is not defined in problem.json.")

        for subkey, expected_type in expected_types[key].items():
            value = problem_metadata[key].get(subkey)
            if subkey not in problem_metadata[key]:
                if subkey in optional:
                    continue
                error_log(
                    f"Variable '{subkey}' is not defined in '{key}' in problem.json.")
            if not isinstance(value, expected_type):
                error_log(
                    f"Variable '{subkey}' in '{key}' is not a(n) {expected_type.__name__} in problem.json.")

    io_samples = get_io_samples(problem_metadata)
    if io_samples is None:
        error_log("Variable 'io_samples' is not defined in 'build' in problem.json.")
    if not isinstance(io_samples, int):
        error_log("Variable 'io_samples' in 'build' is not a(n) int in problem.json.")


def verify_path(path: str) -> bool:
    """Verify if path exists.

    Args:
        path: Path to the file.
    """
    if not os.path.exists(path):
        error_log(f'{os.path.relpath(path)} does not exist.')
        return False
    return True


def verify_file(path: str) -> bool:
    """Verify if path corresponds to a file
    Args:
        path: Path to the file.
    """
    if not os.path.isfile(path):
        error_log(f'{os.path.relpath(path)} file does not exist.')
        return False
    return True


def veify_folder(path: str) -> bool:
    """Verify if path corresponds to a folder

    Args:
        path: Path to the folderf.
    """
    if not os.path.isdir(path):
        error_log(f'{os.path.relpath(path)} folder does not exist.')
        return False
    return True


def generate_timestamp() -> str:
    """Generate a timestamp in the format (Day-Month-Year-Hour:Minute:Seconds)

    Returns:
        The string representing the timestamp.
    """
    current_time: datetime = datetime.fromtimestamp(datetime.now().timestamp())
    timestamp: str = current_time.strftime('%Y-%m-%d-%H:%M:%S')
    return timestamp


def copy_files(src_dir: str, dest_dir: str, files: list):
    os.makedirs(dest_dir, exist_ok=True)
    for file in files:
        shutil.copy2(os.path.join(src_dir, file), os.path.join(dest_dir, file))


def make_stack_limit_preexec(memory_limit_bytes: float):
    """Build a subprocess preexec_fn that sets RLIMIT_STACK to memory_limit_bytes.

    Clamps to the process hard limit when the hard limit is finite.
    Returns None on platforms without the `resource` module or non-positive limits.
    """
    limit = int(memory_limit_bytes)
    if resource is None or limit <= 0:
        return None

    def _set_stack_limit() -> None:
        try:
            _, hard = resource.getrlimit(resource.RLIMIT_STACK)
            target = limit if hard == resource.RLIM_INFINITY else min(limit, hard)
            resource.setrlimit(resource.RLIMIT_STACK, (target, hard))
        except (OSError, ValueError):
            pass

    return _set_stack_limit


def get_secrets_path() -> str:
    """Return the XDG user config path for Polygon API credentials."""
    config_root = os.environ.get('XDG_CONFIG_HOME') or os.path.join(
        os.path.expanduser('~'), '.config')
    return os.path.join(config_root, 'ds-contest-tools', 'secrets.json')


def resolve_secrets_path() -> str:
    """Return the active secrets.json path, falling back to the legacy package path."""
    xdg_path = get_secrets_path()
    if os.path.exists(xdg_path):
        return xdg_path
    legacy_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'secrets.json')
    if os.path.exists(legacy_path):
        return legacy_path
    return xdg_path
