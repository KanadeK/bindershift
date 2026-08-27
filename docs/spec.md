# BinderShift v0.1 specification

## Problem

A collector has an ordered list of cards and a fixed binder geometry. Some
entries are owned cards and some are visible placeholders for missing cards.
The collector wants reserved pockets after each section. On an update, they
want a valid new layout that moves the fewest already-owned cards.

## Inputs

### Collection CSV

Required header: `id,title,section,rank,status`.

- `id`: unique non-empty stable identifier.
- `title`: display name.
- `section`: non-empty section label.
- `rank`: unique positive integer defining total desired order.
- `status`: exactly `owned` or `missing`.

After sorting by rank, each section must form one contiguous run. This keeps
section order explicit and prevents ambiguous layouts.

### Binder TOML

```toml
schema_version = 1
title = "Demo collection"

[binder]
rows = 3
columns = 3
pages = 4

[policy]
reserve_after_section = 2
```

Capacity is `rows × columns × pages`. All dimensions are positive. Capacity is
limited to 2,000 pockets so the exact dynamic program remains predictably fast.

### Prior layout JSON

Only a `layout.json` produced by BinderShift schema version 1 is accepted.
Geometry must match the current binder. Card IDs may be added or removed in the
new CSV.

## Commands

```text
bindershift plan CARDS --config CONFIG --out DIRECTORY
bindershift migrate CARDS --config CONFIG --from-layout LAYOUT --out DIRECTORY
```

The output directory must not already exist. Validation and planning complete
before any output is written.

## Layout rules

1. Cards and missing-card placeholders appear in ascending rank order.
2. Every item occupies exactly one pocket.
3. Each section owns a contiguous block containing its items followed by
   `reserve_after_section` reserved pockets. Unallocated binder capacity follows
   the final section.
4. `plan` balances items across each section block so gaps are useful rather
   than merely trailing.
5. `migrate` chooses item pockets inside the same valid blocks using an exact
   dynamic program. It minimizes, lexicographically:
   1. existing owned cards whose pocket number changes;
   2. total absolute pocket distance moved;
   3. total deviation from the balanced fresh-layout positions.
6. Missing placeholders have no physical relocation cost. Newly owned cards
   are insertions; cards removed from the CSV are removals.

Pocket numbers are one-based in all user-facing outputs.

## Outputs

- `layout.json`: stable schema version, input summary, geometry, metrics, and
  one entry for every occupied or reserved pocket.
- `moves.csv`: action, card ID, title, from pocket, and to pocket. Actions are
  `remove`, `stage`, and `place`. User text beginning with a spreadsheet formula
  marker is prefixed with an apostrophe in this CSV only; JSON retains the exact
  source value.
- `report.html`: self-contained printable page grid, summary, and checklist.

The move checklist deliberately uses a staging tray: remove retired cards,
stage relocating cards, then place staged and new cards. The optimization claim
is the number of existing cards that change pockets, not minimum hand touches.

## Errors

Malformed input, incompatible prior layouts, insufficient capacity, and a
non-empty output directory print a concise `error:` message to stderr and exit
with status 2. They do not produce partial output. Unexpected programmer errors
are not caught.

## Release acceptance

1. `uv run python scripts/verify.py` passes formatting, lint, strict typing,
   branch coverage at or above 95%, deterministic examples, package build, and
   wheel-install smoke tests.
2. The migration example is checked against an exhaustive small-instance
   oracle and reports the expected relocation count.
3. Capacity and malformed-input tests prove status 2 and no partial output.
4. GitHub CI passes on Linux and Windows for the supported version floor and a
   current Python.
5. An annotated `v0.1.0` tag and GitHub Release contain wheel, source archive,
   example report, and example move list.
6. A fresh environment installs the released wheel and executes both the help
   command and example plan.
