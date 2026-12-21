"""Suggest and normalize project names."""

import json
import keyword
import re
import tomllib
from pathlib import Path


def normalize_name(raw: str) -> str:
    """Turn a string into a valid Docker container name and Python project name."""
    name = re.sub(r'[^a-z0-9_.-]+', '-', raw.strip().lower())
    name = re.sub(r'-{2,}', '-', name).strip('-_.')
    return name or 'project'


def package_name(project_name: str) -> str:
    """Return the Python import name for a project name.

    Raises:
        ValueError: If the project name does not give a valid package name.
    """
    name = re.sub(r'[-.]+', '_', project_name)
    if not name.isidentifier() or keyword.iskeyword(name):
        raise ValueError(
            f'{project_name!r} does not give a valid Python package name ({name!r});'
            ' pass --name'
        )
    return name


def _from_pyproject(directory: Path) -> str | None:
    try:
        data = tomllib.loads((directory / 'pyproject.toml').read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return None
    name = data.get('project', {}).get('name')
    return name if isinstance(name, str) else None


def _from_package_json(directory: Path) -> str | None:
    try:
        data = json.loads((directory / 'package.json').read_text())
    except (OSError, json.JSONDecodeError):
        return None
    name = data.get('name') if isinstance(data, dict) else None
    # Drop the scope of a name like "@scope/name".
    return name.rsplit('/', 1)[-1] if isinstance(name, str) else None


def _from_readme(directory: Path) -> str | None:
    for file_name in ('README.md', 'README.rst', 'README.txt', 'README'):
        try:
            lines = (directory / file_name).read_text().splitlines()
        except OSError:
            continue
        for line in lines:
            heading = re.fullmatch(r'#\s+(.+?)\s*#*', line)
            if heading is None:
                continue
            # A long title is a description, not a name.
            text = heading[1].strip('`*_ ')
            if len(text) <= 40 and len(text.split()) <= 3:
                return text
            return None
    return None


def suggest_name(directory: Path) -> str:
    """Suggest a project name from the files in the directory, or from its name."""
    for hint in (_from_pyproject, _from_package_json, _from_readme):
        found = hint(directory)
        if found:
            return normalize_name(found)
    return normalize_name(directory.resolve().name)
