# Instructions for anyone working in this repository

This file is for whichever coding agent or person picks the work up. It assumes nothing
about the tool you are.

## What this is

Sahachar is an open-source, domain-neutral engine for case-based conversations with
people in distress, for banking, financial services, insurance and government. Read
[`docs/vision.md`](docs/vision.md), then the decisions in [`docs/adr/`](docs/adr/).

## The things you must not get wrong

1. **Run nothing from this project on the host.** Everything runs in the dev container:
   `./mk <target>`. The host runs only git, Docker and file edits.
2. **Write the tests for a piece of work first**, see them fail, then make them pass.
3. **Commit only when `./mk check` passes.** Put the gate's summary in the commit body and
   sign off every commit (`git commit -s`, see [`CONTRIBUTING.md`](CONTRIBUTING.md)).
4. **Synthetic data only.** No personal value in code, a fixture, a log, an error, an
   audit event or a test name.
5. **The model assists; code decides** (ADR 0003). A language model may transcribe, read,
   extract and phrase. Every decision (what a fact is, who receives a case, which deadline
   applies, when to escalate) is deterministic, tested code.
6. **The case record is the memory** (ADR 0002). Never make correctness depend on chat
   history being in a model's context.
7. **Safety stays in the open engine** (ADR 0005). Never put escalation, distress
   handling, deadlines, consent or the audit trail behind a paid or hosted-only feature.
8. **One code path.** No test mode, mock branch or environment name in `packages/` or
   `plugins/`.
9. **Never edit an accepted ADR** to make a change fit. Write a new ADR that supersedes it.
10. **Take the safest default and log it** in [`docs/defaults-taken.md`](docs/defaults-taken.md),
    numbered. Stop and ask the maintainers only for a credential, a blocked download, an
    unclear licence or a specification that cannot be read.

## Commands

| What | Command |
|---|---|
| Start the sandbox (dev, Postgres with pgvector, the embedded model) | `./mk up` |
| Build the embedded model's image (`up` does it on first use) | `./mk lm-build` |
| Start the sandbox without the model, as CI does | `./mk ci-up` |
| Every gate (lint, format, types, tests) | `./mk check` |
| Fix lint and formatting | `./mk fix` |
| Tests only | `./mk test` |
| Migrate the sandbox's database | `./mk migrate` |
| Run the API on 127.0.0.1:8000 (docs at `/v1/docs`) | `./mk serve` |
| A shell in the container | `./mk shell` |
| After changing a `pyproject.toml` | `./mk lock` |

## Where things are

| Path | Holds |
|---|---|
| `docs/vision.md` | What Sahachar is for and how it works |
| `docs/adr/` | Architecture decisions, numbered, never edited once accepted |
| `docs/defaults-taken.md` | Every default taken, numbered |
| `packages/sahachar` | The engine: plain Python, no dependencies (ADR 0007) |
| `packages/sahachar-server` | The HTTP API (FastAPI), every route under `/v1` |
| `packages/sahachar-store` | Storage: the case record as an append-only event log in Postgres; migrations in `src/sahachar_store/migrations` |
| `docs/build-vs-buy.md` | Every dependency, its licence and why; add a row before using one |
| `plugins/` | Domain plugins (none yet; insurance claims is the first) |
| `tests/` | Project-wide tests |
| `ops/dev/` | The dev container |
| `ops/lm/` | The embedded model's image and its pinned weights (`models.json`) |
