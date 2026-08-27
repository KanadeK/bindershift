# Delivery plan

## Phase 1 — Product contract

- Record differentiation research and rejected candidates.
- Freeze CSV, TOML, JSON, objective, outputs, and failure semantics.
- Initialize an isolated repository and packaging metadata.

Exit: the specification contains executable success criteria.

## Phase 2 — Core behavior, test first

- Add failing boundary and planner tests.
- Implement strict input loading and fresh layouts.
- Add exhaustive-oracle tests, then implement minimum-relocation migration.

Exit: all functional tests pass, including insufficient capacity and no-partial-
output behavior.

## Phase 3 — Complete product surface

- Render deterministic JSON, CSV, and self-contained HTML.
- Add realistic before/update example data and checked demo outputs.
- Finish CLI help and error guidance.

Exit: both commands run end to end on the examples.

## Phase 4 — Quality and distribution

- Add verification script, strict typing, lint, coverage, build, and installed-
  wheel smoke test.
- Add contributor, security, troubleshooting, and release documentation.
- Add cross-platform CI and tag-driven Release workflow.

Exit: one local command proves the release candidate.

## Phase 5 — Publication

- Create the public GitHub repository and push exact project history.
- Verify remote CI, annotated tag, Release, assets, contributor identity, and
  installation from the published artifact.
- Send the owner a Gmail delivery note with repository, Release, and acceptance
  commands.

Exit: every remote proof and the delivery email are confirmed.

