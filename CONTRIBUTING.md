# Contributing

rattle-gate stays small and dependency-free on purpose. The best
contributions are small too.

## Good first issues

- A sensitive keyword set for a framework or language ecosystem
  (Rails, Django, Spring, Laravel, Phoenix...), with tests showing
  real paths it catches and innocent paths it does not.
- An evidence pattern for a test or proof convention we miss
  (property tests, fuzz targets, TLA+ specs, Lean/Coq/Rattle proofs,
  snapshot dirs).
- A false-positive report with the path that tripped the gate and
  what the file actually does. These tune the exclusions list.
- Docs: a setup snippet for GitLab CI, Bitbucket Pipelines, or a
  pre-commit hook.

## Rules

- One change per PR, with a test. Run `python3 -m unittest discover -s tests`.
- No new runtime dependencies. Standard library only.
- Never weaken a default to make a test pass. If a default is wrong,
  say why in the PR and change the test with it.
- Honest limits stay in the README. rattle-gate checks evidence
  exists, not that it is correct, and we do not claim otherwise.
