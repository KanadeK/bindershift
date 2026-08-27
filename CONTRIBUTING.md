# Contributing

Thanks for helping improve BinderShift.

## Before opening a change

- Use an issue to describe a user problem or reproducible defect.
- Keep proposals inside the product boundary: offline physical layout planning,
  deterministic outputs, and generic collection data.
- Do not add a hosted service, catalog integration, pricing, scraping, or
  game-specific semantics without a separately accepted design decision.

## Development

```powershell
git clone https://github.com/KanadeK/bindershift.git
cd bindershift
uv sync --group dev
uv run pytest
```

Planner behavior is test-driven. Add a failing test first, then make the
smallest implementation change that passes it. External CSV, TOML, JSON, and
filesystem inputs are validated at their boundaries; internal invariant errors
must not be hidden.

Before submitting:

```powershell
uv run python scripts/verify.py
```

Include the failure you reproduced, the command that now passes, and any output
schema impact in the pull request. Schema changes need tests, a version change,
and a decision record.
