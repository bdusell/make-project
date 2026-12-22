# @@PROJECT_NAME@@

This project runs [Claude Code](https://claude.com/claude-code) in a Docker container.
Claude runs as an unprivileged user that mirrors your host user, keeps its state in the
project directory, and cannot install system packages itself: when it needs one, it
tells you which package to add to the Dockerfile, and you rebuild the image.

## Requirements

- Docker
- bash 4.4 or later on the host

## Usage

Run the scripts from the host with `bash`. The first one that needs the image or
container builds or starts it. Each script prints its usage with `--help`.

```bash
bash scripts/shell.bash                     # Open a shell in the container.
bash scripts/exec.bash claude               # Run Claude Code.
@@SLOT:usage@@
```

The first time you run Claude Code, log in with `/login`. The login is stored in
`.claude-config/`.

| Script | Purpose |
| --- | --- |
| `scripts/ensure_image.bash` | Build the image if needed (`--rebuild` forces it). |
| `scripts/ensure_container.bash` | Start the container (`--rebuild`, `--recreate`). |
| `scripts/exec.bash` | Run any command in the container. |
| `scripts/check_bash.bash` | Check the syntax of the bash scripts. |
| `scripts/shell.bash` | Open a bash shell in the container. |
@@SLOT:scripts@@

The container name is set by `CONTAINER_NAME` in `scripts/config.bash`.

## How the container matches your host

- The image is built with a user and group that have the same names and IDs as yours, so
  files created in the project directory look as if you had created them.
- On Docker versions that support `docker run --umask`, the container is created with
  your current umask. Otherwise `exec.bash` applies your umask to each command it runs.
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
@@SLOT:install@@

@@SLOT:sections@@

## State

All state is kept in the project directory and is gitignored:

- `.claude-config/`: Claude Code's configuration and login.
@@SLOT:state@@

## VS Code

`.devcontainer/devcontainer.json` builds the same Dockerfile, so "Reopen in Container"
gives the same environment. VS Code manages its own container, and the container user's
name comes from `$USER`.

## Pinned versions

`CLAUDE.md` explains how to update the pins.

- The base image (tag and digest) is pinned in `.devcontainer/Dockerfile`.
@@SLOT:pinned@@
