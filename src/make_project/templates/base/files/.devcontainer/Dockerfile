# The base image is pinned by tag and digest, so builds are reproducible. Update it
# deliberately.
@@SLOT:header@@
FROM @@DEBIAN_IMAGE@@

@@SLOT:args@@
ARG USER_NAME=dev
ARG USER_UID=1000
ARG GROUP_NAME=dev
ARG GROUP_GID=1000

# Fail a RUN if any command in a pipeline fails, not just the last one.
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# To add a system package, add it to this list and rebuild the image.
RUN DEBIAN_FRONTEND=noninteractive apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install --yes --no-install-recommends \
        # TLS certificate verification for the HTTPS downloads done by curl and git.
        ca-certificates \
        # Runs the installers (such as Claude Code's) during the image build.
        curl \
        # Claude Code uses git for repository status, diffs, and commits.
        git \
        # Lets git push and pull over SSH, using the host's SSH agent.
        openssh-client \
@@SLOT:apt@@
    && rm -rf /var/lib/apt/lists/*

@@SLOT:root_setup@@
# Create a user and group matching the host's, so files created in the bind-mounted
# project directory are owned by the host user. If the GID already exists in the
# image, reuse that group. The login shell is set explicitly because useradd
# defaults to /bin/sh, and VS Code's terminal starts the user's login shell.
RUN if getent group $GROUP_GID > /dev/null; then \
        GROUP_NAME=$(getent group $GROUP_GID | cut -d: -f1); \
    else \
        groupadd --gid $GROUP_GID $GROUP_NAME; \
    fi && \
    useradd --uid $USER_UID --gid $GROUP_GID --create-home --shell /bin/bash $USER_NAME

USER $USER_NAME

# Claude Code's native installer puts the binary in ~/.local/bin and can update itself
# without root. It also leaves files in ~/.claude and ~/.claude.json, which are removed
# because CLAUDE_CONFIG_DIR (set below) points into the project directory instead.
RUN curl -fsSL https://claude.ai/install.sh | bash && \
    rm -rf ~/.claude ~/.claude.json
ENV PATH=/home/$USER_NAME/.local/bin:$PATH

# The project is bind-mounted here. The scripts and devcontainer.json assume this path.
# All mutable state goes in the project directory (all gitignored).
WORKDIR /workspace
ENV CLAUDE_CONFIG_DIR=/workspace/.claude-config
@@SLOT:env@@

# Lets scripts tell whether they are running inside the container.
ENV INSIDE_CONTAINER=1
