import hashlib
import os
import shlex
import shutil
import subprocess
import tempfile
from typing import Dict

from .checker import print_cli_summary, run_solutions
from .compiler import build_problem_executables, clean_executables
from .config import IGNORED_DIRS, custom_key
from .languages import build_run_command, is_supported_extension
from .util.htmlutils import print_to_html
from .util.jsonutils import parse_json, write_to_json
from .logger import debug_log, error_log, info_log, warning_log
from .metadata import Paths
from .unit_tests import (print_unit_test_summary, run_checker_tests,
                         run_validator_tests)
from .validator_overview import ValidatorOverview, print_validator_overview_cli
from .util.utils import (check_problem_metadata, check_subprocess_output,
                         copy_files, get_io_samples, make_stack_limit_preexec,
                         verify_path)

from ds_contest_tools.models.problem import Problem
from ds_contest_tools.models.solution import Solution



def init_problem(interactive: bool, grader: bool, verify_folder: bool = True, ignore_patterns: list = IGNORED_DIRS) -> None:
    """Initialize a problem.

    Args:
        interactive: Boolean indicating whether the problem is interactive.
        grader: Boolean indicating whether the problem is a grader.
    """
    problem_folder = Paths().get_problem_dir()
    src_folder = os.path.join(problem_folder, 'src')
    json_path = os.path.join(problem_folder, 'problem.json')
    if verify_folder and os.path.exists(json_path):
        error_log("Problem already exists in the directory.")

    # Copy standard files to problem folder
    tool_folder = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), 'files')
    shutil.copytree(tool_folder, problem_folder,
                    ignore=shutil.ignore_patterns(*ignore_patterns), dirs_exist_ok=True)
    remove_src_files = ['sqtpm.sh']
    for file in remove_src_files:
        os.remove(os.path.join(problem_folder, file))

    # Create boilerplate directories for IO, manual tests and optional unit tests
    for rel_dir in (
        'input',
        'output',
        os.path.join('tests', 'manual', 'samples'),
        os.path.join('tests', 'manual', 'hidden'),
        os.path.join('tests', 'validator', 'valid'),
        os.path.join('tests', 'validator', 'invalid'),
        os.path.join('tests', 'checker', 'ok'),
        os.path.join('tests', 'checker', 'wa'),
        os.path.join('tests', 'checker', 'pe'),
        os.path.join('tests', 'checker', 'fail'),
    ):
        os.makedirs(os.path.join(problem_folder, rel_dir), exist_ok=True)

    # Set package version in problem.json
    problem_json = parse_json(json_path)
    from ds_contest_tools import __version__
    problem_json['version'] = __version__
    write_to_json(json_path, problem_json)

    # Verify grader problem
    if grader:
        problem_json['problem']['grader'] = True
        write_to_json(json_path, problem_json)
    elif verify_folder:
        os.remove(os.path.join(src_folder, 'grader.cpp'))
        os.remove(os.path.join(src_folder, 'grader.h'))

    # Verify interactive problem
    if interactive:
        # Create .interactive files for statement
        os.makedirs(os.path.join(problem_folder, 'input'),exist_ok=True)
        os.makedirs(os.path.join(problem_folder, 'output'),exist_ok=True)
        open(os.path.join(
            *[problem_folder, 'input', '1.interactive']), 'w').close()
        open(os.path.join(
            *[problem_folder, 'output', '1.interactive']), 'w').close()
        # Update problem.json to indicate that the problem is interactive
        problem_json['problem']['interactive'] = True
        write_to_json(json_path, problem_json)
    elif verify_folder:
        interactor = os.path.join(src_folder, 'interactor.cpp')
        interactor_tex = os.path.join(
            problem_folder, 'statement', 'interactor.tex')
        os.remove(interactor_tex)
        os.remove(interactor)


def build_executables(no_checker: bool = False, debug: bool = False) -> None:
    """Compile problem executables incrementally without using a Makefile."""
    build_problem_executables(
        Paths().get_problem_dir(), no_checker=no_checker, debug=debug)


def run_programs(all_solutions: bool = False, specific_solution: str = '', cpu_number: int = 1, no_validator: bool = False, no_generator: bool = False, no_checker: bool = False, no_output: bool = False, no_validator_tests: bool = False, no_checker_tests: bool = False) -> None:
    """
    Run the executables to create the problem.

    Args:
        all_solutions: Boolean indicating whether to run all solution files.
        specific_solution: String containing name of the solution to run.
        cpu_number: Number of CPUs to use.
        no_validator: Boolean indicating whether to run the validator or not.
        no_generator: Boolean indicating whether to run the generator or not.
        no_checker: Boolean indicating whether to run the checker or not.
        no_output: Boolean indicating whether to generate output files or not.
    """
    problem_folder = Paths().get_problem_dir()
    input_folder = os.path.join(problem_folder, 'input')
    output_folder = os.path.join(problem_folder, 'output')

    os.makedirs(input_folder, exist_ok=True)
    os.makedirs(output_folder, exist_ok=True)
    problem_metadata = parse_json(os.path.join(problem_folder, 'problem.json'))
    check_problem_metadata(problem_metadata)
    problem_obj = Problem(problem_metadata["problem"]["title"],
                          problem_folder, input_folder,
                          problem_metadata["problem"]["time_limit"],
                          problem_metadata["problem"]["memory_limit_mb"])

    grader: bool = problem_metadata['problem']['grader']
    parse_solutions(
        problem_obj, problem_metadata['solutions'], all_solutions, specific_solution, grader)
    if not no_validator_tests:
        val_results = run_validator_tests(problem_folder)
        if val_results:
            print_unit_test_summary(
                f'Validator Unit Tests: {problem_obj.problem_name}', val_results)
    if not no_generator:
        generate_inputs()
    if not no_validator:
        overview = validate_inputs()
        problem_obj.validator_overview = overview
        if overview.has_data:
            print_validator_overview_cli(overview, problem_obj.problem_name)
    if not no_output:
        produce_outputs(problem_obj, problem_metadata)
    if not no_checker_tests:
        main_ac_name = problem_metadata.get('solutions', {}).get('main_ac', '')
        main_ac_cmd = None
        if main_ac_name:
            main_sol = Solution(main_ac_name, 'main_ac', problem_folder)
            main_ac_cmd = identify_language(main_sol, grader)
        chk_results = run_checker_tests(problem_folder, main_ac_cmd=main_ac_cmd)
        if chk_results:
            print_unit_test_summary(
                f'Checker Unit Tests: {problem_obj.problem_name}', chk_results)
    if not no_checker:
        info_log("Running solutions")
        run_solutions(problem_obj, cpu_number)
        print_to_html(problem_obj)
        print_cli_summary(problem_obj)
    if grader:
        delete_grader_tmp_folder(problem_obj)


def get_encoded_tests(folder: str) -> Dict[str, bytes]:
    """
    Get a dictionary of encoded test files from a input folder.

    Args:
        folder: Path to the tests folder.

    Returns:
        A dictionary which contains the encoded version of the input files in bytes (key) 
        and the path to the file.
    """
    files: list = [f for f in os.listdir(
        folder) if not f.endswith('.interactive')]
    files.sort(key=custom_key)
    files_path: list = [os.path.join(folder, f) for f in files]
    return encode_tests(files_path)


def encode_tests(files: list) -> Dict[str, bytes]:
    """
    Generates a dictionary of SHA-1 hash values of input file.

    Args:
        files: List containing paths to input files.

    Returns:
        A dictionary which contains the encoded version of the input files in bytes.
    """
    tests = dict()
    for fname in files:
        with open(fname, 'rb') as f:
            encoded = (hashlib.sha1(f.read())).digest()
            tests.setdefault(encoded, []).append(fname)
    return tests


def validate_inputs() -> ValidatorOverview:
    """Validate input files by running the validator and collect testlib bounds coverage."""
    problem_dir = Paths().get_problem_dir()
    validator_path = os.path.join(problem_dir, 'bin', 'validator')
    input_folder = os.path.join(problem_dir, 'input')
    verify_path(validator_path)

    # Check each input file with the validator
    input_files = [f for f in os.listdir(
        input_folder) if not f.endswith('.interactive')]
    input_files.sort(key=custom_key)
    input_files = [os.path.join(input_folder, f) for f in input_files]
    overview = ValidatorOverview()

    with tempfile.TemporaryDirectory() as tmp_dir:
        overview_log_path = os.path.join(tmp_dir, 'overview.log')
        for fpath in input_files:
            if os.path.exists(overview_log_path):
                os.remove(overview_log_path)
            test_name = os.path.basename(fpath)
            with open(fpath) as f:
                p = subprocess.run(
                    [validator_path, '--testOverviewLogFileName', overview_log_path],
                    stdin=f, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE)
                check_subprocess_output(
                    p, "Failed validation on input " + test_name)
            if os.path.isfile(overview_log_path):
                with open(overview_log_path, 'r', encoding='utf-8', errors='replace') as lf:
                    overview.merge_log(test_name, lf.read())

    # Check for equal test cases
    equal_tests = 0
    encoded_tests = encode_tests(input_files)
    for key in encoded_tests:
        if len(encoded_tests[key]) > 1:
            equal_tests += len(encoded_tests[key])
            debug_log("Testcases " +
                      ', '.join(encoded_tests[key]) + " are equal.")
    if equal_tests:
        warning_log(
            f"There are {equal_tests} equal tests. Check debug.log for more information.")

    return overview


def move_inputs(temporary_folder: str) -> None:
    """
    Move input tests to the problem folder.

    Args:
        temporary_folder: Path to the temporary input folder.
    """
    problem_dir = Paths().get_problem_dir()
    input_folder: str = os.path.join(problem_dir, 'input')

    # Reset input folder
    for file in os.listdir(input_folder):
        if not file.endswith('.interactive'):
            os.remove(os.path.join(input_folder, file))

    # Move tests to problem folder
    for f in os.listdir(temporary_folder):
        shutil.copy2(os.path.join(temporary_folder, f),
                     os.path.join(input_folder, f.lstrip('0')))


def _list_manual_tests(folder: str) -> list[str]:
    """Return sorted regular non-hidden file paths inside a manual tests directory."""
    if not os.path.isdir(folder):
        return []
    names = [
        name for name in os.listdir(folder)
        if not name.startswith('.') and os.path.isfile(os.path.join(folder, name))
    ]
    names.sort(key=custom_key)
    return [os.path.join(folder, name) for name in names]


def generate_inputs(move: bool = True, output_folder: str = '') -> None:
    """Generate input tests of the problem in a temporary folder.

    Manual test files in ``tests/manual/samples/`` are copied before generated
    tests, and files in ``tests/manual/hidden/`` are copied after them.

    Args:
        move: Whether to move the input tests to the problem folder.
        output_folder: Path to the output folder.
    """
    info_log("Generating input tests in temporary folder.")
    problem_dir = Paths().get_problem_dir()
    bin_folder = os.path.join(problem_dir, 'bin')
    script_path: str = os.path.join(problem_dir, 'src', 'script.sh')
    verify_path(bin_folder)
    verify_path(script_path)

    # Create temporary folder for input tests
    if output_folder == '':
        output_folder = os.path.join(Paths().get_tmp_output_dir(), 'scripts')
    temporary_folder = os.path.join(output_folder, 'tmp')
    os.makedirs(output_folder, exist_ok=True)
    os.makedirs(temporary_folder, exist_ok=True)

    # Get scripts for generators
    scripts: list = []
    with open(script_path, 'r') as f:
        scripts: list = f.readlines()

    index: int = 1
    new_script = []
    file_gen: set = set()
    generator_index: list = []

    manual_samples = _list_manual_tests(os.path.join(problem_dir, 'tests', 'manual', 'samples'))
    manual_hidden = _list_manual_tests(os.path.join(problem_dir, 'tests', 'manual', 'hidden'))

    if manual_samples:
        json_path = os.path.join(problem_dir, 'problem.json')
        if os.path.isfile(json_path):
            io_samples = get_io_samples(parse_json(json_path))
            if io_samples is not None and io_samples < len(manual_samples):
                warning_log(
                    f"tests/manual/samples/ has {len(manual_samples)} file(s), "
                    f"but build.io_samples is {io_samples}.")
        for src_file in manual_samples:
            shutil.copy2(src_file, os.path.join(output_folder, str(index).zfill(3)))
            debug_log(f"Copied manual sample {os.path.basename(src_file)} as test {index}.")
            index += 1

    cwd = os.getcwd()
    for script in scripts:
        # Verify generator path
        script_args = script.split()
        if len(script_args) == 0:
            continue
        script_args[0] = os.path.join(bin_folder, script_args[0].rstrip())
        verify_path(script_args[0])
        if script_args[0] in file_gen:
            continue

        # Generate testcase(s) in temporary folder
        os.chdir(temporary_folder)
        p: subprocess.CompletedProcess = subprocess.run(
            [*script_args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        script_result: str = p.stdout
        p.stdout = ""
        check_subprocess_output(p, "Error generating inputs.")
        os.chdir(cwd)

        new_script.append(script)
        generator_index.append(len(os.listdir(temporary_folder)))
        # If it is not a multigenerator, create test in script folder
        if len(os.listdir(temporary_folder)) == 0:
            with open(os.path.join(output_folder, str(index).zfill(3)), 'w') as input_file:
                input_file.write(script_result)
                index += 1
        # If it is a multigenerator, move tests to script folder
        else:
            file_gen.add(script_args[0])
            files = os.listdir(temporary_folder)
            files.sort(key=custom_key)
            for file in files:
                shutil.move(os.path.join(temporary_folder, file),
                            os.path.join(output_folder, str(index).zfill(3)))
                index += 1
    os.rmdir(temporary_folder)

    for src_file in manual_hidden:
        shutil.copy2(src_file, os.path.join(output_folder, str(index).zfill(3)))
        debug_log(f"Copied manual hidden test {os.path.basename(src_file)} as test {index}.")
        index += 1

    if manual_samples or manual_hidden:
        info_log(
            f"Copied {len(manual_samples)} manual sample(s) and "
            f"{len(manual_hidden)} manual hidden test(s).")

    if new_script != scripts:
        info_log("Rearraging generators order in script.sh")
        with open(script_path, 'w') as f:
            f.writelines(new_script)

    # Write quantity of tests generated by each generator
    with open(os.path.join(os.path.dirname(output_folder), 'index_gen'), 'w') as f:
        f.write('\n'.join(map(str, generator_index)))

    # Move inputs to problem folder
    move_inputs(output_folder) if move else None


def produce_outputs(problem_obj: Problem, problem_metadata: dict) -> None:
    """Run main solution on inputs to produce the outputs.

    Args:
        problem_metadata: Dictionary containing the values of problem.json.
    """
    info_log("Producing outputs")
    problem_dir = Paths().get_problem_dir()
    input_folder = os.path.join(problem_dir, 'input')
    output_folder = os.path.join(problem_dir, 'output')
    input_files: list = [f for f in os.listdir(input_folder)
                         if not f.endswith('.interactive')]
    main_solution = Solution(
        problem_metadata["solutions"]["main_ac"], 'main_ac', problem_obj.problem_dir)
    base_command = identify_language(main_solution)
    interactive = problem_metadata["problem"]["interactive"]
    stack_limit_fn = make_stack_limit_preexec(problem_obj.memory_limit)

    # Create FIFO to run the interactive problem
    if interactive:
        tmp_fifo = os.path.join(output_folder, 'tmpfifo')
        if os.path.exists(tmp_fifo):
            info_log("Removing existing FIFO")
            subprocess.run(['rm', tmp_fifo])
        subprocess.run(['mkfifo', tmp_fifo])

    for fname in input_files:
        inf_path: str = os.path.join(input_folder, fname)
        ouf_path: str = os.path.join(output_folder, fname)
        if interactive:
            interactor: str = os.path.join(
                problem_dir, 'bin', 'interactor')
            verify_path(interactor)
            cmd: list = [
                shlex.quote(interactor),
                shlex.quote(inf_path),
                shlex.quote(ouf_path),
                '<', shlex.quote(tmp_fifo),
                '|', *(shlex.quote(arg) for arg in base_command),
                '>', shlex.quote(tmp_fifo),
            ]
            p = subprocess.run(
                ' '.join(cmd), stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True,
                preexec_fn=stack_limit_fn)
        else:
            with open(inf_path, 'r') as inf, open(ouf_path, 'w') as ouf:
                p = subprocess.run(base_command, stdin=inf,
                                   stdout=ouf, stderr=subprocess.PIPE,
                                   preexec_fn=stack_limit_fn)
        check_subprocess_output(
            p, f"Generation of output failed for input {fname}")

    if interactive:
        subprocess.run(['rm', tmp_fifo])
    info_log("Outputs produced in problem folder.")


def clean_files() -> None:
    """Remove compiled executables and the build manifest."""
    clean_executables(Paths().get_problem_dir())


def parse_solutions(problem_obj: Problem, solutions: dict, all_solutions, specific_solution: str, grader: bool) -> None:
    """Parse the solutions from the problem.json file.

    Args:
        problem_obj: Problem object.
        solutions: Dictionary containing the solutions from the problem.json file.
        all_solutions: Boolean indicating whether to run all solution files.
        specific_solution: String containing name of the solution to run.
    """
    if not specific_solution and not all_solutions:
        specific_solution = solutions['main_ac']

    for expected_result, files in solutions.items():
        if len(files) == 0:
            continue

        if isinstance(files, str):
            files = [files]

        for submission_file in files:
            if specific_solution and submission_file != specific_solution:
                continue
            solution = Solution(
                submission_file, expected_result, problem_obj.problem_dir)
            solution.exec_args = identify_language(solution, grader)
            problem_obj.add_solution(solution)


def identify_language(solution: Solution, grader: bool = False) -> list[str]:
    """
    Identifies the programming language of the solution and returns the appropriate command-line arguments.

    Args:
        solution: The solution to the problem.
        grader: Boolean indicating whether the problem is a grader.

    Returns:
        The executable and arguments needed to execute the solution.
    """
    if not is_supported_extension(solution.solution_name):
        error_log(f'{solution.solution_name} has an invalid extension.')

    problem_dir = Paths().get_problem_dir()
    ext: str = solution.get_file_extension()
    grader_source_path = None
    if ext == 'py' and grader:
        src_folder: str = os.path.join(problem_dir, 'src')
        prepare_grader_solution(src_folder, solution)
        grader_source_path = os.path.join(
            src_folder, '.grader_tmp', 'py', solution.get_binary_name(), solution.solution_name)

    return build_run_command(
        problem_dir,
        solution.solution_name,
        exec_file_path=solution.solution_exec_file_path,
        source_path=grader_source_path,
    )


def prepare_grader_solution(src_folder: str, solution: Solution) -> None:
    """Create folders to store the grader solutions and copy the necessary files.

    Args:
        src_folder: Folder containing the grader solution in the src directory.
        solution: Solution object.
    """
    grader_folder: str = os.path.join(
        src_folder, '.grader_tmp', 'py', solution.get_binary_name())
    grader_files: list[str] = ['main.py', solution.solution_name]
    copy_files(src_folder, grader_folder, grader_files)
    os.rename(os.path.join(grader_folder, solution.solution_name),
              os.path.join(grader_folder, 'solution.py'))
    os.rename(os.path.join(grader_folder, 'main.py'), os.path.join(
        grader_folder, solution.solution_name))


def delete_grader_tmp_folder(problem: Problem) -> None:
    """Delete temporary folders created to compile the grader problem.

    Args:
        problem (Problem): Problem object.
    """
    grader_tmp_dir = os.path.join(problem.problem_dir, 'src', '.grader_tmp')
    if os.path.isdir(grader_tmp_dir):
        shutil.rmtree(grader_tmp_dir, ignore_errors=True)
