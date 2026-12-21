"""Create uv.lock for a generated Python project."""

import shutil
import subprocess
import sys
from pathlib import Path


def lock_project(directory: Path) -> bool:
    """Run "uv lock" in the directory, and return whether it created uv.lock.

    This is skipped if uv is not installed, and a failure only produces a warning,
    because the user can create the lock file later with scripts/ensure_venv.bash.
    The CI workflow needs the lock file to be up to date.
    """
    if shutil.which('uv') is None:
        return False
    print('Creating uv.lock...', file=sys.stderr)
    result = subprocess.run(
        ['uv', 'lock'], cwd=directory, stdin=subprocess.DEVNULL, check=False
    )
    if result.returncode != 0:
        print('new-project: warning: "uv lock" failed', file=sys.stderr)
        return False
    return True
