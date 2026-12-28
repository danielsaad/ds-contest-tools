import os
from math import floor
from pathlib import Path

from ds_contest_tools.config import DEFAULT_LATEX_CLASS, DEFAULT_PDF_OPTIONS, LATEX_CLASSES
from ds_contest_tools.models.build_options import BuildOptions
from ds_contest_tools.parsers.common import error_log, get_basename, info_log
from ds_contest_tools.toolchain import build_executables, run_programs
from ds_contest_tools.util.jsonutils import parse_json
from ds_contest_tools.util.pdfutils import build_pdf
from ds_contest_tools.util.utils import deep_merge_dicts

LATEX_CLASS_ALIASES = {'ds': DEFAULT_LATEX_CLASS}


def load_build_config(problem_dir: str) -> dict:
    """Merge the 'build' section of the default problem.json with the problem's own."""
    defaults = parse_json(Path(__file__).parent / 'files' / 'problem.json')['build']
    problem_metadata = parse_json(Path(problem_dir) / 'problem.json')
    return deep_merge_dicts(defaults, problem_metadata.get('build', {}))


def resolve_options(options: BuildOptions) -> BuildOptions:
    """Fill the options not given on the CLI (None) with problem.json values."""
    config = load_build_config(options.problem_dir)

    cli_mode = options.pdf or options.io or options.all_solutions or options.specific_solution
    pdf = options.pdf if cli_mode else config['generate_pdf_only']
    io = options.io if cli_mode else (not pdf and config['generate_io_only'])

    specific_solution = options.specific_solution
    if specific_solution is None:
        specific_solution = '' if options.all_solutions else config['run_specific_solution']

    all_solutions = options.all_solutions
    if all_solutions is None:
        all_solutions = config['run_all_solutions']

    no_validator = options.no_validator or not config['run_validator']
    no_validator_tests = options.no_validator_tests or not config['run_validator_tests']
    no_generator = options.no_generator or not config['run_generator']
    no_output = options.no_output or not config['produce_outputs']
    no_checker = options.no_checker or not config['run_checker']
    no_checker_tests = options.no_checker_tests or not config['run_checker_tests']

    cpu_count = options.cpu_count if options.cpu_count is not None else int(config['cpu_count'])
    if cpu_count <= 0:
        cpu_count = max(floor(os.cpu_count() * 0.7), 1)

    latex_class = options.latex_class or config.get('pdf_format') or DEFAULT_LATEX_CLASS
    latex_class = LATEX_CLASS_ALIASES.get(latex_class, latex_class)
    if latex_class not in LATEX_CLASSES:
        error_log(f"Invalid 'pdf_format' in problem.json: '{latex_class}'. "
                  f"Valid values: {', '.join(LATEX_CLASSES)}.")

    return BuildOptions(
        problem_dir=options.problem_dir,
        all_solutions=all_solutions,
        specific_solution=specific_solution or '',
        cpu_count=cpu_count,
        io=io,
        pdf=pdf,
        no_validator=no_validator,
        no_validator_tests=no_validator_tests,
        no_generator=no_generator,
        no_checker=no_checker,
        no_checker_tests=no_checker_tests,
        no_output=no_output,
        ngvoc=options.ngvoc or (no_validator and no_generator and no_output and no_checker),
        latex_class=latex_class,
        page_numbers=options.page_numbers,
        limits=options.limits,
        build_pdf=config['build_pdf'],
        debug=options.debug,
    )


def execute_build(options: BuildOptions) -> None:
    options = resolve_options(options)
    problem_name = get_basename(options.problem_dir)

    pdf_options = DEFAULT_PDF_OPTIONS.copy()
    pdf_options['latex_class'] = options.latex_class
    pdf_options['page_numbers'] = options.page_numbers
    pdf_options['display_limits'] = pdf_options['display_limits'] or options.limits

    if options.pdf:
        info_log('Generating problem PDF')
        build_pdf(options=pdf_options)
        info_log('Problem PDF generated successfully')
    elif options.io:
        info_log("Generating input/output")
        build_executables(options.no_checker, debug=options.debug)
        if not options.ngvoc:
            run_programs(all_solutions=options.all_solutions, specific_solution=options.specific_solution,
                         cpu_number=options.cpu_count, no_validator=options.no_validator, no_generator=options.no_generator, no_output=options.no_output,
                         no_validator_tests=options.no_validator_tests, no_checker_tests=options.no_checker_tests)
        info_log("Input/output generated successfully")
    else:
        info_log(f'Building problem {problem_name}')
        build_executables(options.no_checker, debug=options.debug)
        if not options.ngvoc:
            run_programs(all_solutions=options.all_solutions, specific_solution=options.specific_solution,
                         cpu_number=options.cpu_count, no_validator=options.no_validator, no_generator=options.no_generator, no_checker=options.no_checker, no_output=options.no_output,
                         no_validator_tests=options.no_validator_tests, no_checker_tests=options.no_checker_tests)
        if options.build_pdf:
            build_pdf(options=pdf_options)
        info_log(f'Problem {problem_name} built successfully')
