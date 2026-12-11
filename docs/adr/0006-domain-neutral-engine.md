# ADR 0006: A domain-neutral engine; domains are plugins

Status: Accepted, 2026-12-11

## Context

Sahachar began in Claim-max, an insurance-claims product. Its ideas (the record as memory,
grounded facts, explain-never-decide, deadlines, escalation) apply equally to banking
disputes, pension grievances, telecom complaints and public services. Built inside one
domain, it would be adopted by one.

## Decision

1. The engine in `packages/sahachar` knows cases, facts, evidence, corpora, deadlines,
   question plans, escalation, consent and channels. It names no insurer, bank, scheme or
   regulator.
2. A **domain plugin** in `plugins/` supplies: its fact vocabulary, its corpus sources,
   its deadline rules, its question priorities, its escalation routes, and its forms or
   packages.
3. **Insurance claims** (from Claim-max) is the first plugin. A second, unlike it (a
   banking dispute or a pension grievance), comes before the first release, to prove the
   engine is domain-neutral.
4. Sahachar is its own repository. Claim-max depends on it once its interfaces are
   stable; until then, ideas flow from Claim-max into Sahachar, never by copying code
   that names a domain into the engine.

## Consequences

- A test checks that the engine's code names no domain.
- Some generalisation work is needed before Claim-max can use the engine.
