# ADR 0003: Explain, never decide

Status: Accepted, 2026-12-11

## Context

Chatbots in regulated sectors are made restrictive because a model that speaks with
authority can mislead: promise a claim will be paid, tell someone they need not file a
complaint. Refusing everything is not safe either: the person learns nothing and gives up.

## Decision

1. **The model assists; code decides.** A language model transcribes, reads, extracts and
   phrases. What a fact is, which rule applies, who receives a case, which deadline runs
   and when to escalate are deterministic, tested code.
2. The engine **answers freely within the line between explaining and deciding**:

   | Allowed: explain, with citations | Not allowed: decide |
   |---|---|
   | "Your policy's zero-depreciation add-on (clause 4.2) covers plastic parts." | "Your claim will be approved." |
   | "They asked for this document because of rule X; here is their request." | "You do not need to file that." |
   | "Next, the surveyor visits within N days, under the insurer's timeline." | Choosing a recipient, or answering on the person's behalf |

3. **Cite or stay silent.** Every statement of fact cites a source in the case's corpus,
   at the version in force on the date that matters. Code checks every citation exists
   and supports the sentence before the answer is sent. If nothing supports an answer,
   the engine says so and points to the person or body who can answer.
4. Start strict: no "probably covered" judgements. Loosen only with evaluation evidence,
   through a new ADR.

## Consequences

- Answers are useful without being authoritative, which is what regulators, auditors and
  frightened people all need.
- The corpus becomes central: documents must be versioned, dated and addressable by
  clause.
