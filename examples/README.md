# Celestial Field Archive example

This fixture models a 36-pocket, four-page collection with three ordered
sections and two reserved pockets after each section.

## Reproduce

From the repository root:

```powershell
uv run bindershift plan examples/collection-before.csv --config examples/binder.toml --out build/demo-before
uv run bindershift migrate examples/collection-updated.csv --config examples/binder.toml --from-layout build/demo-before/layout.json --out build/demo-update
```

The committed `demo-before` and `demo-update` directories are deterministic
reference outputs. The update has 21 entries and demonstrates every physical
action:

- 5 existing cards relocate;
- 4 cards are inserted, including one formerly missing placeholder;
- 1 retired card is removed;
- 8 total pockets of relocation distance are traveled.

Open `demo-update/report.html` to inspect or print the pocket map. Follow
`demo-update/moves.csv` in phase order: remove, stage, then place.

## If a command fails

- `error: layout needs ...`: increase binder geometry or reduce reserved
  pockets; no output directory was created.
- `error: output path already exists`: choose a new `--out` directory or move
  the old result somewhere safe. BinderShift never overwrites it.
- `error: prior layout geometry ...`: use the same rows, columns, and pages as
  the prior layout, or run `plan` for a fresh binder.
- CSV/TOML/JSON errors identify the offending boundary. Fix that input and run
  the same command again; BinderShift writes outputs only after validation and
  optimization succeed.

