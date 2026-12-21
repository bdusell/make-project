"""Ask git about the directory the project is generated in."""

import shutil
import subprocess
from pathlib import Path

DEFAULT_BRANCH = 'main'


def _git(directory: Path, *args: str) -> str | None:
    if shutil.which('git') is None:
        return None
    result = subprocess.run(
        ['git', '-C', str(directory), *args],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def is_repository(directory: Path) -> bool:
    return _git(directory, 'rev-parse', '--git-dir') is not None


def current_branch(directory: Path) -> str | None:
    """Return the checked-out branch of the repository containing the directory, if there is one.

    This works in a repository without commits, and returns None for a detached HEAD.
    """
    return _git(directory, 'symbolic-ref', '--quiet', '--short', 'HEAD') or None
