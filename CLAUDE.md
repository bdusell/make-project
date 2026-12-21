# Environment

This project is meant to be run with Claude Code inside its Docker container. The environment variable
`INSIDE_CONTAINER` is set to `1` inside the container. If it is not set, you are running outside the container: at
the start of the conversation, warn the user that Claude is meant to be run inside the container, and tell them to
start it with `bash scripts/exec.bash claude`. The rest of this file describes the container environment and does not
apply outside it.

You are running inside a Docker container. The project is bind-mounted at `/workspace`, and you run as an
unprivileged user that matches the host user. There is no root access and no `sudo`.

## System packages (apt)

You cannot install system packages. If you need one, do not try to work around it. Tell the user which
package you need and why, and suggest the exact edit: add it to the `apt-get install` list in
`.devcontainer/Dockerfile`, with a comment saying what it is needed for. Then tell the user to rebuild:

- On the host: `bash scripts/ensure_container.bash --rebuild --recreate`
- In VS Code: run "Dev Containers: Rebuild Container".

## Python packages

Use uv, not `pip`. The project's virtual environment is `/workspace/.venv`.

- Add a dependency: `uv add <package>`; add a dev dependency: `uv add --dev <package>`.
- Remove one: `uv remove <package>`.
- Run things in the environment: `uv run pytest`, `uv run python -m hello_world`.

These commands update `pyproject.toml` and `uv.lock`; keep them in sync and commit them together. No rebuild is
needed for Python packages.

## State directories

`.venv/`, `.python/`, `.uv-cache/`, and `.claude-config/` hold state for this container and are gitignored. Do not
commit them. `.claude-config/` contains the Claude Code login credentials.

## Layout

- `src/`: the source code for the project.
- `tests/`: pytest unit tests.
- `scripts/`: bash scripts that run on the host to build the image and manage the container. Each prints its usage
  with `--help`.
- `.devcontainer/`: the Dockerfile and the VS Code dev container configuration.
- `.claude/rules/`: coding conventions for each language.
