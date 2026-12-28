from dataclasses import dataclass
import logging
import os
import subprocess
import tempfile

from ds_contest_tools.config import custom_key
from ds_contest_tools.logger import error_log, tcolors, warning_log
from ds_contest_tools.util.fileutils import check_interactive_problem
from ds_contest_tools.util.utils import verify_path

VALIDATOR_SUBDIRS = (
    ('valid', 'VALID'),
    ('invalid', 'INVALID'),
)

CHECKER_SUBDIRS = (
    ('ok', 'OK'),
    ('wa', 'WA'),
    ('pe', 'PE'),
    ('fail', 'FAIL'),
)

_CHECKER_EXIT_CODES = {
    0: 'OK',
    1: 'WA',
    2: 'PE',
    3: 'FAIL',
}


@dataclass
class UnitTestResult:
    """Result of a single validator or checker unit test."""
    name: str
    expected: str
    achieved: str
    matched: bool
    message: str = ''


def _first_line(data: bytes | str) -> str:
    if isinstance(data, bytes):
        text = data.decode('utf-8', errors='replace')
    else:
        text = data
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ''


def run_validator_tests(problem_dir: str) -> list[UnitTestResult]:
    """Run unit tests located under tests/validator/{valid,invalid}/."""
    base_dir = os.path.join(problem_dir, 'tests', 'validator')
    if not os.path.isdir(base_dir):
        return []

    cases: list[tuple[str, str, str]] = []
    for subdir, expected in VALIDATOR_SUBDIRS:
        folder = os.path.join(base_dir, subdir)
        if not os.path.isdir(folder):
            continue
        files = [f for f in os.listdir(folder)
                 if os.path.isfile(os.path.join(folder, f))]
        files.sort(key=custom_key)
        for fname in files:
            cases.append((f'{subdir}/{fname}', os.path.join(folder, fname), expected))

    if not cases:
        return []

    validator_bin = os.path.join(problem_dir, 'bin', 'validator')
    verify_path(validator_bin)

    results: list[UnitTestResult] = []
    for label, path, expected in cases:
        with open(path, 'rb') as f:
            p = subprocess.run(
                [validator_bin],
                stdin=f,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        achieved = 'VALID' if p.returncode == 0 else 'INVALID'
        matched = achieved == expected
        message = '' if matched else _first_line(p.stderr)
        results.append(UnitTestResult(
            name=label,
            expected=expected,
            achieved=achieved,
            matched=matched,
            message=message,
        ))
    return results


def _generate_temp_answer(
    main_ac_cmd: list[str],
    in_path: str,
    interactive: bool = False,
    interactor_bin: str | None = None,
) -> tuple[str | None, str]:
    """Run main-ac (optionally via interactor) on in_path and return (temp_ans_path, error_message)."""
    fd, tmp_ans = tempfile.mkstemp(prefix='dsct_ans_')
    os.close(fd)
    try:
        if interactive:
            if not interactor_bin or not os.path.isfile(interactor_bin):
                os.remove(tmp_ans)
                return None, f'interactor not found: {interactor_bin}'
            i_r, s_w = os.pipe()
            s_r, i_w = os.pipe()
            interactor_proc = subprocess.Popen(
                [interactor_bin, in_path, tmp_ans],
                stdin=i_r, stdout=i_w, stderr=subprocess.PIPE,
            )
            sol_proc = subprocess.Popen(
                main_ac_cmd,
                stdin=s_r, stdout=s_w, stderr=subprocess.PIPE,
            )
            os.close(i_r)
            os.close(s_w)
            os.close(s_r)
            os.close(i_w)
            _, sol_err = sol_proc.communicate()
            _, int_err = interactor_proc.communicate()
            if sol_proc.returncode != 0:
                os.remove(tmp_ans)
                err = _first_line(sol_err) or f'return code {sol_proc.returncode}'
                return None, f'main-ac failed: {err}'
            if interactor_proc.returncode != 0:
                os.remove(tmp_ans)
                err = _first_line(int_err) or f'return code {interactor_proc.returncode}'
                return None, f'interactor failed: {err}'
            return tmp_ans, ''

        with open(tmp_ans, 'wb') as out_f, open(in_path, 'rb') as in_f:
            p = subprocess.run(
                main_ac_cmd,
                stdin=in_f,
                stdout=out_f,
                stderr=subprocess.PIPE,
            )
    except OSError as exc:
        if os.path.exists(tmp_ans):
            os.remove(tmp_ans)
        return None, str(exc)

    if p.returncode != 0:
        if os.path.exists(tmp_ans):
            os.remove(tmp_ans)
        err = _first_line(p.stderr) or f'return code {p.returncode}'
        return None, f'main-ac failed: {err}'
    return tmp_ans, ''


def run_checker_tests(problem_dir: str, main_ac_cmd: list[str] | None = None) -> list[UnitTestResult]:
    """Run unit tests located under tests/checker/{ok,wa,pe,fail}/<case>/.

    Each case directory must contain `in` and `out`. If `ans` is absent,
    it is generated temporarily using `main_ac_cmd` (piped through
    `bin/interactor` for interactive problems).
    """
    base_dir = os.path.join(problem_dir, 'tests', 'checker')
    if not os.path.isdir(base_dir):
        return []

    cases: list[tuple[str, str, str]] = []
    for subdir, expected in CHECKER_SUBDIRS:
        folder = os.path.join(base_dir, subdir)
        if not os.path.isdir(folder):
            continue
        case_names = [d for d in os.listdir(folder)
                      if os.path.isdir(os.path.join(folder, d))]
        case_names.sort(key=custom_key)
        for cname in case_names:
            cases.append((f'{subdir}/{cname}', os.path.join(folder, cname), expected))

    if not cases:
        return []

    checker_bin = os.path.join(problem_dir, 'bin', 'checker')
    verify_path(checker_bin)
    interactive = check_interactive_problem(problem_dir)
    interactor_bin = os.path.join(problem_dir, 'bin', 'interactor') if interactive else None

    results: list[UnitTestResult] = []
    for label, case_dir, expected in cases:
        in_path = os.path.join(case_dir, 'in')
        out_path = os.path.join(case_dir, 'out')
        ans_path = os.path.join(case_dir, 'ans')

        if not os.path.isfile(in_path) or not os.path.isfile(out_path):
            missing = [n for n, p in (('in', in_path), ('out', out_path)) if not os.path.isfile(p)]
            warning_log(f"Skipping checker test '{label}': missing {', '.join(missing)}.")
            continue

        temp_ans: str | None = None
        if not os.path.isfile(ans_path):
            if not main_ac_cmd:
                results.append(UnitTestResult(
                    name=label,
                    expected=expected,
                    achieved='ERROR',
                    matched=False,
                    message="missing 'ans' and no main-ac solution configured",
                ))
                continue
            temp_ans, gen_err = _generate_temp_answer(
                main_ac_cmd, in_path, interactive=interactive, interactor_bin=interactor_bin)
            if temp_ans is None:
                results.append(UnitTestResult(
                    name=label,
                    expected=expected,
                    achieved='ERROR',
                    matched=False,
                    message=gen_err,
                ))
                continue
            ans_path = temp_ans

        try:
            p = subprocess.run(
                [checker_bin, in_path, out_path, ans_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        finally:
            if temp_ans and os.path.exists(temp_ans):
                os.remove(temp_ans)

        achieved = _CHECKER_EXIT_CODES.get(p.returncode, f'CODE({p.returncode})')
        matched = achieved == expected
        message = '' if matched else _first_line(p.stderr)
        results.append(UnitTestResult(
            name=label,
            expected=expected,
            achieved=achieved,
            matched=matched,
            message=message,
        ))
    return results


def print_unit_test_summary(title: str, results: list[UnitTestResult], fail_on_error: bool = True) -> bool:
    """Print an aligned CLI summary table and log plain text to tool.log.

    Returns True if all tests matched, False otherwise. When fail_on_error is
    True and any test mismatches, aborts via error_log after printing the table.
    """
    if not results:
        return True

    show_detail = any(r.message for r in results)
    headers = ['Test', 'Expected', 'Achieved', 'Match']
    if show_detail:
        headers.append('Detail')

    rows = [
        [r.name, r.expected, r.achieved, 'OK' if r.matched else 'MISMATCH']
        + ([r.message] if show_detail else [])
        for r in results
    ]

    widths = [max(len(headers[i]), *(len(row[i]) for row in rows))
              for i in range(len(headers))]

    def fmt_row(cols: list[str]) -> str:
        return '  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip()

    header_line = fmt_row(headers)
    separator = '-' * len(header_line)
    title_line = f'=== {title} ==='
    passed = sum(1 for r in results if r.matched)
    total = len(results)
    plain_footer = f'{passed}/{total} tests matched expected verdict.'

    tool_log = logging.getLogger('tool')
    print(f'\n{title_line}')
    print(header_line)
    print(separator)
    tool_log.info(title_line)
    tool_log.info(header_line)
    tool_log.info(separator)

    for res, cols in zip(results, rows):
        plain_row = fmt_row(cols)
        tool_log.info(plain_row)

        color = tcolors.OKGREEN if res.matched else tcolors.FAIL
        padded_match = f'{color}{cols[3].ljust(widths[3])}{tcolors.ENDC}'
        parts = [
            cols[0].ljust(widths[0]),
            cols[1].ljust(widths[1]),
            cols[2].ljust(widths[2]),
            padded_match,
        ]
        if show_detail:
            parts.append(cols[4])
        print('  '.join(parts).rstrip())

    print(separator)
    tool_log.info(separator)
    tool_log.info(plain_footer)
    summary_color = tcolors.OKGREEN if passed == total else tcolors.FAIL
    print(f'{summary_color}{plain_footer}{tcolors.ENDC}\n')

    all_passed = passed == total
    if not all_passed and fail_on_error:
        error_log(f'{title}: {total - passed} test(s) failed.')
    return all_passed
