set -euo pipefail

usage() {
  echo "Usage: bash scripts/venv_shell.bash

Open a bash shell in the container with the project's virtual environment active,
creating and starting the container first if necessary.

Options:
  -h, --help  Show this message and exit."
}

if [[ $# -gt 0 ]]; then
  case $1 in
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
fi

exec bash "$(dirname -- "${BASH_SOURCE[0]}")"/exec.bash uv run bash
