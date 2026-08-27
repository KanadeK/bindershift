# ADR 0001: Exact minimum-relocation planning

- Status: accepted
- Date: 2026-08-27

## Context

The differentiating promise is that an updated binder layout keeps the largest
possible number of already-owned cards in place while preserving order and
section reserve space. A greedy gap-filling heuristic can make locally sensible
choices that force avoidable later moves.

## Decision

Use a dynamic program per section block. A state records how many sorted items
have been placed and the last pocket considered. Candidate costs are tuples of
`(relocations, distance, balance deviation)` and compare lexicographically.
Backpointers reconstruct the chosen pockets.

The binder is capped at 2,000 pockets. Runtime is dependency-free and uses
integer costs, making results deterministic on every platform.

## Consequences

- The minimum-relocation claim is exact under the documented fixed-block rules.
- Tests can compare the solver with exhaustive enumeration on small binders.
- The implementation is quadratic in a section's item/block sizes, which is
  acceptable under the explicit capacity boundary.
- Section block growth can shift later sections; cross-section interleaving is
  intentionally outside v0.1.

