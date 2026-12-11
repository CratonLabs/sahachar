# Every target runs inside the dev container. On a host, `make X` and `./mk X` both
# forward into it; the host itself only runs git, Docker and file edits.
SHELL := /bin/bash
.DEFAULT_GOAL := help

ifndef IN_CONTAINER

.PHONY: $(MAKECMDGOALS) help
help $(MAKECMDGOALS):
	@./mk $@

else

PY := uv run --frozen --all-packages --no-sync

.PHONY: help install lock-print lint format-check typecheck fix-lint-diff fix-format-diff test check migrate serve

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: ## Install the locked dependencies into the container's environment
	uv sync --frozen --all-packages

lock-print: ## Re-lock in a scratch copy and print the new uv.lock (`./mk lock` writes it)
	@work=$$(mktemp -d /tmp/lock.XXXXXX) \
	&& find . \( -name pyproject.toml -o -name README.md \) -not -path './.git/*' \
	   | tar -cf - -T - | tar -xf - -C $$work \
	&& { [ ! -f uv.lock ] || cp uv.lock $$work/uv.lock; } \
	&& cd $$work && UV_PROJECT_ENVIRONMENT=$$work/.venv uv lock -q \
	&& cat $$work/uv.lock

lint: ## ruff check
	$(PY) ruff check

format-check: ## ruff format --check
	$(PY) ruff format --check

fix-lint-diff: ## Print ruff's lint fixes as a diff (`./mk fix` applies it)
	@$(PY) ruff check --fix-only --diff -q . 2>/dev/null; true

fix-format-diff: ## Print ruff's formatting as a diff (`./mk fix` applies it, after the lint fixes)
	@$(PY) ruff format --diff -q . 2>/dev/null; true

typecheck: ## mypy, strict, on every package's source
	$(PY) mypy

test: ## pytest
	$(PY) pytest -q

migrate: ## Bring the sandbox's database to the latest migration
	$(PY) python -m sahachar_server migrate

serve: migrate ## Run the API on 127.0.0.1:8000 (API docs at /v1/docs)
	$(PY) python -m sahachar_server serve

check: lint format-check typecheck test ## Every gate (CI runs this, and nothing else)

endif
