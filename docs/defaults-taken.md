# Defaults taken

Each default taken without asking the maintainers, numbered, newest last. Change one by
adding a new entry that replaces it.

1. **The name.** "Sahachar" (सहचर, "one who walks alongside"), chosen by the maintainer on
   2026-12-11 after a conflict search: Sahay clashed with GeM Sahay, Sahayak with several
   assistants, Samadhan, Nivaran and Vishwas with grievance portals or banks, and Saarathi
   with the transport ministry's licence system. A formal trademark search is still to be
   done.
2. **Repository layout.** A uv workspace: the engine in `packages/sahachar`, plugins in
   `plugins/` (none yet), project-wide tests in `tests/`. Mirrors Claim-max, so code can
   move between them.
3. **Python 3.12, ruff and pytest**, the same versions as Claim-max, so the two share
   tooling.
4. **The dev container never writes the source tree.** Under rootless Docker its user
   cannot. Instead of Claim-max's copy-out folder, the container prints what changes and
   the host writes it: `./mk lock` writes the printed `uv.lock`, and `./mk fix` applies
   ruff's printed diff with `git apply`.
5. **Downloads during a build** use the proxy named in the host's `HTTP_PROXY` and
   `HTTPS_PROXY`, if set; otherwise the network directly. A contributor without a proxy
   needs nothing extra. The container uses the host's network, so a proxy on the host's
   127.0.0.1 is reachable from inside it.
6. **No CI workflow yet.** It is added with the first engine code; until then `./mk check`
   is the gate.
7. **Whose words ground a fact.** The person's and a helper's (someone assisting them).
   Never the assistant's: a model cannot make something a fact by saying it. Not yet
   staff's either; that waits for the human console, which will need its own rule for
   recording what a person said by phone.
8. **When two values are the same.** Text is compared ignoring case and spacing; every
   other value must be the same type and equal (`True` is not `1`). Anything more (dates
   in words, amounts in lakh) is normalised by code before `record`, never by the engine
   guessing.
9. **Ids and time.** Turn and fact ids are sequential per case (`t1`, `f1`), so tests and
   audit logs are readable. The engine reads no clock: every time is passed in and must
   carry a time zone.
10. **The case record lives in memory for now.** Storage comes as its own slice; the
    record's append-only shape is meant to map onto an event table.
11. **Sandbox ports.** Postgres on 127.0.0.1:55433 and the embedded model on
    127.0.0.1:18081, so the sandbox runs beside Claim-max's (55432, 8080) on one machine.
12. **The model in CI.** CI does not build the model's image (about 1 GB of weights on
    every run); `./mk ci-up` starts everything else, and the model's service test is
    skipped there. Everything that needs a model's answers will use recorded answers in
    tests, so CI still covers it.
13. **The embedded model's pins are Claim-max's**: llama.cpp b12359 and IBM Granite 4.0
    1B, with the same SHA-256 checks, so both products run the measured model.
14. **A deprecation warning is left visible.** Starlette warns that its test client's use
    of httpx is deprecated in favour of a successor package. Not acted on until FastAPI's
    own guidance changes; a new dependency is not added on a warning.
15. **CI actions are pinned by major version tag** (`actions/checkout@v4`), not by commit
    SHA, until the repository is public; pin by SHA before the first release.
16. **The event log is append-only, enforced by the database.** A trigger refuses every
    update, delete and truncate on `sahachar.case_events`, so the record is its own audit
    trail. Erasing a person's data at their request (their right under the DPDP Act) will
    be a separate, audited path, most likely by destroying a per-case encryption key; it
    is designed with the consent slice, not by loosening the trigger.
17. **A case loads by replaying its whole log** through the engine's checks. Simple and
    tamper-evident; it costs time in proportion to the case's length. Snapshots are added
    only when a measured case is too slow to load.
18. **Concurrent writers are caught, not merged.** Each event has a sequence number per
    case; a second writer appending the same number gets `StaleCase`, nothing is written,
    and it must load again and redo its change. A new case whose id is already taken gets
    the same error.
19. **A quote stores its position, not its words.** Replay checks that a quote still points
    to a non-blank span of its turn, but a turn changed to different text of the same
    length would not be caught. The log is append-only, so this needs database access to
    exploit; storing the quoted words for a stronger check is left for the tamper-evidence
    work (hash chaining) with the audit slice.
