# claude-docker

An example project containing a Docker configuration for running [Claude Code](https://claude.com/claude-code)
in a container. Claude runs as an unprivileged user that mirrors your host user, keeps its state in the project
directory, and cannot install system packages itself: when it needs one, it tells you which package to add to the
Dockerfile, and you rebuild the image.

The project itself is a Python hello world program with unit tests, managed with [uv](https://docs.astral.sh/uv/).

## Requirements

- Docker
- bash 4.4 or later on the host

## Usage

Run the scripts from the host with `bash`. The first one that needs the image or container builds or starts it.
Each script prints its usage with `--help`.

```bash
bash scripts/shell.bash                     # Open a shell in the container.
bash scripts/venv_shell.bash                # Open a shell with the virtual environment active.
bash scripts/exec.bash claude               # Run Claude Code.
bash scripts/exec.bash uv run pytest        # Run the tests.
bash scripts/exec.bash uv run python -m hello_world
```

The first time you run Claude Code, log in with `/login`. The login is stored in `.claude-config/`.

| Script | Purpose |
| --- | --- |
| `scripts/ensure_image.bash` | Build the image if it does not exist (`--rebuild` forces a rebuild). |
| `scripts/ensure_container.bash` | Create and start the container if needed (`--rebuild`, `--recreate`). |
| `scripts/ensure_venv.bash` | Create or update `.venv` with `uv sync`. |
| `scripts/exec.bash` | Run any command in the container. |
| `scripts/shell.bash` | Open a bash shell in the container. |
| `scripts/venv_shell.bash` | Open a bash shell with the virtual environment active. |

The container name defaults to `my-container`; change `CONTAINER_NAME` in `scripts/config.bash` to use another.

## How the container matches your host

- The image is built with a user and group that have the same names and IDs as yours, so files created in the
  project directory look as if you had created them.
- On Docker versions that support `docker run --umask`, the container is created with your current umask. Otherwise
  `exec.bash` applies your umask to each command it runs.
- The container runs with `no-new-privileges`, and there is no `sudo`.

## Installing software

- **System packages:** Add them to the `apt-get install` list in `.devcontainer/Dockerfile` and rebuild with
  `bash scripts/ensure_container.bash --rebuild --recreate`. The Dockerfile says why each package is there.
- **Python packages:** Use `uv add <package>` (or `uv add --dev <package>`) inside the container. This updates
  `pyproject.toml` and `uv.lock`, and installs into `.venv`. No rebuild is needed.

## State

All state is kept in the project directory and is gitignored: `.venv/` (virtual environment), `.python/` (Python
installed by uv), `.uv-cache/` (uv's cache), and `.claude-config/` (Claude Code's configuration and login).

## VS Code

`.devcontainer/devcontainer.json` builds the same Dockerfile, so "Reopen in Container" gives the same environment.
VS Code manages its own container, and the container user's name comes from `$USER`.

## Pinned versions

The base image (tag and digest) and `UV_VERSION` are pinned in `.devcontainer/Dockerfile`. The Python version is
pinned in `.python-version`, and the dependency versions in `uv.lock`.
