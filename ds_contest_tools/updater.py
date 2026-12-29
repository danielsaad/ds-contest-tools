"""Automatic update notification and self-upgrade helper for ds-contest-tools."""

from __future__ import annotations

import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from . import __version__

PACKAGE_NAME = "ds-contest-tools"
PYPI_URL = f"https://pypi.org/pypi/{PACKAGE_NAME}/json"
CHECK_INTERVAL_SECONDS = 24 * 60 * 60
AUTO_CHECK_TIMEOUT_SECONDS = 1.5
UPDATE_TIMEOUT_SECONDS = 5.0

_RELEASE_RE = re.compile(r"^(\d+(?:\.\d+)*)")


def _get_cache_file() -> Path:
    """Return the local cache file path respecting XDG_CACHE_HOME."""
    base = os.environ.get("XDG_CACHE_HOME")
    cache_root = Path(base) if base else Path.home() / ".cache"
    return cache_root / PACKAGE_NAME / "version_check.json"


def _is_dev_or_prerelease(version_str: str) -> bool:
    """Return True if version_str represents a dev or pre-release build."""
    try:
        from packaging.version import Version

        parsed = Version(version_str)
        return parsed.is_devrelease or parsed.is_prerelease
    except Exception:
        return bool(re.search(r"(?:dev|alpha|beta|rc|[ab]\d)", version_str, re.IGNORECASE))


def _is_newer_version(latest: str, current: str) -> bool:
    """Return True if latest is strictly newer than current."""
    try:
        from packaging.version import Version

        return Version(latest) > Version(current)
    except Exception:
        m_latest = _RELEASE_RE.match(latest)
        m_current = _RELEASE_RE.match(current)
        if not m_latest or not m_current:
            return False
        t_latest = tuple(int(part) for part in m_latest.group(1).split("."))
        t_current = tuple(int(part) for part in m_current.group(1).split("."))
        return t_latest > t_current


def _should_skip_auto_check() -> bool:
    """Skip automatic checks in CI, non-interactive sessions, or when opted out."""
    if os.environ.get("DSCT_NO_UPDATE_CHECK", "").strip().lower() in {"1", "true", "yes"}:
        return True
    if os.environ.get("CI", "").strip().lower() in {"1", "true"}:
        return True
    if not sys.stderr.isatty():
        return True
    return False


def _load_cache() -> Optional[dict]:
    """Load cached PyPI check metadata, returning None if missing or invalid."""
    cache_file = _get_cache_file()
    try:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "checked_at" in data and "latest" in data:
            return data
    except (OSError, ValueError):
        pass
    return None


def _save_cache(latest: str) -> None:
    """Persist the latest PyPI version check with restrictive permissions."""
    cache_file = _get_cache_file()
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(cache_file.parent, 0o700)
        except OSError:
            pass
        payload = json.dumps({"checked_at": time.time(), "latest": latest})
        fd = os.open(cache_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
    except OSError:
        pass


def fetch_latest_version(timeout: float = AUTO_CHECK_TIMEOUT_SECONDS) -> Optional[str]:
    """Fetch the latest published version from PyPI using stdlib urllib."""
    req = urllib.request.Request(
        PYPI_URL,
        headers={"Accept": "application/json", "User-Agent": f"{PACKAGE_NAME}/{__version__}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            latest = data.get("info", {}).get("version")
            return latest if isinstance(latest, str) and latest else None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None


def maybe_notify_update() -> None:
    """Check (with 24h cache) and print a discrete notice if a newer version exists."""
    if _should_skip_auto_check():
        return
    if _is_dev_or_prerelease(__version__):
        return

    cache = _load_cache()
    latest: Optional[str] = None
    now = time.time()

    if cache and isinstance(cache.get("checked_at"), (int, float)):
        if (now - cache["checked_at"]) < CHECK_INTERVAL_SECONDS:
            cached_latest = cache.get("latest")
            if isinstance(cached_latest, str) and cached_latest:
                latest = cached_latest

    if latest is None:
        latest = fetch_latest_version(timeout=AUTO_CHECK_TIMEOUT_SECONDS)
        if latest is None:
            return
        _save_cache(latest)

    if _is_newer_version(latest, __version__):
        print(
            f'Nova versão disponível: {__version__} → {latest}. '
            f'Execute "dsct update" para atualizar.',
            file=sys.stderr,
        )


def _is_editable_install() -> bool:
    """Detect whether the package is installed in editable mode (PEP 610)."""
    try:
        dist = importlib.metadata.distribution(PACKAGE_NAME)
        direct_url = dist.read_text("direct_url.json")
        if not direct_url:
            return False
        data = json.loads(direct_url)
        return bool(data.get("dir_info", {}).get("editable"))
    except (importlib.metadata.PackageNotFoundError, OSError, ValueError):
        return False


def _is_pipx_install() -> bool:
    """Detect whether the CLI is running inside a pipx virtual environment."""
    return "pipx" in Path(sys.executable).parts and "venvs" in Path(sys.executable).parts


def update_package() -> int:
    """Force a PyPI check and upgrade ds-contest-tools in the active environment."""
    latest = fetch_latest_version(timeout=UPDATE_TIMEOUT_SECONDS)
    if latest is None:
        print(
            "Não foi possível consultar o PyPI para verificar atualizações.",
            file=sys.stderr,
        )
        return 1

    _save_cache(latest)

    if _is_editable_install():
        print(
            f"{PACKAGE_NAME} ({__version__}) está instalado em modo editável. "
            "Atualize o repositório com 'git pull'."
        )
        if _is_newer_version(latest, __version__):
            print(f"Versão mais recente no PyPI: {latest}.")
        return 0

    if not _is_dev_or_prerelease(__version__) and not _is_newer_version(latest, __version__):
        print(f"{PACKAGE_NAME} {__version__} já está na versão mais recente.")
        return 0

    print(f"Atualizando {PACKAGE_NAME}: {__version__} → {latest}...")

    if _is_pipx_install() and shutil.which("pipx"):
        cmd = ["pipx", "upgrade", PACKAGE_NAME]
    else:
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", PACKAGE_NAME]

    result = subprocess.run(cmd, check=False)
    if result.returncode == 0:
        print(f"{PACKAGE_NAME} atualizado com sucesso.")
    else:
        print(
            f"Falha ao atualizar {PACKAGE_NAME}. "
            f"Tente executar manualmente: {' '.join(cmd)}",
            file=sys.stderr,
        )
    return result.returncode
