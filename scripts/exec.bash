set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")"/config.bash

usage() {
  echo "Usage: bash scripts/exec.bash COMMAND [ARGS...]

Run a command in the container, creating and starting the container first if necessary.
The command starts in the directory corresponding to the current directory. If this is
already running inside the container, run the command directly.

Arguments:
  COMMAND [ARGS...]  The command to run, with its arguments.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
  '') usage >&2; exit 2 ;;
esac

if [[ -n ${INSIDE_CONTAINER:-} ]]; then
  exec "$@"
fi

bash "$SCRIPTS_DIR"/ensure_container.bash
run_in_container "$@"
