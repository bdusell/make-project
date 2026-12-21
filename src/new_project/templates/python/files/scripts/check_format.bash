set -euo pipefail

usage() {
  echo "Usage: bash scripts/check_format.bash [FILE...]

Check that Python files are formatted by running 'ruff format --check' in the
container. If any file is not formatted, exit with a nonzero status and print how to
format it.

Arguments:
  FILE...  The files to check. If none are given, check the whole project.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
esac

exec_script=$(dirname -- "${BASH_SOURCE[0]}")/exec.bash
if ! bash "$exec_script" uv run ruff format --check -- "$@" < /dev/null; then
  echo "Format the files by running: bash scripts/exec.bash uv run ruff format" >&2
  exit 1
fi
