# OVE 4.1 Slim MVP — Auto-Parts Quoting Engine (`ove-auto-parts-mvp`)

Standalone experimental repository validating cross-model independent development (AGY) and code review (Codex) governed by GitHub Rulesets, Spec Kit frozen specifications, and Hypothesis property-based falsification.

## Architecture & Governance Boundaries

- **Frozen Specification (`specs/001-auto-parts-quote/spec.md`)** & **Constitution (`.specify/memory/constitution.md`)**: Authored with GitHub Spec Kit (`v1.5.0`) and locked on `main`. Pull requests attempting to modify frozen specs fail `Trusted Policy Gate`.
- **Frozen Audit & Security Tests (`tests/audit/`)**: Immutable AST credential-isolation guard and Hypothesis (`v6.173.0`) property-based invariants locked on `main`.
- **Note on `.github/CODEOWNERS`**: `CODEOWNERS` is strictly a pull-request merge review requirement on `main`, **not** file-level write access control (OVE Security Constraint #2). Immutable path enforcement is provided by `.github/workflows/trusted-policy.yml` (`pull_request_target` running exclusively from `main`) and least-privilege Fine-Grained PAT scoping.
- **Ephemeral CI Isolation**: All workflows execute exclusively on GitHub-hosted ephemeral `ubuntu-latest` runners (`persist-credentials: false`, zero secrets, scrubbed `env -i` test runtime). Production or auxiliary Ubuntu hosts are never exposed to untrusted PR workflows.
- **Commit-Bound Raw Review (`Codex Review Evidence Gate`)**: Independent Codex review transcripts are verified verbatim (SHA-256 integrity, zero local-model compression) against the exact `pull_request.head.sha` and Git tree SHA. Pushing new commits automatically invalidates prior review evidence.
- **Human Final Merge**: Repository Ruleset (`bypass_actors: []`, `required_approving_review_count: 1`, `require_code_owner_review: true`, `dismiss_stale_reviews_on_push: true`, and status checks pinned to `GitHub Actions` `integration_id: 15368`) prevents automated agent self-merge.
