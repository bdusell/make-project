set -euo pipefail

usage() {
  echo "Usage: bash scripts/check_types.bash

Type check the project by running 'ty check' in the container. If there are type errors,
exit with a nonzero status.

Options:
  -h, --help  Show this message and exit."
}

if [[ $# -gt 0 ]]; then
  case $1 in
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
fi

exec bash "$(dirname -- "${BASH_SOURCE[0]}")"/exec.bash uv run ty check < /dev/null
