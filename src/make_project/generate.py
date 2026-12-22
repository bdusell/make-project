"""Render a project from the template fragments of the selected features.

The templates are in `templates/<feature>/`, and every feature has some of these
directories:

- `files/`: files copied into the project. They may contain slots (see below). A
  `.tmpl` suffix on a file name is dropped.
- `slots/<path>/<slot>`: text inserted into the file `<path>` of an earlier feature,
  in place of the line `@@SLOT:<slot>@@`.
- `json/<path>`: JSON fragments merged into one JSON file. Full-line `//` comments at
  the top of the first fragment are kept as a header.
- `lines/<path>`: lines appended to a file that is a list of lines, such as
  `.gitignore`.

The text `@@NAME@@` is replaced by the parameter NAME, in file contents and in paths.
The `base` feature always comes first.
"""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from make_project.names import package_name
from make_project.pins import Pins

TEMPLATES_DIR = Path(__file__).parent / 'templates'
BASE = 'base'
LANGUAGES = ('python',)

# Directories that tools leave behind and that are not templates.
CACHE_DIRS = frozenset({'__pycache__', '.ruff_cache', '.pytest_cache'})

# Files that are a list of lines. If one already exists, the missing lines are
# appended to it.
LINE_FILES = frozenset({'.gitignore'})

# JSON keys whose string values are shell commands that are joined when fragments set
# them all.
COMMAND_KEYS = frozenset({'postCreateCommand'})


@dataclass(frozen=True)
class Params:
    project_name: str
    container_name: str
    pins: Pins
    # The branch that the GitHub Actions workflow runs on for pushes.
    default_branch: str = 'main'


def _values(params: Params, features: Sequence[str]) -> dict[str, str]:
    pins = params.pins
    values = {
        'PROJECT_NAME': params.project_name,
        'CONTAINER_NAME': params.container_name,
        'DEBIAN_IMAGE': pins.debian_image,
        'DEFAULT_BRANCH': params.default_branch,
    }
    if 'python' in features:
        python = pins.python
        if python is None:
            raise ValueError('the Python feature needs the Python pins')
        uv_major, uv_minor = python.uv_version.split('.')[:2]
        values |= {
            'PACKAGE_NAME': package_name(params.project_name),
            'UV_VERSION': python.uv_version,
            'UV_NEXT_MINOR': f'{uv_major}.{int(uv_minor) + 1}.0',
            'PYTHON_VERSION': python.python_version,
            'PYTHON_MINOR': '.'.join(python.python_version.split('.')[:2]),
            'PYTEST_VERSION': python.pytest_version,
            'RUFF_VERSION': python.ruff_version,
            'TY_VERSION': python.ty_version,
            'CHECKOUT_VERSION': python.checkout_version,
            'SETUP_UV_VERSION': python.setup_uv_version,
            'CACHE_VERSION': python.cache_version,
        }
    return values


def _substitute(text: str, values: Mapping[str, str], where: str) -> str:
    def replace(match: re.Match[str]) -> str:
        try:
            return values[match[1]]
        except KeyError:
            raise ValueError(f'unknown placeholder @@{match[1]}@@ in {where}') from None

    return re.sub(r'@@(?!SLOT:)([A-Z_]+)@@', replace, text)


def _walk(directory: Path) -> list[Path]:
    """Return the files below a directory, as paths relative to it, in sorted order."""
    if not directory.is_dir():
        return []
    return sorted(
        path
        for path in (
            p.relative_to(directory) for p in directory.rglob('*') if p.is_file()
        )
        if not CACHE_DIRS.intersection(path.parts)
    )


def _strip_tmpl(path: Path) -> Path:
    return path.with_suffix('') if path.suffix == '.tmpl' else path


def _fill_slots(text: str, fragments: Mapping[str, list[str]], where: str) -> str:
    used: set[str] = set()

    def fill(match: re.Match[str]) -> str:
        used.add(match[1])
        # An empty slot removes its whole line.
        return (
            '\n'.join(fragments.get(match[1], [])) + '\n'
            if match[1] in fragments
            else ''
        )

    result = re.sub(r'^@@SLOT:(\w+)@@\n', fill, text, flags=re.MULTILINE)
    unused = set(fragments) - used
    if unused:
        raise ValueError(f'{where} has no slot named {", ".join(sorted(unused))}')
    # Slots that stay empty leave extra blank lines behind.
    return re.sub(r'\n{3,}', '\n\n', result)


def _deep_merge(a: Any, b: Any, where: str) -> Any:
    if isinstance(a, dict) and isinstance(b, dict):
        merged = dict(a)
        for key, value in b.items():
            merged[key] = (
                _deep_merge(a[key], value, f'{where}.{key}') if key in a else value
            )
        return merged
    if isinstance(a, list) and isinstance(b, list):
        return a + [item for item in b if item not in a]
    if (
        where.rsplit('.', 1)[-1] in COMMAND_KEYS
        and isinstance(a, str)
        and isinstance(b, str)
    ):
        return f'{a} && {b}'
    if a == b:
        return a
    raise ValueError(f'conflicting values for {where}: {a!r} and {b!r}')


def _read_jsonc(text: str) -> tuple[str, Any]:
    """Split JSON text into its leading `//` comment lines and the parsed JSON."""
    lines = text.splitlines(keepends=True)
    header: list[str] = []
    while lines and lines[0].lstrip().startswith('//'):
        header.append(lines.pop(0))
    body = ''.join(line for line in lines if not line.lstrip().startswith('//'))
    return ''.join(header), json.loads(body)


def render(features: Sequence[str], params: Params) -> dict[str, str]:
    """Return the project files, as a mapping from relative path to contents."""
    ordered = [BASE, *(f for f in features if f != BASE)]
    for feature in ordered:
        if not (TEMPLATES_DIR / feature).is_dir():
            raise ValueError(f'unknown feature {feature!r}')
    values = _values(params, ordered)

    def read(path: Path) -> str:
        return _substitute(
            path.read_text(), values, str(path.relative_to(TEMPLATES_DIR))
        )

    def output_path(path: Path) -> str:
        return _substitute(str(_strip_tmpl(path)), values, str(path))

    texts: dict[str, str] = {}
    for feature in ordered:
        files_dir = TEMPLATES_DIR / feature / 'files'
        for path in _walk(files_dir):
            target = output_path(path)
            if target in texts:
                raise ValueError(f'{target} is provided by more than one feature')
            texts[target] = read(files_dir / path)

    # Fill the slots of the files, in the order of the features.
    for target in list(texts):
        fragments: dict[str, list[str]] = {}
        for feature in ordered:
            slots_dir = TEMPLATES_DIR / feature / 'slots' / target
            for slot in _walk(slots_dir):
                fragments.setdefault(str(slot), []).append(
                    read(slots_dir / slot).rstrip('\n')
                )
        if '@@SLOT:' in texts[target] or fragments:
            texts[target] = _fill_slots(texts[target], fragments, target)
    for feature in ordered:
        slots_root = TEMPLATES_DIR / feature / 'slots'
        for slot_file in _walk(slots_root):
            file_path = str(slot_file.parent)
            if file_path not in texts:
                raise ValueError(
                    f'slot fragment {slot_file} refers to a file that does not exist'
                )

    # Merge the JSON fragments.
    merged: dict[str, tuple[str, Any]] = {}
    for feature in ordered:
        json_dir = TEMPLATES_DIR / feature / 'json'
        for path in _walk(json_dir):
            header, data = _read_jsonc(read(json_dir / path))
            target = output_path(path)
            if target in merged:
                old_header, old_data = merged[target]
                merged[target] = (
                    old_header or header,
                    _deep_merge(old_data, data, target),
                )
            else:
                merged[target] = (header, data)
    for target, (header, data) in merged.items():
        if target in texts:
            raise ValueError(f'{target} is provided by more than one feature')
        texts[target] = header + json.dumps(data, indent=2) + '\n'

    # Collect the line files.
    line_files: dict[str, list[str]] = {}
    for feature in ordered:
        lines_dir = TEMPLATES_DIR / feature / 'lines'
        for path in _walk(lines_dir):
            target = output_path(path)
            if target not in LINE_FILES:
                raise ValueError(f'{target} is not a line file')
            existing = line_files.setdefault(target, [])
            if existing:
                existing.append('')
            existing.extend(read(lines_dir / path).rstrip('\n').split('\n'))
    for target, lines in line_files.items():
        texts[target] = '\n'.join(lines) + '\n'
    return texts


def is_executable(text: str) -> bool:
    return text.startswith('#!')


def merge_lines(existing: str, new: str) -> str:
    """Append the lines of `new` that `existing` lacks, keeping blanks and comments."""
    have = {line for line in existing.splitlines() if line.strip()}
    additions = [
        line for line in new.splitlines() if not line.strip() or line not in have
    ]
    # Drop leading, trailing, and repeated blank lines of the addition.
    text = re.sub(r'\n{2,}', '\n\n', '\n'.join(additions)).strip('\n')
    if not text or text.replace('\n', '') == '':
        return existing
    prefix = existing if existing.endswith('\n') or not existing else existing + '\n'
    return prefix + ('\n' if prefix else '') + text + '\n'


def conflicts(files: Mapping[str, str], destination: Path) -> list[str]:
    """Return the files that exist already and would be overwritten."""
    return sorted(
        path
        for path in files
        if path not in LINE_FILES and (destination / path).exists()
    )


def write(files: Mapping[str, str], destination: Path) -> None:
    """Write the files, merging into existing line files and overwriting the rest."""
    for path, text in files.items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if path in LINE_FILES and target.exists():
            text = merge_lines(target.read_text(), text)
        target.write_text(text)
        if is_executable(text):
            target.chmod(target.stat().st_mode | 0o111)
