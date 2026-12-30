import logging
import os
import queue
import subprocess
import time
from multiprocessing import Event, Manager, Pipe, Process, Queue
from multiprocessing.connection import Connection
from multiprocessing.managers import DictProxy
from signal import SIGKILL

import psutil

from .config import custom_key
from .logger import debug_log, error_log, info_log, tcolors, warning_log
from ds_contest_tools.enumarate.status import Status
from ds_contest_tools.enumarate.problem_answer import ProblemAnswer
from ds_contest_tools.models.problem import Problem
from ds_contest_tools.models.solution import Solution
from ds_contest_tools.models.statistics import Statistic
from ds_contest_tools.models.tests import Test
from ds_contest_tools.util.fileutils import check_interactive_problem
from ds_contest_tools.util.utils import make_stack_limit_preexec


def run_binary(problem_obj: Problem, solution: Solution, input_files: list, output_dict, pids: Queue,
               pace: int, begin: int) -> None:
    """
    Runs the compiled binary for a given solution and populates the output dictionary.

    Args:
        problem_obj: The problem object.
        solution: The solution object containing the executable.
        input_files: The list of input files.
        output_dict (Dict[int, Test]): The dictionary to populate with the test results.
        pids: The queue to add PIDs to.
        pace: The number of input files to process at a time.
        begin: The index of the first file to process.

    """
    ans_folder = os.path.join(problem_obj.problem_dir, 'output')
    interactive: bool = check_interactive_problem(problem_obj.problem_dir)
    interactor_bin: str = os.path.join(problem_obj.problem_dir, 'bin', 'interactor')
    stack_limit_fn = make_stack_limit_preexec(problem_obj.memory_limit)

    conn_sender, con_recv = Pipe()
    for i in range(begin, len(input_files), pace):
        ans_file: str = os.path.join(ans_folder, input_files[i])
        fname_in: str = os.path.join(problem_obj.input_folder, input_files[i])
        fname_out: str = os.path.join(solution.output_path, input_files[i])

        status: Status = Status.AC
        checker_output: str = None
        memory_info: tuple = (0, 0)
        interactor_returncode: int = 0
        interactor_stderr: str = ''
        local_time_start = time.perf_counter()
        local_time_end = 0
        total_time_elapsed = 0
        if interactive:
            i_r, s_w = os.pipe()
            s_r, i_w = os.pipe()
            interactor_proc = subprocess.Popen(
                [interactor_bin, fname_in, fname_out],
                stdin=i_r, stdout=i_w, stderr=subprocess.PIPE, text=True,
                preexec_fn=stack_limit_fn)
            p = subprocess.Popen(
                solution.exec_args,
                stdin=s_r, stdout=s_w, stderr=subprocess.PIPE, text=True,
                preexec_fn=stack_limit_fn)
            os.close(i_r)
            os.close(s_w)
            os.close(s_r)
            os.close(i_w)
            pids.put([p.pid, conn_sender])
            try:
                _, stderr = p.communicate(
                    timeout=2 * problem_obj.time_limit)
                if p.returncode < 0 or stderr:
                    status = Status.RE
            except subprocess.TimeoutExpired:
                status = Status.HARD_TLE
                p.kill()
                interactor_proc.kill()
                _, stderr = p.communicate()
            finally:
                try:
                    _, interactor_stderr = interactor_proc.communicate(
                        timeout=2 * problem_obj.time_limit)
                except subprocess.TimeoutExpired:
                    interactor_proc.kill()
                    _, interactor_stderr = interactor_proc.communicate()
                interactor_returncode = interactor_proc.returncode
                local_time_end = time.perf_counter()
                total_time_elapsed = local_time_end - local_time_start
                memory_info = con_recv.recv()
        else:
            with open(fname_in, 'r') as inf, open(fname_out, 'w') as ouf:
                p = subprocess.Popen(solution.exec_args,
                                     stdin=inf, stdout=ouf, stderr=subprocess.PIPE, text=True,
                                     preexec_fn=stack_limit_fn)
                pids.put([p.pid, conn_sender])
                try:
                    _, stderr = p.communicate(
                        timeout=2 * problem_obj.time_limit)
                    if p.returncode < 0 or stderr:
                        status = Status.RE
                except subprocess.TimeoutExpired:
                    status = Status.HARD_TLE
                    p.kill()
                    _, stderr = p.communicate()
                finally:
                    local_time_end = time.perf_counter()
                    total_time_elapsed = local_time_end - local_time_start
                    memory_info = con_recv.recv()
        if memory_info[1] != Status.AC:
            status = Status.MLE
            if total_time_elapsed > problem_obj.time_limit:
                status = Status.TLE_MLE
        elif status == Status.AC:
            if interactive and interactor_returncode != 0:
                checker_output = interactor_stderr
                if checker_output.startswith('wrong answer'):
                    status = Status.WA
                elif checker_output.startswith('FAIL'):
                    warning_log('Input ' + os.path.basename(fname_in) +
                                ': FAIL: maybe the jury solution or the interactor are not correct')
                    status = Status.FAIL
                else:
                    status = Status.PE
            else:
                status, checker_output = run_checker(
                    ans_file, fname_in, fname_out, problem_obj.problem_dir)
            if total_time_elapsed > problem_obj.time_limit and status == Status.AC:
                status = Status.SOFT_TLE

        test_info: Test = Test(i, total_time_elapsed,
                               memory_info[0], status, checker_output)
        output_dict[i] = test_info
    con_recv.close()
    conn_sender.close()


def run(problem_obj: Problem, solution: Solution, cpu_number: int) -> None:
    """
    Runs a solution to a given problem using multiple threads.

    Args:
        problem_obj: The problem to solve.
        solution: The solution to the problem.
        cpu_number: The number of CPU cores to use.

    """
    output_folder: str = solution.output_path
    os.makedirs(output_folder, exist_ok=True)
    debug_log(f'Run solution {solution.solution_name}')

    start_time: float = time.perf_counter()
    create_processes(problem_obj, solution, cpu_number)
    end_time: float = time.perf_counter()
    debug_log(f'Total time elapsed: {end_time - start_time:.2f}\n')


def run_checker(ans: str, inf: str, ouf: str, problem_dir: str) -> tuple:
    """
    Runs the checker binary file and returns the status and checker output.

    Args:
        ans: The path to the answer file.
        inf: The path to the input file.
        ouf: The path to the output file.
        problem_dir: The problem directory containing the compiled checker.

    Returns:
        A tuple containing the status (one of Status.AC, Status.WA, Status.PE, or Status.FAIL) 
        and the output of the checker as a string.
    """
    fname = os.path.basename(inf)
    status = Status.AC
    checker_file: str = os.path.join(problem_dir, 'bin/checker')
    if (not os.path.isfile(inf)):
        error_log('Input ' + fname + ' not available.')
    if (not os.path.isfile(ans)):
        error_log('Answer ' + fname + ' not available.')
    command = [checker_file, inf, ouf, ans]
    p = subprocess.run(command, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    checker_output = p.stderr.decode('utf-8')
    if (checker_output.startswith('ok')):
        status = Status.AC
    elif (checker_output.startswith('wrong answer')):
        status = Status.WA
    elif (checker_output.startswith('FAIL')):
        warning_log('Input ' + fname +
                    ': FAIL: maybe the jury solution or the checker are not correct')
        status = Status.FAIL
    else:
        status = Status.PE
    return status, checker_output


def run_solutions(problem_obj: Problem, cpu_number: int) -> None:
    """
    Runs all the solutions in the given problem using the specified number of CPUs.

    Args:
        problem_obj: The problem object containing the solutions to run.
        cpu_number: The number of CPUs to use.

    """
    solutions = problem_obj.get_list_solution()
    for i in solutions:
        solution: Solution = i
        running: str = f'Running {solution.solution_name}'
        info_log(running)
        run(problem_obj, solution, cpu_number)
        solution_status(problem_obj, solution)


def create_processes(problem_obj: Problem, solution: Solution, cpu_number: int) -> None:
    """
    Creates and starts multiple processes to run a given solution with multiple input files.

    Args:
        problem_obj: A Problem object representing the problem being solved.
        solution: A Solution object representing the solution being tested.
        cpu_number: An integer representing the maximum number of CPUs to use for running the solution.

    """
    n_threads = process_cpu_number(solution.expected_result, cpu_number)
    input_files = [f for f in os.listdir(
        problem_obj.input_folder)
        if os.path.isfile(os.path.join(problem_obj.input_folder, f))
        and not f.endswith('.interactive')]
    input_files.sort(key=custom_key)
    with Manager() as manager:
        pids: Queue = Queue(maxsize=100)
        stop_monitor: Event = manager.Event()
        output_dict: DictProxy = manager.dict()
        memory_limit: int = problem_obj.memory_limit
        monitor_process = Process(target=memory_monitor, args=(
            pids, memory_limit, stop_monitor))
        monitor_process.start()

        processes = [Process(target=run_binary, args=(problem_obj, solution, input_files,
                             output_dict, pids, n_threads, idx)) for idx in range(n_threads)]
        for process in processes:
            process.start()
        for process in processes:
            process.join()
        stop_monitor.set()
        processes = Process(target=write_to_log, args=(output_dict,))
        processes.start()
        monitor_process.join()
        solution.add_tests(dict(output_dict))
        processes.join()


def write_to_log(output_dict: DictProxy) -> None:
    """
    Write test results to the debug log.

    Args:
        output_dict: Shared dictionary containing the test results.
    """
    for i in range(len(output_dict)):
        debug_log(f'Running test {i + 1}')
        if output_dict[i].status == Status.AC:
            debug_log('AC: Accepted')
        elif output_dict[i].status == Status.WA:
            debug_log('WA: Wrong answer')
        elif output_dict[i].status == Status.RE:
            debug_log('RE: Runtime error')
        elif output_dict[i].status == Status.HARD_TLE or output_dict[i].status == Status.SOFT_TLE:
            debug_log('TLE: Time limit exceeded')
        elif output_dict[i].status == Status.MLE:
            debug_log('ML: Memory limit exceeded')
        elif output_dict[i].status == Status.PE:
            debug_log('PE: Presentation Error')

        debug_log(f'Time elapsed: {output_dict[i].exec_time:.2f} seconds')
        debug_log(f'Memory: {output_dict[i].memory_usage // 1000} KB')


def solution_status(problem: Problem, solution: Solution) -> None:
    """
    Sets the solution status based on the status of its tests and 
    set solution statistics.

    Args:
        problem: The problem object.
        solution: The solution object to be evaluated.

    """
    test_cases_status: dict = dict()
    solution_result: ProblemAnswer = ProblemAnswer.WRONG
    max_runtime: float = 0
    max_memory_usage: float = 0
    ac_count: int = None
    test: Test
    for _, test in solution.tests.items():
        test_cases_status[test.status] = test_cases_status.get(
            test.status, 0) + 1
        max_runtime = max(max_runtime, test.exec_time)
        max_memory_usage = max(max_memory_usage, test.memory_usage)
        max_memory_usage = max(0, max_memory_usage)
        try:
            ac_count = test_cases_status[Status.AC]
        except KeyError:
            ac_count = 0
    statistics: Statistic = Statistic(
        ac_count, max_runtime, max_memory_usage)
    expected_status = {
        "main_ac": [Status.AC],
        "alternative_ac": [Status.AC],
        'wrong_answer': [Status.WA],
        'time_limit': [Status.HARD_TLE, Status.SOFT_TLE],
        'time_limit_or_ac': [Status.AC, Status.SOFT_TLE, Status.HARD_TLE],
        "time_limit_or_memory_limit": [Status.SOFT_TLE, Status.HARD_TLE, Status.MLE],
        'runtime_error': [Status.RE],
        'memory_limit': [Status.MLE],
        'presentation_error': [Status.PE]
    }

    for result_status, _ in test_cases_status.items():
        if result_status in expected_status[solution.expected_result]:
            solution_result = ProblemAnswer.CORRECT
        elif result_status not in expected_status[solution.expected_result] and result_status != Status.AC:
            solution_result = ProblemAnswer.WRONG
            break
    solution.solution_status = solution_result
    solution.statistics = statistics


def memory_monitor(pids: Queue, memory_limit: int, stop_monitor: Event) -> None:
    """
    Monitors the memory usage of running processes and kills them if their memory usage exceeds the given memory limit.

    Args:
        pids: A queue of tuples containing process ID and a connection object to communicate with the process.
        memory_limit: The maximum memory limit allowed for each process.
        stop_monitor: An event object to signal the monitor to stop.

    """
    mem_usage: dict = dict()
    status: dict = dict()
    while not stop_monitor.is_set():
        try:
            process = pids.get(timeout=0.5)
            process_pid: int = process[0]
            mem_usage[process_pid] = mem_usage.get(process_pid, 0)
            conn: Connection = process[1]
            process_info = psutil.Process(process_pid)
            mem_usage[process_pid] = (
                max(process_info.memory_info().rss, mem_usage[process_pid]))

            if (mem_usage[process_pid] > memory_limit):
                status[process_pid] = status.get(process_pid, Status.MLE)
                try:
                    os.kill(process_pid, SIGKILL)
                except:
                    pass
            pids.put(process)
        except queue.Empty:
            pass
        except psutil.NoSuchProcess:
            conn.send((mem_usage[process_pid],
                       status.get(process_pid, Status.AC)))


def process_cpu_number(expected_result: str, cpu_number: int) -> int:
    return 1 if expected_result == 'main_ac' else cpu_number


_STATUS_LABELS = {
    Status.AC: 'AC',
    Status.WA: 'WA',
    Status.RE: 'RE',
    Status.MLE: 'MLE',
    Status.HARD_TLE: 'TLE',
    Status.SOFT_TLE: 'TLE',
    Status.PE: 'PE',
    Status.AC_TLE: 'AC/TLE',
    Status.TLE_MLE: 'TLE/MLE',
    Status.FAIL: 'FAIL',
}


_EXPECTED_LABELS = {
    'main_ac': 'AC',
    'alternative_ac': 'AC',
    'wrong_answer': 'WA',
    'time_limit': 'TLE',
    'time_limit_or_ac': 'TLE/AC',
    'time_limit_or_memory_limit': 'TLE/MLE',
    'runtime_error': 'RE',
    'memory_limit': 'MLE',
    'presentation_error': 'PE',
}


def print_cli_summary(problem_obj: Problem) -> None:
    """Print a CLI summary table of all evaluated solutions and log it to tool.log."""
    solutions = problem_obj.get_list_solution()
    if not solutions:
        return

    rows = []
    matched_count = 0
    for solution in solutions:
        counts: dict[str, int] = {}
        for test in solution.tests.values():
            label = _STATUS_LABELS.get(test.status, test.status.name)
            counts[label] = counts.get(label, 0) + 1

        total = len(solution.tests)
        ac_count = counts.get('AC', 0)
        if not counts:
            achieved = '-'
        elif len(counts) == 1:
            achieved = next(iter(counts))
        else:
            achieved = ', '.join(f'{k}: {v}' for k, v in counts.items())

        matched = solution.solution_status == ProblemAnswer.CORRECT
        if matched:
            matched_count += 1
        match_text = 'OK' if matched else 'MISMATCH'

        max_time = solution.statistics.max_exec_time if solution.statistics else 0.0
        max_mem_mb = (
            solution.statistics.max_memory_usage / 1_000_000
            if solution.statistics else 0.0
        )

        rows.append((
            solution.solution_name,
            _EXPECTED_LABELS.get(solution.expected_result, solution.expected_result),
            achieved,
            match_text,
            matched,
            f'{ac_count}/{total}',
            f'{max_time:.2f}s',
            f'{max_mem_mb:.1f} MB',
        ))

    headers = ('Solution', 'Expected', 'Achieved', 'Match', 'Tests', 'Max Time', 'Max Mem')
    widths = [
        max(len(headers[0]), *(len(r[0]) for r in rows)),
        max(len(headers[1]), *(len(r[1]) for r in rows)),
        max(len(headers[2]), *(len(r[2]) for r in rows)),
        max(len(headers[3]), *(len(r[3]) for r in rows)),
        max(len(headers[4]), *(len(r[5]) for r in rows)),
        max(len(headers[5]), *(len(r[6]) for r in rows)),
        max(len(headers[6]), *(len(r[7]) for r in rows)),
    ]

    def fmt_row(cols):
        return '  '.join(c.ljust(w) for c, w in zip(cols, widths))

    ml_mb = problem_obj.memory_limit / 1_000_000
    header_line = fmt_row(headers)
    separator = '-' * len(header_line)
    title_line = (
        f'=== Solution Summary: {problem_obj.problem_name} '
        f'(TL: {problem_obj.time_limit:.2f}s, ML: {ml_mb:.0f} MB) ==='
    )
    report_path = os.path.join(problem_obj.problem_dir, 'report.html')
    plain_footer = (
        f'{matched_count}/{len(rows)} solutions matched expected verdict. '
        f'Full report: {report_path}'
    )

    tool_log = logging.getLogger('tool')
    print(f'\n{title_line}')
    print(header_line)
    print(separator)
    tool_log.info(title_line)
    tool_log.info(header_line)
    tool_log.info(separator)

    for sol_name, expected, achieved, match_text, matched, tests, max_time, max_mem in rows:
        plain_row = fmt_row((sol_name, expected, achieved, match_text, tests, max_time, max_mem))
        tool_log.info(plain_row)

        color = tcolors.OKGREEN if matched else tcolors.FAIL
        padded_match = f'{color}{match_text.ljust(widths[3])}{tcolors.ENDC}'
        print(
            f'{sol_name.ljust(widths[0])}  '
            f'{expected.ljust(widths[1])}  '
            f'{achieved.ljust(widths[2])}  '
            f'{padded_match}  '
            f'{tests.ljust(widths[4])}  '
            f'{max_time.ljust(widths[5])}  '
            f'{max_mem.ljust(widths[6])}'
        )

    print(separator)
    tool_log.info(separator)
    tool_log.info(plain_footer)
    summary_color = tcolors.OKGREEN if matched_count == len(rows) else tcolors.FAIL
    print(
        f'{summary_color}{matched_count}/{len(rows)} solutions matched expected verdict.{tcolors.ENDC} '
        f'Full report: {report_path}\n'
    )
