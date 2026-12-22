import json
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

from make_project import generate
from make_project.pins import Pins, PythonPins

REPO = Path(__file__).parent.parent

PINS = Pins(
    debian_image='debian:13.8-slim@sha256:abc',
    python=PythonPins(
        uv_version='0.14.0',
        python_version='3.15.3',
        pytest_version='9.2.0',
        ruff_version='0.17.8',
        ty_version='1.5.0',
        checkout_version='v7.0.1',
        setup_uv_version='v10.4.2',
        cache_version='v6.1.0',
    ),
)
PARAMS = generate.Params('my-project', 'my-container', PINS)


def test_base_only_has_no_python() -> None:
    files = generate.render([], PARAMS)
    assert 'scripts/exec.bash' in files
    assert 'pyproject.toml' not in files
    assert 'CONTAINER_NAME=my-container' in files['scripts/config.bash']
    assert 'FROM debian:13.8-slim@sha256:abc' in files['.devcontainer/Dockerfile']
    assert 'UV_VERSION' not in files['.devcontainer/Dockerfile']
    assert 'Python' not in files['CLAUDE.md']


def test_base_only_needs_no_python_pins() -> None:
    params = generate.Params('my-project', 'my-container', Pins('debian:13-slim@x'))
    assert 'scripts/exec.bash' in generate.render([], params)


def test_python_without_python_pins_is_an_error() -> None:
    params = generate.Params('my-project', 'my-container', Pins('debian:13-slim@x'))
    with pytest.raises(ValueError):
        generate.render(['python'], params)


def test_python_files() -> None:
    files = generate.render(['python'], PARAMS)
    assert 'src/my_project/__init__.py' in files
    assert 'ARG UV_VERSION=0.14.0' in files['.devcontainer/Dockerfile']
    assert files['.python-version'] == '3.15.3\n'
    pyproject = tomllib.loads(files['pyproject.toml'])
    assert pyproject['project']['name'] == 'my-project'
    assert pyproject['project']['requires-python'] == '>=3.15'
    assert pyproject['build-system']['requires'] == ['uv_build>=0.14.0,<0.15.0']
    assert 'uv run python -m my_project' in files['CLAUDE.md']
    assert 'actions/checkout@v7.0.1' in files['.github/workflows/test.yml']


@pytest.mark.parametrize('features', [[], ['python']])
def test_no_placeholders_left(features: list[str]) -> None:
    for path, text in generate.render(features, PARAMS).items():
        assert not re.search(r'@@[A-Z_:]+@@', text), path


@pytest.mark.parametrize('features', [[], ['python']])
def test_scripts_are_valid_bash(features: list[str], tmp_path: Path) -> None:
    for path, text in generate.render(features, PARAMS).items():
        if path.endswith('.bash') or text.startswith('#!/usr/bin/env bash'):
            result = subprocess.run(
                ['bash', '-n'],
                input=text,
                text=True,
                capture_output=True,
                check=False,
            )
            assert result.returncode == 0, f'{path}: {result.stderr}'


def test_devcontainer_is_merged() -> None:
    text = generate.render(['python'], PARAMS)['.devcontainer/devcontainer.json']
    assert text.startswith('// Dev container for VS Code.')
    data = json.loads(
        ''.join(
            line for line in text.splitlines(keepends=True) if not line.startswith('//')
        )
    )
    assert data['name'] == 'my-container'
    assert data['postCreateCommand'] == 'bash scripts/ensure_venv.bash'
    extensions = data['customizations']['vscode']['extensions']
    assert extensions[0] == 'anthropic.claude-code'
    assert 'charliermarsh.ruff' in extensions


def test_gitignore_combines_features() -> None:
    lines = generate.render(['python'], PARAMS)['.gitignore'].splitlines()
    assert '.claude-config/' in lines
    assert '.venv/' in lines


def test_unknown_feature() -> None:
    with pytest.raises(ValueError, match='unknown feature'):
        generate.render(['cobol'], PARAMS)


def test_invalid_package_name() -> None:
    with pytest.raises(ValueError, match='package name'):
        generate.render(['python'], generate.Params('1abc', 'c', PINS))


def test_deep_merge() -> None:
    merged = generate._deep_merge(
        {'a': [1], 'b': {'c': 'x'}}, {'a': [1, 2], 'b': {'d': 'y'}}, ''
    )
    assert merged == {'a': [1, 2], 'b': {'c': 'x', 'd': 'y'}}
    with pytest.raises(ValueError, match='conflicting'):
        generate._deep_merge({'a': 1}, {'a': 2}, '')


def test_merge_lines() -> None:
    assert generate.merge_lines('a\nb\n', 'b\n\nc\n') == 'a\nb\n\nc\n'
    assert generate.merge_lines('a\nb\n', 'a\nb\n') == 'a\nb\n'
    assert generate.merge_lines('', 'a\n') == 'a\n'


def test_write_and_conflicts(tmp_path: Path) -> None:
    files = generate.render(['python'], PARAMS)
    assert generate.conflicts(files, tmp_path) == []
    (tmp_path / '.gitignore').write_text('node_modules/\n')
    generate.write(files, tmp_path)
    assert (tmp_path / '.gitignore').read_text().startswith('node_modules/\n')
    assert '.venv/' in (tmp_path / '.gitignore').read_text()
    assert (tmp_path / '.githooks/pre-commit').stat().st_mode & 0o111
    assert not (tmp_path / 'scripts/exec.bash').stat().st_mode & 0o111
    assert generate.conflicts(files, tmp_path) == sorted(
        p for p in files if p != '.gitignore'
    )


def test_templates_match_this_repository() -> None:
    """This repository uses the setup it generates, so the two must not drift apart."""
    files = generate.render(
        ['python'], generate.Params('make-project', 'my-container', PINS)
    )
    shared = [
        path
        for path in files
        if path.startswith(('scripts/', '.githooks/', '.claude/rules/'))
        or path in {'.claude/settings.json', 'ruff.toml'}
    ]
    for path in shared:
        if path == 'ruff.toml':
            continue  # This repository also excludes the templates.
        assert (REPO / path).read_text() == files[path], path
