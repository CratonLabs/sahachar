# Sahachar

**Sahachar** (सहचर, "one who walks alongside") is an open-source engine for case-based
conversations: a person in trouble describes their problem in their own words, and
Sahachar keeps that problem, answers their questions from the documents that govern it,
and gets the case to the right human, for as long as the case lasts.

It is built for banking, financial services, insurance and government, where:

- the people asking are often non-technical, frightened, and sometimes desperate;
- the answers live in heavy, versioned policy text (policy wordings, regulator circulars,
  scheme rules);
- a wrong answer, a forgotten detail or a dead end has real consequences.

> Status: **pre-alpha**. The design is written down (`docs/`); the engine is not built yet.

## What makes it different

Most customer-service chatbots fail in two ways: they refuse to answer anything useful, or
they forget the problem halfway through a long conversation. Sahachar is designed against
both.

1. **The case record is the memory, not the chat transcript.** Every fact the person gives
   is kept with the words it came from. A correction replaces a fact and keeps its history.
   A conversation three weeks long is as sharp as one three minutes long
   ([ADR 0002](docs/adr/0002-case-record-is-the-memory.md)).
2. **It explains, and it never decides.** It answers freely from the person's own
   documents and the rules that apply, citing the clause and the version in force. Code,
   not the language model, decides everything that matters
   ([ADR 0003](docs/adr/0003-explain-never-decide.md)).
3. **Humans first, never a dead end.** A human is always one step away and receives the
   whole case. Where there is no human, a streamlined pipe takes the case to the right
   body, with a reference and a deadline
   ([ADR 0004](docs/adr/0004-humans-first-pipe-otherwise.md)).
4. **Safety is never a paid feature.** Escalation, distress handling, deadlines, consent
   and the audit trail are in the open-source engine, always
   ([ADR 0005](docs/adr/0005-safety-is-never-paid.md)).

Read [`docs/vision.md`](docs/vision.md) for the whole picture.

## Domains are plugins

The engine knows about cases, facts, documents, deadlines and escalation; it knows nothing
about insurance or pensions. Each domain is a plugin
([ADR 0006](docs/adr/0006-domain-neutral-engine.md)). Insurance claims, from the
Claim-max product, is the first.

## Developing

Everything runs in a dev container; the host needs only git and Docker.

```bash
./mk up      # build and start the dev container, install dependencies
./mk check   # every gate: lint, format, tests
./mk shell   # a shell inside the container
```

See [`AGENTS.md`](AGENTS.md) for the rules every contributor, human or agent, follows,
and [`CONTRIBUTING.md`](CONTRIBUTING.md) for how to contribute.

## Licence and name

The code is licensed under the [Apache License 2.0](LICENSE): you may use it, change it and
run it commercially. The name "Sahachar" is not covered by that licence; see
[`TRADEMARKS.md`](TRADEMARKS.md).
