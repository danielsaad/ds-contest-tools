from getpass import getpass

from ..util.jsonutils import write_to_json
from ..util.utils import get_secrets_path
from .common import *


def process_set_keys() -> None:
    """Prompts the user to enter their Polygon API keys and saves them to a local file."""
    api_key = getpass("API key: ")
    if not api_key:
        error_log("API key can't be empty.")
    secret = getpass("API secret: ")
    if not secret:
        error_log("API secret can't be empty.")
    keys = {
        'apikey': api_key,
        'secret': secret
    }
    secrets_path = get_secrets_path()
    secrets_dir = os.path.dirname(secrets_path)
    os.makedirs(secrets_dir, exist_ok=True)
    os.chmod(secrets_dir, 0o700)
    write_to_json(secrets_path, keys)
    os.chmod(secrets_path, 0o600)
    info_log(f'Keys saved to {secrets_path}.')


def add_parser(subparsers) -> None:
    """
    Add a subparser for the 'polygon_keys' command.

    Args:
        subparsers: The argparse subparsers object.
    """
    keys_parser = subparsers.add_parser(
        'set_keys', help='set polygon api keys')
    keys_parser.set_defaults(function=lambda _: process_set_keys())
