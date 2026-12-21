# BinderShift

[![CI](https://github.com/KanadeK/bindershift/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/bindershift/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/KanadeK/bindershift)](https://github.com/KanadeK/bindershift/releases/latest)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/KanadeK/bindershift?style=flat)](https://github.com/KanadeK/bindershift/stargazers)

**Keep your card order. Move fewer cards.**

BinderShift is an offline command-line planner for physical trading-card
binders. It spaces a fresh collection deliberately, then uses an exact dynamic
program to update that layout while keeping as many already-owned cards in
their current pockets as possible.

It produces a printable HTML pocket map, stable JSON, and a CSV remove → stage
→ place checklist. No account, catalog API, card images, or network connection
is required.

HTML text is escaped and checklist cells are neutralized against spreadsheet
formula execution; exact source values remain available in `layout.json`.

![BinderShift example layout](docs/assets/bindershift-preview.svg)

## See the real outputs

The committed [Celestial Field Archive example](examples/README.md) grows from
17 to 21 entries across three sections. BinderShift inserts four cards, removes
one retired card, and relocates only five existing cards.

- [Updated printable pocket map](examples/demo-update/report.html)
- [Physical move checklist](examples/demo-update/moves.csv)
- [Machine-readable layout](examples/demo-update/layout.json)

## Quick start

Requires Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/KanadeK/bindershift.git
cd bindershift
uv sync

uv run bindershift plan examples/collection-before.csv `
  --config examples/binder.toml `
  --out build/demo-before

uv run bindershift migrate examples/collection-updated.csv `
  --config examples/binder.toml `
  --from-layout build/demo-before/layout.json `
  --out build/demo-update
```

macOS and Linux shells use `\` instead of PowerShell's backtick for multiline
commands. Every result is self-contained; open `report.html` directly.

To install the GitHub Release wheel instead of cloning:

```text
python -m pip install https://github.com/KanadeK/bindershift/releases/download/v0.1.0/bindershift-0.1.0-py3-none-any.whl
bindershift --help
```

## Collection input

BinderShift reads one row per desired entry. Missing cards stay visible as
placeholders without being counted as physical moves.

```csv
id,title,section,rank,status
dawn-001,Aurora Seed,Dawn Cycle,10,owned
dawn-002,First Horizon,Dawn Cycle,20,owned
dawn-003,Sunward Courier,Dawn Cycle,30,missing
```

- `id` is a stable, unique identifier you choose.
- `rank` is a unique positive integer defining total order.
- `status` is exactly `owned` or `missing`.
- each section must be one contiguous run after rank sorting.

Binder geometry and reserve space live in a short TOML file:

```toml
schema_version = 1
title = "Celestial Field Archive"

[binder]
rows = 3
columns = 3
pages = 4

[policy]
reserve_after_section = 2
```

## What “minimum moves” means

Within each documented section block, `migrate` compares valid ordered pocket
assignments lexicographically:

1. fewest existing owned cards changing pockets;
2. shortest total relocation distance;
3. closest result to the balanced fresh layout.

This is an exact result under those rules, not a greedy suggestion. The move
checklist uses a staging tray, so the claim is minimum relocated cards—not
minimum hand touches. See [the algorithm note](docs/algorithm.md) and
[decision record](docs/decisions/0001-exact-minimum-relocation.md).

## Failure behavior and repair

Input failures exit with status `2`, write an `error:` message to stderr, and
leave no partial result directory.

| Message begins with | Repair |
|---|---|
| `layout needs ... pockets` | Increase rows, columns, or pages; or reduce `reserve_after_section`. |
| `output path already exists` | Choose a new `--out` path or move the old result somewhere safe. Nothing is overwritten. |
| `prior layout geometry` | Use the prior layout's geometry, or start again with `plan`. |
| `collection ...` | Fix the named CSV header, row, rank, section, or status and rerun. |
| `invalid TOML` / `invalid JSON` | Correct the named input file; the failing parse never writes outputs. |

Full boundary rules and acceptance criteria are in
[`docs/spec.md`](docs/spec.md).

## Development and verification

```powershell
uv sync --group dev
uv run python scripts/verify.py
```

The verification command checks formatting, lint, strict typing, 95% minimum
branch coverage, deterministic committed examples, wheel and source builds,
fresh-wheel installation, CLI help, and a packaged end-to-end plan.

CI repeats this on Linux/Python 3.11 and Windows/current Python. See
[`CONTRIBUTING.md`](CONTRIBUTING.md) and [`docs/releasing.md`](docs/releasing.md).

## Scope

BinderShift deliberately does not fetch prices, scrape card art, scan cards,
host accounts, synchronize collections, or encode rules for a particular game.
Those features would weaken the generic, reproducible physical-layout problem
this project solves.

The exact solver is bounded to 2,000 pockets. Runtime is dependency-free.

## Research and license

The [idea validation record](docs/idea-validation.md) lists adjacent projects,
rejected concepts, search limitations, and the differentiation claim.

BinderShift is available under the [MITNC-1.0](LICENSE).
