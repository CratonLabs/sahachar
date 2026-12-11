#!/usr/bin/env bash
# The host wrapper. Everything except the container's lifecycle runs inside the dev
# container: `./mk check` is `docker compose exec dev make check`.
set -euo pipefail
cd "$(dirname "$0")"
target="${1:-help}"
case "$target" in
  up)    docker compose up -d --build dev && docker compose exec -T dev make install ;;
  down)  docker compose down ;;
  shell) docker compose exec dev bash ;;
  # Under rootless Docker the container cannot write the source tree (defaults-taken 4):
  # it prints what changes, and the host writes it.
  lock)  docker compose exec -T dev make -s lock-print > uv.lock.new \
           && mv uv.lock.new uv.lock && docker compose exec -T dev make install ;;
  fix)   # lint fixes first, then formatting computed on the result
         for step in fix-lint-diff fix-format-diff; do
           diff="$(mktemp)"
           docker compose exec -T dev make -s "$step" > "$diff"
           [ ! -s "$diff" ] || git apply -p0 "$diff"
         done ;;
  *)     docker compose exec -T dev make "$@" ;;
esac
