# Contributing to Sahachar

Thanks for helping. Sahachar serves people at a bad moment in their lives, so the bar
for correctness and kindness is high. The process, though, is meant to be light.

## Before you start

- Read [`docs/vision.md`](docs/vision.md) and the decisions in [`docs/adr/`](docs/adr/).
  A change that goes against an accepted decision needs a new ADR first, not a pull
  request.
- Follow [`AGENTS.md`](AGENTS.md). It applies to people as much as to coding agents.

## Sign your work (Developer Certificate of Origin)

Sahachar uses the [Developer Certificate of Origin](https://developercertificate.org/)
(DCO), not a contributor licence agreement. By signing off a commit you state that you
wrote the change, or otherwise have the right to submit it under the project's licence.

Add a sign-off line to every commit:

```bash
git commit -s
```

which appends `Signed-off-by: Your Name <you@example.org>`. Pull requests whose commits
are not signed off cannot be merged.

Contributions are accepted under the Apache License 2.0 (section 5 of [`LICENSE`](LICENSE)).

## How a change is made

1. Open an issue, or comment on one, saying what you will change and why.
2. Write the tests first and see them fail.
3. Make them pass. Run `./mk check`; every gate must pass.
4. Open a pull request that says what changed, why, and how it was checked.

## What we will not merge

- Real personal data anywhere: in code, tests, fixtures, logs or examples. Synthetic data
  only.
- A test mode, mock branch or environment name in the engine's code. There is one code
  path.
- A change that lets the language model decide something code should decide (ADR 0003).
- A change that moves a safety feature out of the open-source engine (ADR 0005).
