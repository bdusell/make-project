set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")"/config.bash

usage() {
  echo "Usage: bash scripts/ensure_image.bash [--rebuild]

Build the Docker image if it does not exist yet. The container user is created with the
same name, ID, group, and group ID as the host user.

Options:
  --rebuild   Build the image even if it already exists.
  -h, --help  Show this message and exit."
}

rebuild=false
for arg in "$@"; do
  case $arg in
    --rebuild) rebuild=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

if ! $rebuild && docker image inspect "$IMAGE_NAME" > /dev/null 2>&1; then
  exit 0
fi

if [[ $(id -u) -eq 0 ]]; then
  echo "Run this as a non-root host user; the container user mirrors the host user." >&2
  exit 1
fi

docker build \
  --file "$PROJECT_DIR"/.devcontainer/Dockerfile \
  --tag "$IMAGE_NAME" \
  --build-arg USER_NAME="$(id -un)" \
  --build-arg USER_UID="$(id -u)" \
  --build-arg GROUP_NAME="$(id -gn)" \
  --build-arg GROUP_GID="$(id -g)" \
  "$PROJECT_DIR"/.devcontainer
