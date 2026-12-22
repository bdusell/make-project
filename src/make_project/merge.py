"""Add the generated files to a project that already has some of them.

Files that do not exist yet are created. For a file that exists and differs from the
generated one, the tool writes the generated version next to it with a `.new` suffix
and leaves the original alone. It also writes instructions that tell Claude how to
merge each pair.
"""

import textwrap
from collections.abc import Mapping, Sequence
from pathlib import Path

from make_project.generate import LINE_FILES

# The name of the file with the instructions for Claude.
MERGE_FILE = 'MAKE_PROJECT_MERGE.md'
NEW_SUFFIX = '.new'

DEFAULT_HINT = (
    "Keep the project's own content, and add what the new version needs. Prefer the "
    'new version if the two do not differ in a way the project cares about.'
)

# How to merge particular files, by path.
HINTS = {
    'pyproject.toml': (
        "Keep the project's metadata, dependencies, and build settings. Add the dev "
        'dependency group and the tool settings from the new version.'
    ),
    'README.md': (
        "Keep the project's content. Add the sections about the container, the "
        'scripts, and the checks.'
    ),
    'CLAUDE.md': (
        "Keep the project's instructions. Add the sections about the environment, "
        'packages, state directories, layout, and pinned versions, and make the '
        "layout section describe this project's directories."
    ),
    '.devcontainer/Dockerfile': (
        'Keep the packages and settings the project needs. Keep the parts of the new '
        'version that the scripts rely on, such as the user setup and '
        '`WORKDIR /workspace`.'
    ),
    '.devcontainer/devcontainer.json': (
        "Keep the project's settings. Add the build and run options of the new "
        'version, so that it matches `scripts/ensure_container.bash`.'
    ),
    '.claude/settings.json': (
        "Keep the project's settings, and add the hooks of the new version."
    ),
    'ruff.toml': (
        "Keep the project's rules. Keep `line-length = 88` and rule E501 from the new "
        'version.'
    ),
    'ty.toml': "Make `include` list the directories that hold this project's code.",
    '.github/workflows/test.yml': (
        "Keep the project's jobs and triggers, and add the steps of the new version."
    ),
}


def plan(
    files: Mapping[str, str], destination: Path
) -> tuple[dict[str, str], list[str]]:
    """Decide what to write when the destination may already have some of the files.

    Returns:
        The files to write, and the sorted paths of the existing files that differ
        from their generated version. The files to write include a `.new` copy of
        each differing file instead of the file itself.
    """
    to_write: dict[str, str] = {}
    differing: list[str] = []
    for path, text in files.items():
        target = destination / path
        if path in LINE_FILES or not target.exists():
            to_write[path] = text
            continue
        try:
            same = target.read_text() == text
        except UnicodeDecodeError:
            same = False
        if not same:
            to_write[path + NEW_SUFFIX] = text
            differing.append(path)
    return to_write, sorted(differing)


def _wrap(text: str, indent: str = '') -> str:
    return textwrap.fill(
        text,
        width=88,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


def instructions(differing: Sequence[str], features: Sequence[str]) -> str:
    """Write the instructions for merging each differing file."""
    task = (
        f'Merge each `{NEW_SUFFIX}` file into the original, then delete the '
        f"`{NEW_SUFFIX}` file. Keep the project's own content and settings, and add "
        'what the new setup needs. If you cannot tell which version the project '
        'needs, ask the user.'
    )
    if 'python' in features:
        task += (
            ' The new setup assumes the code is in `src/<package>/` and the tests are '
            "in `tests/`. If the project's layout differs, adjust the paths in the "
            'merged files instead of moving the project.'
        )
    checks = ['`bash scripts/check_bash.bash`']
    if 'python' in features:
        checks += [
            '`bash scripts/check_format.bash`',
            '`bash scripts/check_lint.bash`',
            '`bash scripts/check_types.bash`',
            '`bash scripts/test.bash`',
        ]
    sections = [
        '# Merging the make-project setup',
        _wrap(
            'The `make-project` tool added a Docker and Claude Code setup to this '
            'project. It created every file that did not exist yet. For each file '
            'below that already existed, it left the original alone and wrote its '
            f'proposed version next to it with a `{NEW_SUFFIX}` suffix.'
        ),
        '## Your task',
        _wrap(task),
        '## Files to merge',
        '\n'.join(
            _wrap(
                f'- `{path}`: merge `{path}{NEW_SUFFIX}` into it. '
                f'{HINTS.get(path, DEFAULT_HINT)}',
                indent='  ',
            )
            for path in differing
        ),
        '## When you finish',
        '\n'.join(
            [
                _wrap(
                    f'1. Delete every `{NEW_SUFFIX}` file listed above, and delete '
                    'this file.',
                    indent='   ',
                ),
                '2. Run these checks:\n'
                + '\n'.join(f'   - {check}' for check in checks),
                _wrap(
                    '3. Tell the user what you changed and what you chose to keep.',
                    indent='   ',
                ),
            ]
        ),
    ]
    return '\n\n'.join(sections) + '\n'
