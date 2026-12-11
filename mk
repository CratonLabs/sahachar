#!/usr/bin/env bash
# The host wrapper. Everything except the container's lifecycle runs inside the dev
# container: `./mk check` is `docker compose exec dev make check`.
set -euo pipefail
cd "$(dirname "$0")"
target="${1:-help}"
case "$target" in
  up)    # the model's image is an artefact, built on first use (ops/lm/models.json)
         docker image inspect sahachar-lm:granite-4-1b >/dev/null 2>&1 || "$0" lm-build
         docker compose up -d --wait db lm && docker compose up -d --build dev \
           && docker compose exec -T dev make install ;;
  ci-up) # what `up` starts, without the model: CI does not build its image, and the
         # model's service test is skipped there
         export SAHACHAR_LM_URL=
         docker compose up -d --wait db && docker compose up -d --build dev \
           && docker compose exec -T dev make install ;;
  lm-build) # build the embedded model's image from the pins in ops/lm/models.json
         read -r release asset name repo file revision sha < <(python3 - <<'PY'
import json
d = json.load(open("ops/lm/models.json"))
m = d["models"][d["default"]]
print(d["runtime"]["release"], d["runtime"]["asset"], d["default"], m["repo"], m["file"], m["revision"], m["sha256"])
PY
)
         docker build --network host \
           --build-arg HTTP_PROXY="${HTTP_PROXY:-}" --build-arg HTTPS_PROXY="${HTTPS_PROXY:-}" \
           --build-arg http_proxy="${HTTP_PROXY:-}" --build-arg https_proxy="${HTTPS_PROXY:-}" \
           --build-arg LLAMA_RELEASE="$release" --build-arg LLAMA_ASSET="$asset" \
           --build-arg MODEL_REPO="$repo" --build-arg MODEL_FILE="$file" \
           --build-arg MODEL_REVISION="$revision" --build-arg MODEL_SHA256="$sha" \
           --build-arg MODEL_NAME="$name" -t "sahachar-lm:$name" ops/lm ;;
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
