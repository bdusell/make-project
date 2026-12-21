set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")"/config.bash

usage() {
  echo "Usage: bash scripts/exec.bash COMMAND [ARGS...]

Run a command in the container, creating and starting the container first if necessary.
The command starts in the directory corresponding to the current directory.

Arguments:
  COMMAND [ARGS...]  The command to run, with its arguments.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
  '') usage >&2; exit 2 ;;
esac

bash "$SCRIPTS_DIR"/ensure_container.bash
run_in_container "$@"
