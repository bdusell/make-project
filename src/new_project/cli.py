import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from new_project import generate, git, lock, names, pins

DESCRIPTION = """Generate a project that runs Claude Code in a Docker container.

The Docker setup is always included. Add the flags of the languages the project uses."""


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='new-project',
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        'directory',
        nargs='?',
        default=Path('.'),
        type=Path,
        help='The project directory. It is created if it does not exist.'
        ' Default: the current directory.',
    )
    parser.add_argument(
        '--python',
        action='store_true',
        default=False,
        help='Set up a Python project managed with uv.',
    )
    parser.add_argument(
        '--name',
        help='The project name. Default: suggested from pyproject.toml,'
        ' package.json, the README, or the directory name.',
    )
    parser.add_argument(
        '--container-name',
        help='The name of the Docker container and image. Default: the project name.',
    )
    parser.add_argument(
        '--default-branch',
        help='The branch the GitHub Actions workflow runs on for pushes.'
        ' Default: the current branch if the directory is in a git repository,'
        f' otherwise {git.DEFAULT_BRANCH}.',
    )
    parser.add_argument(
        '--no-lock',
        action='store_true',
        default=False,
        help='Do not run "uv lock" to create uv.lock, even if uv is installed.'
        ' Only applies to --python.',
    )
    parser.add_argument(
        '--yes',
        '-y',
        action='store_true',
        default=False,
        help='Accept the suggested name without asking.',
    )
    parser.add_argument(
        '--force',
        action='store_true',
        default=False,
        help='Overwrite files that already exist.',
    )
    args = parser.parse_args(argv)
    for option in ('name', 'container_name', 'default_branch'):
        value = getattr(args, option)
        if value is not None and not value.strip():
            parser.error(f'--{option.replace("_", "-")} cannot be empty.')
    return args


def choose_name(args: argparse.Namespace) -> str:
    if args.name is not None:
        return names.normalize_name(args.name)
    suggestion = names.suggest_name(args.directory)
    if args.yes or not sys.stdin.isatty():
        return suggestion
    answer = input(f'Project name [{suggestion}]: ').strip()
    return names.normalize_name(answer) if answer else suggestion


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    features = [f for f in generate.LANGUAGES if getattr(args, f)]
    args.directory.mkdir(parents=True, exist_ok=True)

    project_name = choose_name(args)
    container_name = names.normalize_name(
        args.container_name if args.container_name is not None else project_name
    )
    in_repository = git.is_repository(args.directory)
    default_branch = args.default_branch
    if default_branch is None and in_repository:
        default_branch = git.current_branch(args.directory)
    if default_branch is None:
        default_branch = git.DEFAULT_BRANCH
    try:
        if 'python' in features:
            names.package_name(project_name)
        print('Looking up the latest versions...', file=sys.stderr)
        latest = pins.lookup_pins()
        files = generate.render(
            features,
            generate.Params(project_name, container_name, latest, default_branch),
        )
    except (ValueError, pins.PinLookupError) as error:
        print(f'new-project: {error}', file=sys.stderr)
        return 1

    existing = generate.conflicts(files, args.directory)
    if existing and not args.force:
        print(
            'new-project: these files already exist (use --force to overwrite):',
            file=sys.stderr,
        )
        for path in existing:
            print(f'  {path}', file=sys.stderr)
        return 1

    generate.write(files, args.directory)
    print(
        f'Created project {project_name!r} (container {container_name!r})'
        f' in {args.directory}.'
    )
    locked = (
        'python' in features and not args.no_lock and lock.lock_project(args.directory)
    )
    print()
    print('Next steps:')
    if not in_repository:
        print(f'  git init -b {default_branch}')
    if 'python' in features:
        print('  git config core.hooksPath .githooks')
        if not locked:
            print('  bash scripts/ensure_venv.bash     # Creates uv.lock; commit it.')
    print('  bash scripts/exec.bash claude')
    return 0
