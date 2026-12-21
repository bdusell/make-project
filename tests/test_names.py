from pathlib import Path

import pytest

from new_project import names


@pytest.mark.parametrize(
    ('raw', 'expected'),
    [
        ('My Project', 'my-project'),
        ('  foo__bar ', 'foo__bar'),
        ('A/B c!', 'a-b-c'),
        ('---', 'project'),
        ('Foo.Bar', 'foo.bar'),
    ],
)
def test_normalize_name(raw: str, expected: str) -> None:
    assert names.normalize_name(raw) == expected


def test_package_name() -> None:
    assert names.package_name('my-cool.project') == 'my_cool_project'
    with pytest.raises(ValueError):
        names.package_name('1abc')
    with pytest.raises(ValueError):
        names.package_name('class')


def test_suggest_from_directory(tmp_path: Path) -> None:
    directory = tmp_path / 'My App'
    directory.mkdir()
    assert names.suggest_name(directory) == 'my-app'


def test_suggest_prefers_pyproject(tmp_path: Path) -> None:
    (tmp_path / 'pyproject.toml').write_text('[project]\nname = "from-pyproject"\n')
    (tmp_path / 'package.json').write_text('{"name": "from-package"}')
    (tmp_path / 'README.md').write_text('# From Readme\n')
    assert names.suggest_name(tmp_path) == 'from-pyproject'


def test_suggest_from_package_json(tmp_path: Path) -> None:
    (tmp_path / 'package.json').write_text('{"name": "@scope/pkg"}')
    assert names.suggest_name(tmp_path) == 'pkg'


def test_suggest_from_readme(tmp_path: Path) -> None:
    (tmp_path / 'README.md').write_text('# Cool Thing\n\nText.\n')
    assert names.suggest_name(tmp_path) == 'cool-thing'


def test_long_readme_title_is_ignored(tmp_path: Path) -> None:
    (tmp_path / 'README.md').write_text('# A very long description of what this is\n')
    assert names.suggest_name(tmp_path) == names.normalize_name(tmp_path.name)
