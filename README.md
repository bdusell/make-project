# make-project

A command line tool that generates a project which runs [Claude
Code](https://claude.com/claude-code) in a Docker container. Claude runs as an
unprivileged user that mirrors your host user, keeps its state in the project directory,
and cannot install system packages itself: when it needs one, it tells you which package
to add to the Dockerfile, and you rebuild the image.

## Generating a project

The tool needs Python 3.11 or later, and installing it from GitHub needs `git`. Pick
whichever way of running it suits you:

```bash
# With uv, without installing anything. uv downloads a suitable Python if needed.
uvx --from git+https://github.com/bdusell/make-project make-project my-project --python

# With pipx, without installing anything.
pipx run --spec git+https://github.com/bdusell/make-project \
  make-project my-project --python

# Install it once, then run it as many times as you like.
uv tool install git+https://github.com/bdusell/make-project
pipx install git+https://github.com/bdusell/make-project
pip install git+https://github.com/bdusell/make-project   # Use a virtual environment.
make-project my-project --python

# From a clone, which is useful for working on the tool itself.
git clone https://github.com/bdusell/make-project
cd make-project
uv run make-project ~/projects/my-project --python
```

The tool always generates the Docker setup. Language flags add more: currently only
`--python` (uv, ruff, ty, pytest, a GitHub Actions workflow, and editor and git hooks).
Flags will combine when the tool supports more languages.

- `--name` sets the project name. It is the title of the generated README and, with
  `--python`, the project name in `pyproject.toml` and the basis of the import package
  (`my-app` becomes `my_app`). It defaults to a suggestion from `pyproject.toml`,
  the README title, or the directory name. The tool asks you to confirm it unless you
  pass `--yes`.
- `--container-name` sets the name of the Docker container and image (`CONTAINER_NAME`
  in `scripts/config.bash`). It defaults to the project name, so you only need it if the
  two should differ, for example to avoid a clash with an existing container.
- The tool looks up the latest versions of the base image, uv, Python, the dev tools,
  and the GitHub Actions when you run it. The generated `CLAUDE.md` explains how to
  update them later.
- The GitHub Actions workflow runs on pushes to one branch: `--default-branch`,
  otherwise the current branch if the directory is in a git repository, otherwise
  `main`.
- The tool does not create `uv.lock`, because uv only runs in the container. It tells
  you to run `bash scripts/exec.bash uv lock` as a next step.
- The tool never overwrites existing files unless you pass `--force`. It only adds
  missing lines to an existing `.gitignore`.
- To add the setup to an existing project, pass `--merge`. The tool creates the files
  that do not exist. For each file that does exist and differs, it leaves your file
  alone and writes the new version next to it with a `.new` suffix. It also writes
  `MAKE_PROJECT_MERGE.md`, which tells Claude how to merge each pair. Start Claude and
  tell it to follow that file. Claude deletes the `.new` files and the instructions
  when it finishes. `--merge` and `--force` exclude each other.

This repository is itself a project of that kind, so the rest of this file describes the
generated setup.

## Requirements

- Docker
- bash 4.4 or later on the host

## Usage

Run the scripts from the host with `bash`. The first one that needs the image or
container builds or starts it. Each script prints its usage with `--help`.

```bash
bash scripts/shell.bash                     # Open a shell in the container.
bash scripts/venv_shell.bash                # Open a shell in the virtual environment.
bash scripts/exec.bash claude               # Run Claude Code.
bash scripts/exec.bash uv run pytest        # Run the tests.
bash scripts/exec.bash uv run make-project --help
```

The first time you run Claude Code, log in with `/login`. Claude Code stores the login
in `.claude-config/`.

| Script | Purpose |
| --- | --- |
| `scripts/ensure_image.bash` | Build the image if needed (`--rebuild` forces it). |
| `scripts/ensure_container.bash` | Start the container (`--rebuild`, `--recreate`). |
| `scripts/ensure_venv.bash` | Create or update `.venv` with `uv sync`. |
| `scripts/exec.bash` | Run any command in the container. |
| `scripts/check_format.bash` | Check the formatting of Python files with ruff. |
| `scripts/check_lint.bash` | Lint Python files with ruff, including line width. |
| `scripts/check_bash.bash` | Check the syntax of the bash scripts. |
| `scripts/check_types.bash` | Type check the project with ty. |
| `scripts/shell.bash` | Open a bash shell in the container. |
| `scripts/venv_shell.bash` | Open a bash shell with the virtual environment active. |

The container name defaults to `my-container`; change `CONTAINER_NAME` in
`scripts/config.bash` to use another.

## How the container matches your host

- The image contains a user and group with the same names and IDs as yours, so files
  that the container creates in the project directory look as if you had created them.
- On Docker versions that support `docker run --umask`, `ensure_container.bash` creates
  the container with your current umask. Otherwise `exec.bash` applies your umask to
  each command it runs.
- The container runs with `no-new-privileges`, and there is no `sudo`.
- If an SSH agent is running on the host when `ensure_container.bash` creates the
  container, the container forwards it, so `git push` over SSH works without any keys in
  the container. This works on Linux hosts. If the agent restarts, run
  `bash scripts/ensure_container.bash --recreate`. VS Code forwards the agent itself.
  Everything in the container, including Claude, can use the agent's keys, so load only
  keys you are willing to let it use. `ssh-add -c` asks you to confirm each use.

## Installing software

- **System packages:** Add them to the `apt-get install` list in
  `.devcontainer/Dockerfile` and rebuild with
  `bash scripts/ensure_container.bash --rebuild --recreate`. The Dockerfile says why
  each package is there.
- **Python packages:** Use `uv add <package>` (or `uv add --dev <package>`) inside the
  container. This updates `pyproject.toml` and `uv.lock`, and installs into `.venv`. You
  do not need to rebuild.

## Formatting

[Ruff](https://docs.astral.sh/ruff/) formats the Python code (`ruff.toml` holds the
settings). To format it by hand, run `bash scripts/exec.bash uv run ruff format`. Four
places also enforce the formatting automatically:

- **Claude Code:** A hook in `.claude/settings.json` runs `ruff format` on the project
  after every edit Claude makes.
- **VS Code:** The dev container installs the Ruff extension and formats Python files on
  save.
- **Git:** `.githooks/pre-commit` rejects a commit if any staged Python file needs
  formatting. It checks the working-tree copy of each file. Enable it once per clone
  with `git config core.hooksPath .githooks`. It works both on the host and inside the
  container.
- **GitHub Actions:** The test workflow runs `ruff format --check`.

## Linting

`ruff check` lints the Python code with the rules in `ruff.toml`, which include the
88-column limit for code, docstrings, and comments. To lint by hand, run
`bash scripts/check_lint.bash`. A hook in `.claude/settings.json` runs it after every
edit Claude makes, `.githooks/pre-commit` runs it on staged Python files, and the test
workflow runs it.

## Shell script syntax

`bash scripts/check_bash.bash` runs `bash -n` on every `.bash` file and every git hook,
and reports syntax errors. `.githooks/pre-commit` runs it on staged scripts, and the
test workflow runs it.

## Type checking

[ty](https://docs.astral.sh/ty/) type checks the Python code (`ty.toml` lists the
directories to check). To check by hand, run `bash scripts/check_types.bash`. It also
runs automatically in four places:

- **Claude Code:** The same hook that formats the project after each edit then runs
  `ty check`. If there are type errors, the hook feeds them back to Claude so it can fix
  them.
- **VS Code:** The dev container installs the ty extension.
- **Git:** `.githooks/pre-commit` rejects a commit if the project does not type check,
  whenever a Python file is staged.
- **GitHub Actions:** The test workflow runs `ty check`.

## State

The container keeps all state in the project directory, and git ignores it: `.venv/`
(virtual environment), `.python/` (Python that uv installs), `.uv-cache/` (uv's cache),
and `.claude-config/` (Claude Code's configuration and login).

## VS Code

`.devcontainer/devcontainer.json` builds the same Dockerfile, so "Reopen in Container"
gives the same environment. VS Code manages its own container, and the container user's
name comes from `$USER`.

## Pinned versions

`.devcontainer/Dockerfile` pins the base image (tag and digest) and `UV_VERSION`.
`.python-version` pins the Python version, and `uv.lock` pins the dependency versions.
