# Sahachar: vision

Status: draft, 2026-12-11.

## 1. The problem

A person's claim is rejected, their pension stops, money leaves their account through a
fraud, or a car accident leaves them with a damaged vehicle and a policy they have never
read. They turn to a chat window. Today, it usually fails them in one of two ways.

- **It refuses.** Fearful of saying something wrong, the bot answers only from a narrow
  script: "Please contact customer care." The person learns nothing.
- **It forgets.** Over a long conversation, or across days, the bot loses the thread. The
  person repeats themselves, is asked again for what they already said, and is told
  something that contradicts an earlier answer.

For people who are non-technical, frightened and sometimes desperate, both failures do
real harm: missed deadlines, abandoned claims, lost money, and lost trust in the
institution.

## 2. Who it serves

**The people on the other end** type in fragments, repeat themselves, mix languages, get
angry, and may be using a shared, low-cost phone on a weak network. Many reach the service
through someone else: a relative, a bank correspondent, a Common Services Centre operator,
an NGO volunteer, an insurance agent.

**The organisations that deploy it** are banks, NBFCs, insurers, intermediaries and
government departments: policy-heavy, regulated, audited, and often required to run on
their own infrastructure.

## 3. Principles

1. **The case record is the memory** (ADR 0002). What the person said is kept as facts,
   each with the words it came from. The model sees a fresh, compact view of the case on
   every turn, never a growing transcript it may lose.
2. **Explain, never decide** (ADR 0003). Answer freely from the person's own documents and
   the rules that govern them, with citations. Code decides; the model reads and phrases.
3. **Cite or stay silent.** Every statement of fact points to its source: a clause and the
   version in force on the date that matters. Where nothing supports an answer, say "I do
   not know; here is who does."
4. **Humans first, never a dead end** (ADR 0004).
5. **Safety is never a paid feature** (ADR 0005).
6. **Kind and honest under pressure.** "I cannot promise that. Here is what your policy
   says, and what happens next."
7. **Plain language by default.** Answer at the reading level of the question; offer the
   exact clause on request. Voice in and out from the start.
8. **Never ask for an OTP, PIN or password**, and say so up front. Desperate people are the
   main targets of fake helplines.

## 4. How it works

### 4.1 The core model

| Concept | What it is |
|---|---|
| **Case** | One problem of one person, from first contact to resolution. The unit of memory |
| **Fact** | A value about the case (a date, an amount, a policy number, an event), with its evidence (the verbatim words or the document region) and its history. A correction **supersedes** a fact; it never silently overwrites it |
| **Corpus** | The documents that govern the case: policy wordings, terms, regulator circulars, scheme rules. **Versioned and dated**: an answer cites the version in force on the date that matters (the date of loss, of application, of the transaction) |
| **Deadline** | A date computed by code from facts and rules: an appeal window, a grievance timeline, ombudsman eligibility. Shown to the person: "You have 12 days left to appeal" |
| **Question plan** | What the engine still needs to ask, planned by code, within a fixed budget. Anything the person volunteers is taken in and shrinks the plan |
| **Escalation** | A state of the case, not the end of the chat: handed to a human queue or an external route, with the whole record |
| **Assisted by** | The relation that lets a relative, a correspondent, an operator or an agent act for the person, with consent and an audit trail |
| **Distress policy** | Fixed, tested responses, decided by code, to injury, self-harm, ongoing fraud and urgent deadlines. They come before everything else |

### 4.2 One turn

1. The person writes or speaks, on any channel.
2. Deterministic code extracts what it can (dates, amounts, identifiers, negations); the
   model extracts the rest. A fact is kept only if its evidence is a verbatim span.
3. Code checks the distress policy first.
4. Code updates the case: new facts, superseded facts, deadlines, the question plan.
5. If the person asked something, the engine retrieves the governing clauses for the
   dates that matter, and the model phrases an answer that cites them. Code checks every
   citation before the answer is sent.
6. The reply goes out with "what I have so far" available, so the person can see the
   engine has not forgotten and can correct it directly.

Coming back after days opens on a short summary that code builds from the record.

### 4.3 Escalation

One interface, two built-in kinds of handler (ADR 0004):

- **Human queue.** A console ships with the engine. The case arrives with its facts and
  evidence, deadlines and a conversation summary: the person never repeats themselves.
- **External route.** Where no human is configured, available or responding in time, the
  engine prepares a complete grievance package for the right body (the institution's
  grievance cell, an ombudsman, a public grievance portal). Where the body offers an API
  it files directly; otherwise it gives the person a filled-in document, steps, the
  deadline and reminders. The person always leaves with a reference and a date.

### 4.4 Channels and languages

The engine is independent of the channel: web, app, WhatsApp, SMS and voice menus read and
write the same case. Speech and translation are adapters; for Indian deployments, an
adapter to Bhashini, the government's language platform, is natural, and an embedded
model is the offline fallback.

### 4.5 Models

A deployment chooses its models. The engine runs out of the box on a small embedded model
on the deployer's own machines; a deployer may plug in a larger hosted model under its own
privacy rules. Prompts carry only what a step needs, never more identifiers than the text
itself.

## 5. Domains are plugins

The engine knows nothing about any one domain (ADR 0006). A domain plugin supplies:
its fact vocabulary, its corpus sources, its deadline rules, its question priorities, its
escalation routes and its forms. Insurance claims, from the Claim-max product, is the
first; a banking dispute or a pension grievance is the second, to prove the engine is
really domain-neutral.

## 6. Open source and the hosted service

The engine, its SDK and its plugins are Apache-2.0 (ADR 0001): anyone may build on them,
contribute, and run them commercially. The authors earn from a **hosted service** built on
the engine, the way RStudio (Posit) and Plotly do: operations, upgrades, multi-team
routing, analytics, single sign-on, compliance reports, and keeping corpora current as
regulators and schemes change. Safety features are never among the paid ones (ADR 0005).

The project aims for listing as a **Digital Public Good**, which government buyers and
international funders look for.

## 7. What is not decided yet

- The first plugin after insurance.
- The minimum console a self-hosted deployment gets, and what is hosted-only.
- How the engine is extracted from Claim-max, and when Claim-max starts to depend on it.
- The trademark search and registration of the name.
