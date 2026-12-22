set -euo pipefail

usage() {
  echo "Usage: bash scripts/check_lint.bash [FILE...]

Lint Python files by running 'ruff check' in the container. The lint rules include the
88-column limit. If any file has a problem, exit with a nonzero status.

Arguments:
  FILE...  The files to check. If none are given, check the whole project.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
esac

exec_script=$(dirname -- "${BASH_SOURCE[0]}")/exec.bash
exec bash "$exec_script" uv run ruff check -- "$@" < /dev/null
