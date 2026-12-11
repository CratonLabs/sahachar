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
