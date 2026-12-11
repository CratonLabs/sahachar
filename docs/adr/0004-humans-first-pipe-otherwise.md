# ADR 0004: Humans first; a streamlined pipe otherwise

Status: Accepted, 2026-12-11

## Context

People in distress need a human, and BFSI regulators and government grievance systems
require an escalation path. Not every deployment has a human team, or has one at every
hour. A bot that ends in "please try later" abandons the person.

## Decision

1. Escalation is **one interface with two built-in kinds of handler**:
   - **Human queue**: a console in the open-source engine. The case arrives with its whole
     record (facts and evidence, deadlines, a summary), so the person never repeats
     themselves.
   - **External route**: a complete grievance package for the right body (the
     institution's grievance cell, an ombudsman, a public grievance portal). Filed through
     the body's API where one exists; otherwise given to the person as a filled-in
     document with steps, the deadline and reminders.
2. Human handling is **strongly recommended**. A deployment with no human queue starts
   with a visible warning, and the operator must configure the external route explicitly.
3. **Escalation is a state of the case**, not the end of the conversation. If a human
   queue does not respond within its deadline, the case falls through to the external
   route automatically, and the person is told what happened and why.
4. "Talk to a person" is always available and never hidden.
5. **No dead end.** Every escalation leaves the person with a reference and a date.

## Consequences

- Each domain plugin supplies its escalation routes and package formats.
- Routing between multiple teams, assignment rules and service-level reports may be
  hosted-only conveniences; reaching a human and the external route may not (ADR 0005).
