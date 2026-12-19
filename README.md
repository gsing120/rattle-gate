# rattle-gate

AI writes the PR. Nobody can prove it thought about the auth change.

rattle-gate is a CI tripwire for the age of AI-generated pull requests:
if a change touches security-sensitive code, it must also carry
evidence that someone thought about correctness. No evidence, red check.

Named for Anthropic's [Rattle](https://github.com/anthropics/rattle),
the proof-carrying language that is the endgame for this idea.
rattle-gate is the gate you can adopt before your codebase can prove
anything. Not affiliated with Anthropic.

Sensitive by default: `auth`, `payment`, `billing`, `crypto`, `token`,
`session`, `permission`, `parser`, `upload`, `webhook`, `sql`, `iac`, and
their close relatives (`login`, `password`, `jwt`, `rbac`, `checkout`,
`deserialize`, `migration`, `.tf`, `.tfvars`, `terraform`, `helm`, `ansible`, ...).

Evidence that satisfies the gate, changed in the same PR:

- tests (`tests/`, `test_*.py`, `*_test.go`, `*.test.ts`, `*.spec.*`)
- specs (`specs/`)
- proofs (`proofs/`)
- contracts (`contracts/` or any `*contract*` file)
- an evidence note (`PROOF.md`, `EVIDENCE.md`, any `*evidence*` file)

## GitHub Action

```yaml
name: rattle-gate
on: [pull_request]
jobs:
  rattle-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: gsing120/rattle-gate@v1
```

That is the whole setup. The action diffs against the PR base branch
and fails with a message naming the sensitive files and what evidence
would satisfy the gate.

## CLI

```sh
pip install rattle-gate

# Explicit file list
rattle-gate src/auth/login.py src/ui/button.tsx

# From a file, one path per line ('-' for stdin)
git diff --name-only origin/main...HEAD | rattle-gate --files-from -

# Let rattle-gate run git itself
rattle-gate --base origin/main

# Machine-readable
rattle-gate --base origin/main --json
```

Example failure:

```text
Sensitive files changed:
  src/auth/login_handler.py  [auth]
  src/payments/checkout.py  [payment]
rattle-gate: FAIL. Sensitive files changed with no evidence: src/auth/login_handler.py, src/payments/checkout.py. Add evidence in the same PR: tests covering the change, a spec in specs/, a proof in proofs/, a contract, or a PROOF.md / EVIDENCE.md note explaining why the change is correct.
```

Exit codes: `0` pass, `1` gate failed, `2` usage or I/O error.

## Configuration

Optional `rattle-gate.toml` in the repo root, a deliberately tiny
format, one key per line:

```toml
# Replace the sensitive keyword set. "category:keyword" groups keywords.
sensitive_patterns = auth:login, auth:password, payment, webhook

# Replace the evidence globs.
evidence_patterns = tests/*, proofs/*, PROOF.md

# Drop matching changed files before evaluation.
ignore_patterns = docs/*, *.md

# How many evidence files a sensitive change needs.
min_evidence = 1
```

TOML-style lists also work: `sensitive_patterns = ["auth", "payment"]`.
Unknown keys are an error, so a typo fails loudly instead of silently
disabling the gate.

## Honest limits

- rattle-gate checks that evidence **exists**. It does not check that
  the tests are good, that the spec matches the code, or that a proof
  is correct. A one-line PROOF.md saying "trust me" passes. The point
  is to force the pause and leave an artifact a reviewer can judge.
- Classification is path-name heuristics. It will miss sensitive code
  in innocently named files and occasionally flag innocent ones
  (`author` is excluded; your codebase will find its own cases).
  Tune `sensitive_patterns` and `ignore_patterns` for your repo.
- It sees file names, not diffs. A comment-only change to an auth
  file still needs evidence. That friction is intentional, and
  `ignore_patterns` is the escape hatch.

## The endgame

The real fix for "did the AI think about correctness" is proof, not
process. Anthropic's [Rattle](https://github.com/anthropics/rattle)
is a research-preview language where functions carry `requires` /
`ensures` contracts and the compiler checks machine proofs down to
the executable bytes, so review shifts from reading every line to
checking the contract says what you want. Rattle is not production
ready today. rattle-gate is the step you can take this week: sensitive
changes must ship with *something* a human or a checker can verify,
and when proof tooling matures, `proofs/` is already where it lands.

## Sibling tools

- [skill-scan](https://github.com/gsing120/skill-scan): safety scanner for agent skills
- [agentmd-lint](https://github.com/gsing120/agentmd-lint): lint AGENTS.md and CLAUDE.md
- [context-budget](https://github.com/gsing120/context-budget): pack a repo into an agent context under a token budget
- [env-doctor](https://github.com/gsing120/env-doctor): check .env against .env.example, values never printed

## Licence

MIT
