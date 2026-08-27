# Release procedure

## Local preflight

1. Update `pyproject.toml`, `src/bindershift/__init__.py`, `CHANGELOG.md`, and
   Release links to the same semantic version.
2. Run:

   ```powershell
   uv sync --group dev
   uv run python scripts/verify.py
   ```

3. Confirm `git status --short` is empty and CI is green on `main`.

## Publish

Create an annotated tag and push it:

```powershell
git tag -a v0.1.0 -m "BinderShift v0.1.0"
git push origin main
git push origin v0.1.0
```

The Release workflow rejects a lightweight tag or version mismatch, repeats the
full verification command, and publishes:

- the wheel;
- the source distribution;
- the updated example HTML report;
- the updated example CSV move checklist.

## Failure repair

- **CI fails:** open the failed step, reproduce its printed command locally,
  fix the cause, rerun `scripts/verify.py`, commit, and push. Never retag a
  different commit under the same published version.
- **Tag rejected as lightweight:** delete only the unpublished remote tag,
  create an annotated tag at the intended commit, and push it again.
- **Release creation fails after a valid tag:** rerun the failed workflow job.
  If GitHub created a draft or partial Release, inspect its assets before
  retrying; do not create a second version tag.
- **Published wheel smoke test fails:** keep the Release marked prerelease or
  remove only the bad assets, fix and publish a new patch version. Do not
  silently replace an asset users may already have downloaded.
