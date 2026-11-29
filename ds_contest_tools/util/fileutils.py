import os
import shutil
import zipfile
from math import floor, log10

from .jsonutils import parse_json
from ..logger import error_log
from .utils import verify_path

from ds_contest_tools.enumarate.statement_files import StatementFiles


def rename_io(io_folder: str) -> None:
    """Renames files in the given directory by adding leading zeros to 
    the filenames for numerical sorting purposes.

    Args:
        io_folder: The path of the directory to rename files in.
    """
    if os.path.isdir(io_folder):
        files = os.listdir(io_folder)
        fcount = len(files)
        if (fcount == 0):
            return
        zeros = floor(log10(fcount)) + 1
        for f in files:
            src = os.path.join(io_folder, f)
            dst = os.path.join(io_folder, f.zfill(zeros))
            os.rename(src, dst)


def recursive_overwrite(src: str, dest: str, ignore=None) -> None:
    """Recursively creates folders to 'dest' path and copies files 
    from 'src' to 'dest'.

    Args:
        src: The path to the source file or directory.
        dest: The path to the destination directory.
        ignore: A function that takes two arguments: the directory being visited, 
                                     and a list of its contents, and returns a set of the files and/or 
                                     directories to ignore. Default is None.
    """
    if os.path.isdir(src):
        if not os.path.isdir(dest):
            os.makedirs(dest)
        files = os.listdir(src)
        if ignore is not None:
            ignored = ignore(src, files)
        else:
            ignored = set()
        for f in files:
            if f not in ignored:
                recursive_overwrite(os.path.join(src, f),
                                    os.path.join(dest, f),
                                    ignore)
    else:
        shutil.copyfile(src, dest)


def copy_directory(source: str, dest: str) -> None:
    """Recursively copies the directory structure and files 
    from the source directory to the destination directory,
    overwriting existing files.

    Args:
        source: The path to the source directory.
        dest: The path to the destination directory.
    """
    for root, dirs, files in os.walk(source):
        if not os.path.isdir(root):
            os.makedirs(root)

        for file in files:
            rel_path = root.replace(source, '').lstrip(os.sep)
            dest_path = os.path.join(dest, rel_path)

            if not os.path.isdir(dest_path):
                os.makedirs(dest_path)
            if (dirs and files):
                shutil.copyfile(os.path.join(root, file),
                                os.path.join(dest_path, file))


def get_statement_file(statement_folder: str, statement_file: StatementFiles) -> str:
    """Return the path to one statement file of the problem.

    Args:
        statement_folder: Path to the statement folder.
        statement_file: Which statement file to retrieve.

    Returns:
        The path to the statement file.
    """
    filepath = os.path.join(statement_folder, statement_file.filename)
    verify_path(filepath)
    return filepath

def unserialize_file(file_path:str)->str:
    """ Returns the content from a plain text file 

    Args:
        file_path: path to the file to be read

    Returns: 
        A string containing the file's content
    """
    content = ''
    with open(file_path,'r') as fp:
       content = fp.read()
    return content
 
def check_interactive_problem(problem_dir: str) -> bool:
    """Checks whether the problem is interactive based on the metadata.

    Args:
        problem_dir: Path to the problem directory.

    Returns:
        True if the problem is interactive, False otherwise.
    """
    metadata_path = os.path.join(problem_dir, 'problem.json')
    verify_path(metadata_path)
    problem_metadata = parse_json(metadata_path)
    if 'problem' not in problem_metadata or 'interactive' not in problem_metadata['problem']:
        error_log("Interactive value in problem.json is not defined.")
    return problem_metadata['problem']['interactive']

MIN_CONTENT_LINE_LENGTH = 5

def has_lines(statement_folder: str, statement_file: StatementFiles) -> bool:
    """Checks whether a statement file has content.

    A file has content when at least one line is longer than
    `MIN_CONTENT_LINE_LENGTH` characters, ignoring surrounding whitespace.
    A missing file counts as empty.

    Args:
        statement_folder: Path to the statement folder.
        statement_file: The statement file to check.

    Returns:
        True if the file has content, False otherwise.
    """
    filepath = os.path.join(statement_folder, statement_file.filename)
    if not os.path.isfile(filepath):
        return False
    with open(filepath, 'r') as f:
        return any(len(line.strip()) > MIN_CONTENT_LINE_LENGTH for line in f)

def unzip_package(path: str) -> None:
    """Unzips the package at the given path.

    Args:
        path: The path to the package.
    """
    verify_path(path)
    if not zipfile.is_zipfile(path):
        error_log("Package is not a zip file: {}.".format(path))
    with zipfile.ZipFile(path, 'r') as zip_ref:
        zip_ref.extractall(path.split('.')[0])
