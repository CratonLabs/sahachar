# ADR 0001: Apache-2.0, a protected name, and a hosted service

Status: Accepted, 2026-12-11

## Context

The authors want Sahachar to be built on, contributed to and used commercially by others,
and to earn from a hosted service of their own, the way RStudio (Posit) and Plotly do.
The deployers are banks, insurers and government departments: their legal teams must
approve the licence quickly, and government buyers in India favour open source and
Digital Public Goods.

## Decision

1. The engine, SDK and plugins are licensed under the **Apache License 2.0**.
2. Contributions come under the **Developer Certificate of Origin** (sign-off), not a
   contributor licence agreement. Apache-2.0 already gives the authors every right the
   hosted service needs.
3. The name "Sahachar" is protected by a **trademark policy** (`TRADEMARKS.md`). Anyone
   may run the code; only the authors may offer a service under the name.
4. Revenue comes from the **hosted service** and the conveniences around it: operations,
   upgrades, multi-team routing, analytics, single sign-on and provisioning, compliance
   reports, and keeping corpora current. Never from safety (ADR 0005).

## Alternatives rejected

- **AGPL-3.0.** Stops a closed hosted fork, but many BFSI legal teams refuse it, which
  would shrink adoption among exactly the deployers we serve.
- **Source-available licences** (BSL, FSL, Elastic). Not OSI-approved: they would rule
  out Digital Public Good listing and cost government goodwill.
- **A CLA.** Heavier for contributors, and its main benefit (relicensing) is not needed.

## Consequences

- Anyone, including a competitor, may host Sahachar under another name. The defence is
  the name and being the best operator of it, not the licence.
- Every dependency must be compatible with Apache-2.0: no GPL or AGPL component.
