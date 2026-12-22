import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from make_project import generate, git, merge, names, pins

DESCRIPTION = """Generate a project that runs Claude Code in a Docker container.

The Docker setup is always included. Add the flags of the languages the project uses."""


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='make-project',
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
        help='The project name. Default: suggested from pyproject.toml, the README,'
        ' or the directory name.',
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
        '--yes',
        '-y',
        action='store_true',
        default=False,
        help='Accept the suggested name without asking.',
    )
    conflict_options = parser.add_mutually_exclusive_group()
    conflict_options.add_argument(
        '--force',
        action='store_true',
        default=False,
        help='Overwrite files that already exist.',
    )
    conflict_options.add_argument(
        '--merge',
        action='store_true',
        default=False,
        help='Add the setup to an existing project. Create the files that do not'
        ' exist. For each file that does, write the new version next to it as'
        f' FILE{merge.NEW_SUFFIX}, and write {merge.MERGE_FILE} with instructions'
        ' that tell Claude how to merge them.',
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
        latest = pins.lookup_pins(features)
        files = generate.render(
            features,
            generate.Params(project_name, container_name, latest, default_branch),
        )
    except (ValueError, pins.PinLookupError) as error:
        print(f'make-project: {error}', file=sys.stderr)
        return 1

    differing: list[str] = []
    if args.merge:
        files, differing = merge.plan(files, args.directory)
        if differing:
            files[merge.MERGE_FILE] = merge.instructions(differing, features)
    existing = [] if args.merge else generate.conflicts(files, args.directory)
    if existing and not args.force:
        print(
            'make-project: these files already exist (use --merge to keep them or'
            ' --force to overwrite them):',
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
    print()
    print('Next steps:')
    if not in_repository:
        print(f'  git init -b {default_branch}')
    if 'python' in features:
        print('  git config core.hooksPath .githooks')
        print('  bash scripts/exec.bash uv lock    # Creates uv.lock; commit it.')
    print('  bash scripts/exec.bash claude')
    if differing:
        print(f'  Then tell Claude: Follow the instructions in {merge.MERGE_FILE}.')
        print()
        print('These files already existed. Their new versions are next to them:')
        for path in differing:
            print(f'  {path}{merge.NEW_SUFFIX}')
    return 0
