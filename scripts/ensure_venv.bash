set -euo pipefail

usage() {
  echo "Usage: bash scripts/ensure_venv.bash

Create or update .venv from pyproject.toml and uv.lock by running 'uv sync'. Works both
inside and outside the container; outside, it runs 'uv sync' in the container.

Options:
  -h, --help  Show this message and exit."
}

if [[ $# -gt 0 ]]; then
  case $1 in
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
fi

scripts_dir=$(dirname -- "${BASH_SOURCE[0]}")
if [[ -n ${INSIDE_CONTAINER:-} ]]; then
  cd -- "$scripts_dir"/..
  uv sync
else
  exec bash "$scripts_dir"/exec.bash uv sync
fi
