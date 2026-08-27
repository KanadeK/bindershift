# BinderShift contributor context

## Product boundary

BinderShift is an offline Python CLI that lays out ordered card collections in
physical binder pockets and minimizes relocations when a collection changes.
It is not a collection database, price tracker, scanner, storefront, or hosted
service. Keep the runtime dependency-free and deterministic.

## Commands

```powershell
uv sync --group dev
uv run pytest
uv run python scripts/verify.py
```

## Engineering rules

- Write a failing test before changing planner behavior.
- Validate CSV, TOML, and prior-layout JSON at their input boundaries; let
  internal invariant failures surface.
- Do not add network access, catalog-specific fields, or speculative formats.
- Keep JSON and CSV output stable and deterministic. A schema change requires
  a version change, tests, and a decision record.
- Never overwrite a non-empty output directory.

