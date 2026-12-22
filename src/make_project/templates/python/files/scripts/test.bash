set -euo pipefail

usage() {
  echo "Usage: bash scripts/test.bash [PYTEST_ARG...]

Run the unit tests by running 'pytest' in the container. If any test fails, exit with a
nonzero status.

Arguments:
  PYTEST_ARG...  Arguments passed to pytest, such as test files or options. If none
                 are given, run all tests.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
esac

exec bash "$(dirname -- "${BASH_SOURCE[0]}")"/exec.bash uv run pytest "$@" < /dev/null
