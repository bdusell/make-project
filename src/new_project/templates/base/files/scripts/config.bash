# Settings and helpers shared by the scripts. Sourced by them; not meant to be run
# directly.

SCRIPTS_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
PROJECT_DIR=$(dirname -- "$SCRIPTS_DIR")
# Name of the container and of the image it is created from. Change it to keep several
# separate containers.
CONTAINER_NAME=@@CONTAINER_NAME@@
IMAGE_NAME=$CONTAINER_NAME

# Older Docker versions have no `docker run --umask`.
docker_supports_umask() {
  [[ $(docker run --help 2>&1) == *--umask* ]]
}

# Run a command in the container, starting in the directory corresponding to the current
# directory. Does not create or start the container.
run_in_container() {
  local here workdir=/workspace
  here=$(pwd -P)
  if [[ $here == "$PROJECT_DIR" || $here == "$PROJECT_DIR"/* ]]; then
    workdir=/workspace${here#"$PROJECT_DIR"}
  fi
  # Without these, docker exec sets TERM=xterm and omits COLORTERM, so programs fall
  # back to a limited palette.
  local -a flags=(--interactive --workdir "$workdir" --env TERM --env COLORTERM)
  if [[ -t 0 && -t 1 ]]; then
    flags+=(--tty)
  fi
  if docker_supports_umask; then
    # The container was created with --umask, which every exec'd process inherits.
    docker exec "${flags[@]}" "$CONTAINER_NAME" "$@"
  else
    # This fallback applies the host's current umask to each command.
    docker exec "${flags[@]}" "$CONTAINER_NAME" \
      sh -c 'umask "$0"; exec "$@"' "$(umask)" "$@"
  fi
}
