set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")"/config.bash

usage() {
  echo "Usage: bash scripts/ensure_container.bash [--rebuild] [--recreate]

Ensure the image exists and the container is created and running. The project directory
is bind-mounted at /workspace in the container.

Options:
  --rebuild   Rebuild the image even if it already exists.
  --recreate  Remove the existing container, if any, and create a fresh one.
  -h, --help  Show this message and exit."
}

image_args=()
recreate=false
for arg in "$@"; do
  case $arg in
    --rebuild) image_args+=(--rebuild) ;;
    --recreate) recreate=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

bash "$SCRIPTS_DIR"/ensure_image.bash "${image_args[@]}"

# This is an empty string if the container does not exist.
state=$(
  docker inspect --format '{{.State.Status}}' "$CONTAINER_NAME" 2> /dev/null || true
)
if $recreate && [[ -n $state ]]; then
  docker rm --force "$CONTAINER_NAME" > /dev/null
  state=
fi

if [[ -z $state ]]; then
  create_flags=(--security-opt no-new-privileges)
  if docker_supports_umask; then
    create_flags+=(--umask "$(umask)")
  fi
  if [[ -n ${SSH_AUTH_SOCK:-} && -S $SSH_AUTH_SOCK ]]; then
    # Forward the host's SSH agent, so that git can use SSH keys without the container
    # holding them. The socket stays in use only as long as the host's agent does, so
    # recreate the container if the agent restarts.
    create_flags+=(--volume "$SSH_AUTH_SOCK":/ssh-agent --env SSH_AUTH_SOCK=/ssh-agent)
  fi
  docker run --detach --init \
    --name "$CONTAINER_NAME" \
    "${create_flags[@]}" \
    -v "$PROJECT_DIR":/workspace \
    "$IMAGE_NAME" \
    sleep infinity > /dev/null
elif [[ $state != running ]]; then
  docker start "$CONTAINER_NAME" > /dev/null
fi

container_image_id=$(docker inspect --format '{{.Image}}' "$CONTAINER_NAME")
current_image_id=$(docker image inspect --format '{{.Id}}' "$IMAGE_NAME")
if [[ $container_image_id != "$current_image_id" ]]; then
  echo "Warning: container '$CONTAINER_NAME' was created from an older image." >&2
  echo "Run: bash scripts/ensure_container.bash --recreate" >&2
fi

if [[ ! -d $PROJECT_DIR/.venv ]]; then
  echo "Note: .venv does not exist yet. Create it by running:" \
    "bash scripts/ensure_venv.bash" >&2
fi
