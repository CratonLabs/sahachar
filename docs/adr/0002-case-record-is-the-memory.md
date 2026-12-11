# ADR 0002: The case record is the memory, not the chat transcript

Status: Accepted, 2026-12-11

## Context

Chatbots forget because their memory is the transcript in the model's context. Long
conversations exceed it, summaries drop details, and a correction ("actually it was
Tuesday") sits beside the fact it corrects. A case in banking, insurance or a public
grievance can last weeks, across channels and people.

## Decision

1. The state of a case lives in a **structured record**: facts, each with its evidence
   (a verbatim span or a document region) and its history; open questions; deadlines;
   escalation state.
2. A **correction supersedes** a fact. The old fact is kept, marked superseded, with the
   words that superseded it. Nothing is silently overwritten.
3. Every model call receives a **fresh, compact view** built by code from the record (the
   current facts, the open questions, the last few turns), never the whole transcript.
4. The transcript is kept for audit and for evidence, not as working memory.
5. The person can always see **"what I have so far"** and correct it directly.
6. Returning to a case opens on a **summary built by code** from the record.

## Consequences

- A conversation three weeks long costs about as much per turn as one three minutes long,
  and nothing falls out of a context window.
- A human or a second channel picks up exactly where the last left off.
- The test suite can check memory directly: long, multi-turn conversations with
  corrections and topic switches must end in the right fact set.
