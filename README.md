# BinderShift

BinderShift is an offline command-line planner for physical trading-card
binders. It gives a sorted collection deliberate breathing room, then turns a
later collection update into a layout that keeps as many existing cards in
their current pockets as mathematically possible.

The tool produces a self-contained HTML pocket map, a machine-readable JSON
layout, and a CSV move checklist. It does not need an account, a card catalog,
or network access.

> Status: v0.1.0 is under implementation. The acceptance contract is fixed in
> [`docs/spec.md`](docs/spec.md); commands below become release gates rather
> than aspirational examples.

## Planned quick start

```powershell
uv sync --group dev
uv run bindershift plan examples/collection.csv --config examples/binder.toml --out build/first
uv run bindershift migrate examples/collection-updated.csv --config examples/binder.toml --from-layout examples/layout-before.json --out build/update
uv run python scripts/verify.py
```

## Why this exists

Most binder tools record what is in each pocket or provide manual drag-and-drop
layouts. BinderShift tackles the physical reorganization problem: preserve the
desired order and reserved space while minimizing existing-card relocations,
then make the result printable and auditable.

See [`docs/idea-validation.md`](docs/idea-validation.md) for the public-project
search and differentiation record.

## License

[MIT](LICENSE)

