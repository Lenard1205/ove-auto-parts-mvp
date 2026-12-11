# OVE Auto-Parts Quoting MVP Constitution

## Core Principles

### I. Frozen Specification First
Every domain capability MUST be specified in `specs/<NNN-feature>/spec.md` using deterministic decimal formulas and explicit domain invariants before implementation. Once committed to `main`, `spec.md` and this `constitution.md` are frozen: developer pull requests MUST NOT modify them.

### II. Exact Monetary Arithmetic (Decimal-Only)
All monetary values, tax rates, discount rates, and fees MUST use `decimal.Decimal`. Binary floating-point (`float`) arithmetic is strictly prohibited in domain calculations. Rounding rules (`ROUND_HALF_UP` for currency amounts, `ROUND_CEILING` for minimum margin floors) MUST be deterministic and explicitly tested.

### III. Falsification Over False Certainty
Passing unit or property-based tests NEVER proves absolute code correctness (OVE Security Constraint #8). Tests can only falsify declared invariants; every candidate commit MUST additionally undergo cross-model independent code review (Codex reviewing AGY implementation) against the frozen specification.

### IV. Immutable Trusted Gates & Ephemeral Execution
CI policy gates (`.github/workflows/*`), repository governance (`.github/CODEOWNERS`, `.github/rulesets/*`), and frozen audit suites (`tests/audit/*`) are owned exclusively by the human administrator on `main`. Candidate PR code MUST execute only on ephemeral GitHub-hosted `ubuntu-latest` runners with zero secrets and scrubbed environment variables — never on persistent production or auxiliary Ubuntu hosts.

### V. Separation of Duties & Raw Commit-Bound Evidence
Developer, Reviewer, and Publisher credentials MUST NOT be simultaneously exposed to a single agent. Every independent Codex review conclusion MUST bind the exact 40-character candidate Commit SHA and Git Tree SHA, and MUST preserve the verbatim uncompressed review output and counterexamples without local-model summarization.

## Security Constraints (OVE 4.1 Slim)

1. Git `Author` / `Committer` metadata is untrusted and MUST NEVER be used as an authorization identity.
2. `CODEOWNERS` is a pull-request merge review routing rule, NEVER file-level write access control.
3. Developer agents MUST NOT modify CI workflows, frozen specifications, or frozen audit tests.
4. Production or auxiliary Ubuntu hosts MUST NOT be exposed as self-hosted runners for untrusted PRs.
5. Developer, Reviewer, and Publisher credentials MUST remain strictly separated.
6. All review verdicts MUST bind a specific candidate Commit SHA; stale reviews MUST be rejected on new pushes.
7. Trusted CI policy MUST execute from `main` (`pull_request_target` metadata gate + baseline integrity check), never delegating pass/fail policy to candidate code.
8. Passing tests MUST NOT be equated with full specification correctness.
9. Raw review transcripts and counterexamples MUST NOT be replaced by local-model compressed summaries.

## Governance

Amendments to this Constitution, `specs/001-auto-parts-quote/spec.md`, `tests/audit/*`, or `.github/*` require direct human administrator action outside the developer agent token scope. Final pull request merge MUST be performed manually by a human operator after verifying CI checks and raw Codex review evidence.

**Version**: 1.0.0 | **Ratified**: 2026-12-11 | **Last Amended**: 2026-12-11
