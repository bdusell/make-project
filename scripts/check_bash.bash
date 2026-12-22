set -euo pipefail

usage() {
  echo "Usage: bash scripts/check_bash.bash [FILE...]

Check the syntax of bash scripts by running 'bash -n' on each. If any script has a
syntax error, print it and exit with a nonzero status. This runs on the host or in the
container, and it does not need the container.

Arguments:
  FILE...  The scripts to check. If none are given, check every .bash file and every
           file in .githooks that git tracks or does not ignore.

Options:
  -h, --help  Show this message and exit. Only recognized as the first argument."
}

case ${1:-} in
  -h|--help) usage; exit 0 ;;
esac

cd "$(dirname -- "${BASH_SOURCE[0]}")"/..

if [[ $# -gt 0 ]]; then
  files=("$@")
else
  mapfile -d '' files < <(
    git ls-files -z --cached --others --exclude-standard \
      -- '*.bash' ':(glob).githooks/*'
  )
fi

failed=0
for file in "${files[@]}"; do
  bash -n -- "$file" || failed=1
done
exit $failed
