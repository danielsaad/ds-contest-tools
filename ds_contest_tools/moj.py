import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from .config import custom_key
from .enumarate.statement_files import StatementFiles
from .logger import error_log, info_log, warning_log
from .util.fileutils import has_lines
from .util.jsonutils import parse_json
from .util.utils import check_problem_metadata, check_subprocess_output, get_io_samples


MOJ_LUA_FILTER = Path(__file__).resolve().parent / 'files' / 'moj' / 'moj_convert_filters.lua'


def remove_empty_sections(filepath: str, output_path: Optional[str] = None) -> None:
    """Remove empty Markdown sections (headers without body content)."""
    with open(filepath, 'r', encoding='utf-8') as f:
        markdown_text = f.read()

    pattern = r'^(#{1,6}\s+.*)$'
    parts = re.split(pattern, markdown_text, flags=re.MULTILINE)

    result = [parts[0]]
    i = 1
    while i < len(parts):
        header = parts[i]
        content = parts[i + 1] if i + 1 < len(parts) else ''
        if content.strip():
            result.append(header)
            result.append(content)
        i += 2

    target_path = output_path or filepath
    with open(target_path, 'w', encoding='utf-8') as f:
        f.write(''.join(result))


def resolve_moj_bin(moj_bin: Optional[str] = None) -> str:
    """Resolve the MOJ CLI binary from CLI flag, MOJ_BIN env var, or PATH."""
    candidate = moj_bin or os.environ.get('MOJ_BIN')
    if candidate:
        expanded = os.path.expanduser(candidate)
        if os.path.isfile(expanded) and os.access(expanded, os.X_OK):
            return expanded
        found = shutil.which(expanded)
        if found:
            return found
        error_log(f"MOJ CLI not found or not executable: '{candidate}'.")
    found = shutil.which('moj')
    if found:
        return found
    error_log(
        "MOJ CLI ('moj') is required for MOJ conversion but was not found. "
        "Add it to PATH, set MOJ_BIN, or pass --moj-bin."
    )
    return ''


def resolve_pandoc_bin() -> str:
    """Resolve the pandoc binary from PATH, aborting if missing."""
    found = shutil.which('pandoc')
    if found:
        return found
    error_log("pandoc is required for MOJ conversion but was not found in PATH.")
    return ''


class moj_converter:
    def __init__(self, problem_folder: str, output_folder: str, moj_bin: Optional[str] = None):
        self.problem_folder = problem_folder
        self.output_folder = output_folder
        self.moj_bin_arg = moj_bin
        self.moj_bin = ''
        self.pandoc_bin = ''
        self.problem_metadata = parse_json(
            os.path.join(problem_folder, 'problem.json'))

    def convert_to_moj(self) -> None:
        check_problem_metadata(self.problem_metadata)
        self.pandoc_bin = resolve_pandoc_bin()
        self.moj_bin = resolve_moj_bin(self.moj_bin_arg)
        self.setup_moj_dirs()
        self.fill_conf()
        self.fill_author()
        self.fill_tags()
        self.copy_tests()
        self.copy_images()
        self.copy_solutions()
        self.generate_statement_md()
        self.adjust_checker()
        self.adjust_title()
        self.remove_dummy_python_sol()

    def copy_images(self) -> None:
        info_log('Copying images')

        images = [
            p for p in Path(self.problem_folder).iterdir()
            if p.is_file() and p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.tiff'}
        ]

        for img in images:
            dst_path = pathlib.Path(self.output_folder, 'docs', img.name)
            shutil.copy2(img, dst_path)
            info_log(f'Copied image {img.name} to {dst_path}')

    def _build_pandoc_tex(self, statement_folder: str) -> str:
        """Build the intermediate LaTeX document fed to pandoc."""
        interactive = bool(self.problem_metadata['problem'].get('interactive', False))
        lines = [
            r'\documentclass{article}',
        ]
        if has_lines(statement_folder, StatementFiles.PREAMBLE):
            lines.append(r'\input{statement/preamble.tex}')
        lines.extend([
            r'\usepackage[utf8]{inputenc}',
            r'\usepackage{amsfonts,amsmath,amssymb}',
            r'\usepackage{colortbl}',
            r'\usepackage{enumerate}',
            r'\usepackage[brazilian]{babel}',
            r'\usepackage[boxed,algoruled,linesnumbered,vlined,longend]{algorithm2e}',
            r'\begin{document}',
            '',
            r'\input{statement/description.tex}',
            '',
            r'\section*{Entrada}',
            r'\input{statement/input.tex}',
            '',
            r'\section*{Saída}',
            r'\input{statement/output.tex}',
        ])
        if interactive and os.path.isfile(os.path.join(statement_folder, StatementFiles.INTERACTOR.filename)):
            lines.extend([
                '',
                r'\section*{Interação}',
                r'\input{statement/interactor.tex}',
            ])
        if has_lines(statement_folder, StatementFiles.NOTES):
            lines.extend([
                '',
                r'\section*{Notas}',
                r'\input{statement/notes.tex}',
            ])
        lines.extend([
            '',
            r'\end{document}',
            '',
        ])
        return '\n'.join(lines)

    def generate_statement_md(self) -> None:
        """Convert the problem statement to docs/enunciado.md using pandoc."""
        statement_folder = os.path.join(self.problem_folder, 'statement')
        if not os.path.isdir(statement_folder):
            warning_log(f'Statement folder not found at {statement_folder}, skipping enunciado.md.')
            return

        md_file = os.path.join(self.output_folder, 'docs', 'enunciado.md')
        info_log(f'Creating {md_file}')

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_statement = os.path.join(tmp_dir, 'statement')
            shutil.copytree(statement_folder, tmp_statement)
            tmp_tex = os.path.join(tmp_dir, 'enunciado.tex')
            with open(tmp_tex, 'w', encoding='utf-8') as f:
                f.write(self._build_pandoc_tex(statement_folder))

            cmd = [
                self.pandoc_bin,
                tmp_tex,
                '-t', 'markdown',
                '--lua-filter', str(MOJ_LUA_FILTER),
                '-o', md_file,
                '--mathjax',
                '--shift-heading-level-by=1',
            ]
            p = subprocess.run(
                cmd,
                cwd=tmp_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            check_subprocess_output(p, 'Pandoc conversion to enunciado.md failed.')

        remove_empty_sections(md_file)

    def adjust_checker(self) -> None:
        """Adapt src/checker.cpp to MOJ format using the MOJ CLI."""
        checker_path = os.path.abspath(os.path.join(self.problem_folder, 'src', 'checker.cpp'))
        if not os.path.isfile(checker_path):
            warning_log(f'No checker found at {checker_path}, skipping checker adjustment.')
            return
        info_log(f'Adjusting checker at {checker_path}')
        cmd = [self.moj_bin, 'checker', self.output_folder, checker_path]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        check_subprocess_output(p, 'Failed to adjust checker with MOJ CLI.')

    def adjust_title(self) -> None:
        """Update or create .moj-id with the problem title and markdown format."""
        moj_id_path = os.path.join(self.output_folder, '.moj-id')
        title = self.problem_metadata['problem']['title']
        if os.path.isfile(moj_id_path):
            info_log(f'Adjusting title in {moj_id_path}')
            with open(moj_id_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            info_log(f'Creating {moj_id_path}')
            data = {}
        data['title'] = title
        data['format'] = 'md'
        with open(moj_id_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            f.write('\n')

    def remove_dummy_python_sol(self) -> None:
        """Remove sols/good/sol.py only if it is not a legitimate AC solution."""
        solutions = self.problem_metadata.get('solutions', {})
        legitimate_ac: set[str] = set()
        main_ac = solutions.get('main-ac', '')
        if isinstance(main_ac, str) and main_ac:
            legitimate_ac.add(os.path.basename(main_ac))
        for alt in solutions.get('alternative-ac', []):
            if isinstance(alt, str) and alt:
                legitimate_ac.add(os.path.basename(alt))

        if 'sol.py' in legitimate_ac:
            return

        dummy_solution_path = Path(self.output_folder, 'sols', 'good', 'sol.py')
        if dummy_solution_path.exists():
            info_log(f'Removing dummy python solution at {dummy_solution_path}')
            dummy_solution_path.unlink()

    def fill_conf(self) -> None:
        conf_file = os.path.join(self.output_folder, 'conf')
        info_log(f'Creating conf file {conf_file}')
        with open(conf_file, 'w') as ouf:
            rss_limit = self.problem_metadata['problem']['memory_limit_mb']
            print(f'MEMLIMITMB={rss_limit}', file=ouf)
            print('TLMOD[calibrafactor]=1.35', file=ouf)
            print('ULIMITS[-u]=10000', file=ouf)
            print('ALLOWPARALLELTEST=y', file=ouf)
            print('TLMOD[java.drift]=0.25', file=ouf)
            print('TLMOD[c.drift]=0.25', file=ouf)
            print('TLMOD[cpp.drift]=0.25', file=ouf)
            print('TLMOD[py.drift]=0.25', file=ouf)

    def fill_author(self) -> None:
        info_log('Creating author file')
        author_file = os.path.join(self.output_folder, 'author')
        with open(author_file, 'w') as ouf:
            author_str = f"{self.problem_metadata['author']['name']}"
            event_str = self.problem_metadata['problem']['event']
            output_str = author_str
            if event_str != '':
                output_str += f' ({event_str})'
            print(output_str, file=ouf)

    def fill_tags(self) -> None:
        """Recover the tags from json and fill the tags file."""
        info_log('Creating tags file')
        tag_file = os.path.join(self.output_folder, 'tags')
        with open(tag_file, 'w') as ouf:
            tags = list(self.problem_metadata['problem']['subject']['en_us'])
            if 'pt_br' in self.problem_metadata['problem']['subject'].keys():
                tags += self.problem_metadata['problem']['subject']['pt_br']
            for t in tags:
                print(f'#{t}', file=ouf)

    def copy_tests(self) -> None:
        info_log('Copying input and output')
        input_folder = os.path.join(self.problem_folder, 'input')
        output_folder = os.path.join(self.problem_folder, 'output')
        moj_input_folder = os.path.join(self.output_folder, 'tests', 'input')
        moj_output_folder = os.path.join(self.output_folder, 'tests', 'output')

        for folder in (moj_input_folder, moj_output_folder):
            if os.path.isdir(folder):
                for existing in os.listdir(folder):
                    existing_path = os.path.join(folder, existing)
                    if os.path.isfile(existing_path):
                        os.remove(existing_path)

        test_files = [
            f for f in os.listdir(input_folder)
            if os.path.isfile(os.path.join(input_folder, f)) and not f.endswith('.interactive')
        ]
        test_files.sort(key=custom_key)

        io_samples = get_io_samples(self.problem_metadata) or 0
        if io_samples > len(test_files):
            warning_log(
                f'build.io_samples is {io_samples}, but only {len(test_files)} test file(s) exist in input/.')
            io_samples = len(test_files)

        sample_files = test_files[:io_samples]
        private_files = test_files[io_samples:]

        info_log('Creating sample files')
        for idx, fname in enumerate(sample_files, start=1):
            shutil.copy2(
                os.path.join(input_folder, fname),
                os.path.join(moj_input_folder, f'sample{idx}'))
            shutil.copy2(
                os.path.join(output_folder, fname),
                os.path.join(moj_output_folder, f'sample{idx}'))
            info_log(f'Created sample{idx} from test {fname}')

        pad = len(str(len(private_files))) if private_files else 1
        for idx, fname in enumerate(private_files, start=1):
            dst_name = str(idx).zfill(pad)
            shutil.copy2(
                os.path.join(input_folder, fname),
                os.path.join(moj_input_folder, dst_name))
            shutil.copy2(
                os.path.join(output_folder, fname),
                os.path.join(moj_output_folder, dst_name))

    def copy_solutions(self) -> None:
        info_log('Copying Solutions')
        main_ac_file = os.path.join(
            self.problem_folder, 'src', self.problem_metadata['solutions']['main-ac'])
        alternative_ac_files = [
            os.path.join(self.problem_folder, 'src', x)
            for x in self.problem_metadata['solutions']['alternative-ac']]
        tle_files = [
            os.path.join(self.problem_folder, 'src', x)
            for x in self.problem_metadata['solutions']['time-limit']]
        wa_files = [
            os.path.join(self.problem_folder, 'src', x)
            for x in self.problem_metadata['solutions']['wrong-answer']]
        shutil.copyfile(main_ac_file, os.path.join(
            self.output_folder, 'sols', 'good', os.path.basename(main_ac_file)))
        for aac in alternative_ac_files:
            shutil.copyfile(aac, os.path.join(
                self.output_folder, 'sols', 'good', os.path.basename(aac)))
        for tle in tle_files:
            shutil.copyfile(tle, os.path.join(
                self.output_folder, 'sols', 'slow', os.path.basename(tle)))
        for wa in wa_files:
            shutil.copyfile(wa, os.path.join(
                self.output_folder, 'sols', 'wrong', os.path.basename(wa)))

    def setup_moj_dirs(self) -> None:
        """Create MOJ problem directory structure."""
        info_log('Setting up directories')
        dirs = ['docs', 'sols', 'tests', 'generator', 'scripts']
        for d in dirs:
            os.makedirs(os.path.join(self.output_folder, d), exist_ok=True)
        os.makedirs(os.path.join(self.output_folder, 'tests', 'input'), exist_ok=True)
        os.makedirs(os.path.join(self.output_folder, 'tests', 'output'), exist_ok=True)
        os.makedirs(os.path.join(self.output_folder, 'sols', 'good'), exist_ok=True)
        os.makedirs(os.path.join(self.output_folder, 'sols', 'slow'), exist_ok=True)
        os.makedirs(os.path.join(self.output_folder, 'sols', 'wrong'), exist_ok=True)


def convert_to_moj(problem_folder: str, output_folder: str, moj_bin: Optional[str] = None) -> None:
    mc = moj_converter(problem_folder, output_folder, moj_bin=moj_bin)
    mc.convert_to_moj()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('problem_folder', help='Input folder in DS format')
    parser.add_argument('output_folder', help='Output folder for MOJ problem')
    parser.add_argument('--moj-bin', help='Path to MOJ CLI binary')
    args = parser.parse_args()
    convert_to_moj(args.problem_folder, args.output_folder, moj_bin=args.moj_bin)


if __name__ == '__main__':
    main()
