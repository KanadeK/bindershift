from pathlib import Path

import pytest

from bindershift.cli import run


def test_committed_examples_are_current(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = Path(__file__).parents[1]
    examples = root / "examples"
    before = tmp_path / "before"
    update = tmp_path / "update"

    assert (
        run(
            [
                "plan",
                str(examples / "collection-before.csv"),
                "--config",
                str(examples / "binder.toml"),
                "--out",
                str(before),
            ]
        )
        == 0
    )
    assert (
        run(
            [
                "migrate",
                str(examples / "collection-updated.csv"),
                "--config",
                str(examples / "binder.toml"),
                "--from-layout",
                str(before / "layout.json"),
                "--out",
                str(update),
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert "21 entries; 5 relocated, 4 inserted, 1 removed" in output

    for directory in ("demo-before", "demo-update"):
        generated = before if directory == "demo-before" else update
        for filename in ("layout.json", "moves.csv", "report.html"):
            assert (generated / filename).read_bytes() == (
                examples / directory / filename
            ).read_bytes()
