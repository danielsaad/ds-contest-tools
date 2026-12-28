import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from .logger import tcolors

_BOUNDS_HIT_RE = re.compile(r'^"(.+)":(.*)$')
_CONSTANT_BOUNDS_RE = re.compile(r'^constant-bounds "(.+)":\s+(\S+)\s+(\S+)$')
_FEATURE_RE = re.compile(r'^feature "(.+)":(.*)$')


@dataclass
class VariableCoverage:
    """Aggregated min/max bounds hit coverage for a named validator variable."""

    name: str
    lower_bound: Optional[str] = None
    upper_bound: Optional[str] = None
    min_hit_tests: list[str] = field(default_factory=list)
    max_hit_tests: list[str] = field(default_factory=list)

    @property
    def min_hit(self) -> bool:
        return bool(self.min_hit_tests)

    @property
    def max_hit(self) -> bool:
        return bool(self.max_hit_tests)

    @property
    def fully_covered(self) -> bool:
        return self.min_hit and self.max_hit

    def bounds_label(self) -> str:
        if self.lower_bound is None and self.upper_bound is None:
            return '-'
        low = self.lower_bound if self.lower_bound not in (None, '?') else '?'
        high = self.upper_bound if self.upper_bound not in (None, '?') else '?'
        if low == '?' and high == '?':
            return 'dynamic'
        return f'[{low}, {high}]'


@dataclass
class FeatureCoverage:
    """Aggregated hit coverage for a testlib validator feature."""

    name: str
    hit_tests: list[str] = field(default_factory=list)

    @property
    def hit(self) -> bool:
        return bool(self.hit_tests)


@dataclass
class ValidatorOverview:
    """Aggregated testlib --testOverviewLogFileName data across all inputs."""

    variables: dict[str, VariableCoverage] = field(default_factory=dict)
    features: dict[str, FeatureCoverage] = field(default_factory=dict)
    tests_analyzed: int = 0

    @property
    def has_data(self) -> bool:
        return bool(self.variables or self.features)

    def merge_log(self, test_name: str, log_text: str) -> None:
        """Parse one test's overview log output and merge it into this summary."""
        if not log_text.strip():
            return
        self.tests_analyzed += 1
        for raw_line in log_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            m_const = _CONSTANT_BOUNDS_RE.match(line)
            if m_const:
                var_name, low, high = m_const.group(1), m_const.group(2), m_const.group(3)
                cov = self.variables.setdefault(var_name, VariableCoverage(name=var_name))
                if cov.lower_bound is None:
                    cov.lower_bound = low
                elif cov.lower_bound != low:
                    cov.lower_bound = '?'
                if cov.upper_bound is None:
                    cov.upper_bound = high
                elif cov.upper_bound != high:
                    cov.upper_bound = '?'
                continue

            m_feat = _FEATURE_RE.match(line)
            if m_feat:
                feat_name, rest = m_feat.group(1), m_feat.group(2).split()
                fcov = self.features.setdefault(feat_name, FeatureCoverage(name=feat_name))
                if 'hit' in rest and test_name not in fcov.hit_tests:
                    fcov.hit_tests.append(test_name)
                continue

            m_hit = _BOUNDS_HIT_RE.match(line)
            if m_hit:
                var_name, rest = m_hit.group(1), m_hit.group(2).split()
                cov = self.variables.setdefault(var_name, VariableCoverage(name=var_name))
                if 'min-value-hit' in rest and test_name not in cov.min_hit_tests:
                    cov.min_hit_tests.append(test_name)
                if 'max-value-hit' in rest and test_name not in cov.max_hit_tests:
                    cov.max_hit_tests.append(test_name)


def format_test_list(tests: list[str], limit: int = 5) -> str:
    """Format a list of test case names compactly."""
    if not tests:
        return '-'
    if len(tests) <= limit:
        return ', '.join(tests)
    return f"{', '.join(tests[:limit])} (+{len(tests) - limit})"


def print_validator_overview_cli(overview: ValidatorOverview, problem_name: str) -> None:
    """Print validator bounds/features coverage table to terminal and tool.log."""
    if not overview.has_data:
        return

    tool_log = logging.getLogger('tool')

    if overview.variables:
        rows = []
        covered_vars = 0
        for cov in overview.variables.values():
            if cov.fully_covered:
                covered_vars += 1
            min_text = f'OK ({format_test_list(cov.min_hit_tests)})' if cov.min_hit else 'MISSING'
            max_text = f'OK ({format_test_list(cov.max_hit_tests)})' if cov.max_hit else 'MISSING'
            rows.append((cov.name, cov.bounds_label(), min_text, cov.min_hit, max_text, cov.max_hit))

        headers = ('Variable', 'Bounds', 'Min Hit', 'Max Hit')
        widths = [
            max(len(headers[0]), *(len(r[0]) for r in rows)),
            max(len(headers[1]), *(len(r[1]) for r in rows)),
            max(len(headers[2]), *(len(r[2]) for r in rows)),
            max(len(headers[3]), *(len(r[4]) for r in rows)),
        ]

        def fmt_row(cols):
            return '  '.join(c.ljust(w) for c, w in zip(cols, widths))

        header_line = fmt_row(headers)
        separator = '-' * len(header_line)
        title_line = f'=== Validator Bounds Coverage: {problem_name} ({overview.tests_analyzed} tests) ==='

        print(f'\n{title_line}')
        print(header_line)
        print(separator)
        tool_log.info(title_line)
        tool_log.info(header_line)
        tool_log.info(separator)

        for name, bounds, min_text, min_ok, max_text, max_ok in rows:
            plain_row = fmt_row((name, bounds, min_text, max_text))
            tool_log.info(plain_row)

            min_color = tcolors.OKGREEN if min_ok else tcolors.WARNING
            max_color = tcolors.OKGREEN if max_ok else tcolors.WARNING
            print(
                f'{name.ljust(widths[0])}  '
                f'{bounds.ljust(widths[1])}  '
                f'{min_color}{min_text.ljust(widths[2])}{tcolors.ENDC}  '
                f'{max_color}{max_text.ljust(widths[3])}{tcolors.ENDC}'
            )

        print(separator)
        tool_log.info(separator)
        footer_plain = f'{covered_vars}/{len(rows)} variables hit both min and max bounds.'
        tool_log.info(footer_plain)
        footer_color = tcolors.OKGREEN if covered_vars == len(rows) else tcolors.WARNING
        print(f'{footer_color}{footer_plain}{tcolors.ENDC}\n')

    if overview.features:
        f_rows = []
        hit_features = 0
        for fcov in overview.features.values():
            if fcov.hit:
                hit_features += 1
            status_text = 'HIT' if fcov.hit else 'MISSING'
            f_rows.append((fcov.name, status_text, fcov.hit, format_test_list(fcov.hit_tests)))

        f_headers = ('Feature', 'Status', 'Tests')
        f_widths = [
            max(len(f_headers[0]), *(len(r[0]) for r in f_rows)),
            max(len(f_headers[1]), *(len(r[1]) for r in f_rows)),
            max(len(f_headers[2]), *(len(r[3]) for r in f_rows)),
        ]

        def fmt_f_row(cols):
            return '  '.join(c.ljust(w) for c, w in zip(cols, f_widths))

        f_header_line = fmt_f_row(f_headers)
        f_sep = '-' * len(f_header_line)
        f_title = f'=== Validator Features Coverage: {problem_name} ==='

        print(f_title)
        print(f_header_line)
        print(f_sep)
        tool_log.info(f_title)
        tool_log.info(f_header_line)
        tool_log.info(f_sep)

        for name, status_text, is_hit, tests_str in f_rows:
            tool_log.info(fmt_f_row((name, status_text, tests_str)))
            color = tcolors.OKGREEN if is_hit else tcolors.WARNING
            print(
                f'{name.ljust(f_widths[0])}  '
                f'{color}{status_text.ljust(f_widths[1])}{tcolors.ENDC}  '
                f'{tests_str.ljust(f_widths[2])}'
            )

        print(f_sep)
        tool_log.info(f_sep)
        f_footer = f'{hit_features}/{len(f_rows)} features hit.'
        tool_log.info(f_footer)
        f_color = tcolors.OKGREEN if hit_features == len(f_rows) else tcolors.WARNING
        print(f'{f_color}{f_footer}{tcolors.ENDC}\n')
