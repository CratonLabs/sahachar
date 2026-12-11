# The dev container: everything in this project runs here.
# Ubuntu, a non-root user, uv with Python 3.12, make and git.
FROM docker.io/astral/uv:0.13.7 AS uv

FROM docker.io/library/ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git make \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /uvx /usr/local/bin/

# Ubuntu 24.04 ships a user with uid 1000; rename it rather than add a second one.
RUN usermod -l dev -d /home/dev -m ubuntu && groupmod -n dev ubuntu \
    && mkdir -p /workspace && chown dev:dev /workspace

USER dev
ENV UV_PYTHON_INSTALL_DIR=/home/dev/.python \
    UV_PROJECT_ENVIRONMENT=/home/dev/venv \
    UV_CACHE_DIR=/home/dev/.cache/uv \
    UV_LINK_MODE=copy \
    UV_PYTHON=3.12 \
    UV_PYTHON_DOWNLOADS=never \
    RUFF_CACHE_DIR=/home/dev/.cache/ruff \
    MYPY_CACHE_DIR=/home/dev/.cache/mypy \
    PYTHONDONTWRITEBYTECODE=1 \
    IN_CONTAINER=1 \
    PATH=/home/dev/venv/bin:/usr/local/bin:/usr/bin:/bin
# Python 3.12 comes from uv, at build time; at run time uv never downloads an interpreter.
RUN UV_PYTHON_DOWNLOADS=automatic uv python install 3.12
WORKDIR /workspace
CMD ["sleep", "infinity"]
