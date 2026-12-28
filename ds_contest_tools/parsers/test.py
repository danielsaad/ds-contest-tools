import os

from ds_contest_tools.models.solution import Solution
from ds_contest_tools.toolchain import build_executables, identify_language
from ds_contest_tools.unit_tests import (
    print_unit_test_summary,
    run_checker_tests,
    run_validator_tests,
)
from ds_contest_tools.util.jsonutils import parse_json
from ds_contest_tools.util.utils import check_problem_metadata

from .common import *


def cli_handler(problem_dir: str, only_validator: bool = False, only_checker: bool = False, debug: bool = False) -> None:
    """Run validator and/or checker unit tests for a problem."""
    setup_and_validate_paths(problem_dir)
    run_val = only_validator or not only_checker
    run_chk = only_checker or not only_validator

    build_executables(no_checker=not run_chk, debug=debug)

    problem_name = get_basename(problem_dir)
    if run_val:
        val_results = run_validator_tests(problem_dir)
        if not val_results:
            logger.info_log(f'No validator unit tests found in {problem_dir}/tests/validator.')
        else:
            print_unit_test_summary(f'Validator Unit Tests: {problem_name}', val_results)

    if run_chk:
        main_ac_cmd = None
        json_path = os.path.join(problem_dir, 'problem.json')
        if os.path.isfile(json_path):
            problem_metadata = parse_json(json_path)
            check_problem_metadata(problem_metadata, require_limits=False)
            main_ac_name = problem_metadata.get('solutions', {}).get('main-ac', '')
            if main_ac_name:
                main_sol = Solution(main_ac_name, 'main-ac', problem_dir)
                main_ac_cmd = identify_language(main_sol, problem_metadata['problem']['grader'])

        chk_results = run_checker_tests(problem_dir, main_ac_cmd=main_ac_cmd)
        if not chk_results:
            logger.info_log(f'No checker unit tests found in {problem_dir}/tests/checker.')
        else:
            print_unit_test_summary(f'Checker Unit Tests: {problem_name}', chk_results)


def add_parser(subparsers) -> None:
    """Add a subparser for the 'test' command."""
    parser_test = subparsers.add_parser(
        'test', help='run validator and/or checker unit tests')

    mut_ex_group = parser_test.add_mutually_exclusive_group()
    mut_ex_group.add_argument(
        '--validator', action='store_true', default=False,
        help='run only validator unit tests')
    mut_ex_group.add_argument(
        '--checker', action='store_true', default=False,
        help='run only checker unit tests')

    parser_test.add_argument('--debug', action='store_true', help='compile executables with debug flags')
    parser_test.add_argument('problem_dir', help='path to the problem directory')
    parser_test.set_defaults(function=lambda options: cli_handler(
        problem_dir=options.problem_dir,
        only_validator=options.validator,
        only_checker=options.checker,
        debug=options.debug,
    ))
