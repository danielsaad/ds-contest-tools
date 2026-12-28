from dataclasses import dataclass
from typing import Optional


@dataclass
class BuildOptions:
    """
    Class to hold the build options for a problem.

    Fields set to None were not given on the CLI and are filled from the
    'build' section of problem.json by builder.resolve_options.

    Attributes:
        problem_dir: Path to the problem directory.
        all_solutions: Whether to build all solutions or not.
        specific_solution: Name of the solution to be checked.
        cpu_count: Number of threads to be used when checking solutions (0 = automatic).
        io: Whether to generate only input/output files or not.
        pdf: Whether to generate only PDFs or not.
        no_validator: Whether to build problem without the validator or not.
        no_validator_tests: Whether to skip validator unit tests or not.
        no_generator: Whether to build problem without the generator or not.
        no_checker: Whether to build problem without running the checker or not.
        no_checker_tests: Whether to skip checker unit tests or not.
        no_output: Whether to build problem without generating output or not.
        ngvoc: Whether to build only problem executables and PDFs or not.
        latex_class: LaTeX class file to be used to build the PDFs.
        page_numbers: Whether to number the PDF pages or not.
        limits: Whether to show the time and memory limits in the PDF or not.
        build_pdf: Whether the full build also generates the PDF.
        debug: Whether to compile executables with debug flags.
    """
    problem_dir: str
    all_solutions: Optional[bool] = None
    specific_solution: Optional[str] = None
    cpu_count: Optional[int] = None
    io: bool = False
    pdf: bool = False
    no_validator: bool = False
    no_validator_tests: bool = False
    no_generator: bool = False
    no_checker: bool = False
    no_checker_tests: bool = False
    no_output: bool = False
    ngvoc: bool = False
    latex_class: Optional[str] = None
    page_numbers: bool = False
    limits: bool = False
    build_pdf: bool = True
    debug: bool = False
