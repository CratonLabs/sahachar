# ADR 0005: Safety is never a paid feature

Status: Accepted, 2026-12-11

## Context

The authors earn from a hosted service (ADR 0001). The people Sahachar serves are often
vulnerable. If safety features were hosted-only, every self-hosted deployment (a state
department, a small cooperative bank) would be the less safe one.

## Decision

These are always in the open-source engine, complete and maintained:

- Escalation to a human queue and the external route (ADR 0004).
- The distress policy: fixed, tested responses to injury, self-harm, ongoing fraud and
  urgent deadlines.
- Deadline computation and display.
- Consent records, the "assisted by" relation and its audit.
- The audit trail of every action on a case.
- Citation checking (ADR 0003).
- Data export and deletion for the person.

The hosted service may add convenience, scale and operations around them, never a safer
version of them.

## Consequences

- This commitment is published and can be relied on by deployers, which also helps with
  government buyers and Digital Public Good listing.
- A proposal to make any of the above hosted-only is refused without a new ADR, and an
  ADR that removes one of them needs a public consultation with contributors.
