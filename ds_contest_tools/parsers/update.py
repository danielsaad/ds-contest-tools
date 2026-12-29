import sys

from ..updater import update_package


def process_update() -> None:
    """Update ds-contest-tools to the latest version available on PyPI."""
    exit_code = update_package()
    if exit_code != 0:
        sys.exit(exit_code)


def add_parser(subparsers) -> None:
    """Add a subparser for the 'update' command.

    Args:
        subparsers: The argparse subparsers object.
    """
    parser_update = subparsers.add_parser(
        'update', help='update ds-contest-tools to the latest version from PyPI'
    )
    parser_update.set_defaults(function=lambda _options: process_update())
