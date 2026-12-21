import subprocess
from pathlib import Path

import pytest

from new_project import cli
from tests.test_generate import PINS


@pytest.fixture(autouse=True)
def fake_pins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli.pins, 'lookup_pins', lambda: PINS)
    monkeypatch.setattr(cli.lock, 'lock_project', lambda directory: False)


def test_creates_python_project(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    directory = tmp_path / 'Cool App'
    assert cli.main([str(directory), '--python', '--yes']) == 0
    assert (directory / 'src/cool_app/__main__.py').exists()
    assert 'CONTAINER_NAME=cool-app' in (directory / 'scripts/config.bash').read_text()
    assert 'ensure_venv' in capsys.readouterr().out


def test_base_only(tmp_path: Path) -> None:
    assert (
        cli.main([str(tmp_path), '--yes', '--name', 'x', '--container-name', 'Box'])
        == 0
    )
    assert (tmp_path / 'scripts/exec.bash').exists()
    assert not (tmp_path / 'pyproject.toml').exists()
    assert 'CONTAINER_NAME=box' in (tmp_path / 'scripts/config.bash').read_text()


def test_refuses_to_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / 'CLAUDE.md').write_text('mine\n')
    assert cli.main([str(tmp_path), '--yes']) == 1
    assert 'CLAUDE.md' in capsys.readouterr().err
    assert (tmp_path / 'CLAUDE.md').read_text() == 'mine\n'
    assert not (tmp_path / 'scripts').exists()
    assert cli.main([str(tmp_path), '--yes', '--force']) == 0
    assert (tmp_path / 'CLAUDE.md').read_text() != 'mine\n'


def test_bad_package_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([str(tmp_path), '--python', '--name', '1abc']) == 1
    assert 'package name' in capsys.readouterr().err


def run_git(directory: Path, *args: str) -> None:
    subprocess.run(
        ['git', '-C', str(directory), *args], check=True, capture_output=True
    )


def workflow_branches(directory: Path) -> str:
    text = (directory / '.github/workflows/test.yml').read_text()
    return next(line for line in text.splitlines() if 'branches:' in line).strip()


def test_default_branch_outside_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main([str(tmp_path), '--python', '--yes']) == 0
    assert workflow_branches(tmp_path) == 'branches: [main]'
    assert 'git init -b main' in capsys.readouterr().out


def test_default_branch_of_existing_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run_git(tmp_path, 'init', '-b', 'trunk')
    assert cli.main([str(tmp_path), '--python', '--yes']) == 0
    assert workflow_branches(tmp_path) == 'branches: [trunk]'
    assert 'git init' not in capsys.readouterr().out


def test_default_branch_option(tmp_path: Path) -> None:
    run_git(tmp_path, 'init', '-b', 'trunk')
    assert (
        cli.main([str(tmp_path), '--python', '--yes', '--default-branch', 'dev']) == 0
    )
    assert workflow_branches(tmp_path) == 'branches: [dev]'


def test_lock_is_created_and_mentioned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[Path] = []
    monkeypatch.setattr(
        cli.lock, 'lock_project', lambda directory: calls.append(directory) or True
    )
    assert cli.main([str(tmp_path), '--python', '--yes']) == 0
    assert calls == [tmp_path]
    assert 'ensure_venv' not in capsys.readouterr().out
    assert cli.main([str(tmp_path), '--python', '--yes', '--force', '--no-lock']) == 0
    assert calls == [tmp_path]
    assert 'ensure_venv' in capsys.readouterr().out


@pytest.mark.parametrize('option', ['--name', '--container-name', '--default-branch'])
@pytest.mark.parametrize('value', ['', '  '])
def test_empty_option_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], option: str, value: str
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main([str(tmp_path), option, value])
    assert exit_info.value.code == 2
    assert f'{option} cannot be empty' in capsys.readouterr().err
