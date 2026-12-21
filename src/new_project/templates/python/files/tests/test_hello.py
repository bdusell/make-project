import subprocess
import sys

from @@PACKAGE_NAME@@ import greet


def test_greet_default() -> None:
    assert greet() == 'Hello, world!'


def test_greet_custom_name() -> None:
    assert greet('Claude') == 'Hello, Claude!'


def test_main_prints_greeting() -> None:
    result = subprocess.run(
        [sys.executable, '-m', '@@PACKAGE_NAME@@'],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == 'Hello, world!\n'
