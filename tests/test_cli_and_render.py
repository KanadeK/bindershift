import csv
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from bindershift import __version__
from bindershift.cli import run
from bindershift.io import InputError, load_prior_layout


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def write_config(path: Path, *, pages: int = 2, title: str = "Demo <Binder>") -> Path:
    return write(
        path,
        f"""
schema_version = 1
title = "{title}"

[binder]
rows = 2
columns = 2
pages = {pages}

[policy]
reserve_after_section = 1
""".strip(),
    )


def test_plan_cli_writes_round_trippable_outputs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "binder.toml")
    cards = write(
        tmp_path / "cards.csv",
        """id,title,section,rank,status
a,Alpha <script>,Opening,1,owned
b,Beta,Opening,2,missing
c,Charlie,Finale,3,owned
""",
    )
    output = tmp_path / "result"

    result = run(["plan", str(cards), "--config", str(config), "--out", str(output)])

    assert result == 0
    assert capsys.readouterr().out == f"planned 3 entries across 8 pockets -> {output}\n"
    assert sorted(path.name for path in output.iterdir()) == [
        "layout.json",
        "moves.csv",
        "report.html",
    ]

    document = json.loads((output / "layout.json").read_text(encoding="utf-8"))
    assert document["schema_version"] == 1
    assert document["geometry"] == {"rows": 2, "columns": 2, "pages": 2, "capacity": 8}
    assert document["metrics"]["insertions"] == 2
    assert len(document["pockets"]) == 8

    prior = load_prior_layout(output / "layout.json")
    assert [(item.id, item.status) for item in prior.items] == [
        ("a", "owned"),
        ("b", "missing"),
        ("c", "owned"),
    ]

    html = (output / "report.html").read_text(encoding="utf-8")
    assert "Demo &lt;Binder&gt;" in html
    assert "Alpha &lt;script&gt;" in html
    assert "Alpha <script>" not in html
    assert "Page 1" in html and "Page 2" in html

    with (output / "moves.csv").open(encoding="utf-8", newline="") as stream:
        moves = list(csv.DictReader(stream))
    assert [(move["action"], move["card_id"]) for move in moves] == [
        ("place", "a"),
        ("place", "c"),
    ]


def test_csv_checklist_neutralizes_spreadsheet_formulas(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "binder.toml")
    cards = write(
        tmp_path / "cards.csv",
        "id,title,section,rank,status\n@card,=HYPERLINK(1),Set,1,owned\n",
    )
    output = tmp_path / "result"

    assert run(["plan", str(cards), "--config", str(config), "--out", str(output)]) == 0
    capsys.readouterr()

    with (output / "moves.csv").open(encoding="utf-8", newline="") as stream:
        move = next(csv.DictReader(stream))
    assert move["card_id"] == "'@card"
    assert move["title"] == "'=HYPERLINK(1)"
    document = json.loads((output / "layout.json").read_text(encoding="utf-8"))
    pocket = next(item for item in document["pockets"] if "card" in item)
    assert pocket["card"]["id"] == "@card"


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        run(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"bindershift {__version__}\n"


def test_migrate_cli_uses_prior_layout(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = write_config(tmp_path / "binder.toml", title="Migration")
    before_cards = write(
        tmp_path / "before.csv",
        """id,title,section,rank,status
a,Alpha,Set,1,owned
b,Beta,Set,2,owned
c,Charlie,Set,3,owned
""",
    )
    before = tmp_path / "before"
    assert run(["plan", str(before_cards), "--config", str(config), "--out", str(before)]) == 0
    capsys.readouterr()
    updated_cards = write(
        tmp_path / "updated.csv",
        """id,title,section,rank,status
a,Alpha,Set,1,owned
x,Extra,Set,2,owned
b,Beta,Set,3,owned
c,Charlie,Set,4,owned
""",
    )
    output = tmp_path / "updated"

    result = run(
        [
            "migrate",
            str(updated_cards),
            "--config",
            str(config),
            "--from-layout",
            str(before / "layout.json"),
            "--out",
            str(output),
        ]
    )

    assert result == 0
    document = json.loads((output / "layout.json").read_text(encoding="utf-8"))
    assert document["metrics"]["insertions"] == 1
    assert "relocated" in capsys.readouterr().out


def test_unchanged_migration_has_an_empty_checklist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "binder.toml", title="Stable")
    cards = write(
        tmp_path / "cards.csv",
        "id,title,section,rank,status\na,Alpha,Set,1,owned\n",
    )
    before = tmp_path / "before"
    assert run(["plan", str(cards), "--config", str(config), "--out", str(before)]) == 0
    capsys.readouterr()
    output = tmp_path / "after"
    assert (
        run(
            [
                "migrate",
                str(cards),
                "--config",
                str(config),
                "--from-layout",
                str(before / "layout.json"),
                "--out",
                str(output),
            ]
        )
        == 0
    )
    prior = load_prior_layout(output / "layout.json")
    assert prior.items[0].id == "a"
    assert "No physical moves required" in (output / "report.html").read_text(encoding="utf-8")


def test_failure_does_not_create_partial_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "tiny.toml", pages=1)
    cards = write(
        tmp_path / "cards.csv",
        """id,title,section,rank,status
a,Alpha,One,1,owned
b,Beta,Two,2,owned
c,Charlie,Three,3,owned
""",
    )
    output = tmp_path / "result"

    result = run(["plan", str(cards), "--config", str(config), "--out", str(output)])

    captured = capsys.readouterr()
    assert result == 2
    assert captured.out == ""
    assert captured.err.startswith("error: layout needs 6 pockets")
    assert not output.exists()


def test_existing_output_path_is_not_overwritten(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "binder.toml")
    cards = write(
        tmp_path / "cards.csv",
        "id,title,section,rank,status\na,Alpha,Set,1,owned\n",
    )
    output = tmp_path / "result"
    output.mkdir()
    marker = write(output / "keep.txt", "keep")

    result = run(["plan", str(cards), "--config", str(config), "--out", str(output)])

    assert result == 2
    assert "already exists" in capsys.readouterr().err
    assert marker.read_text(encoding="utf-8") == "keep"


def test_unwritable_output_boundary_becomes_a_user_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = write_config(tmp_path / "binder.toml")
    cards = write(
        tmp_path / "cards.csv",
        "id,title,section,rank,status\na,Alpha,Set,1,owned\n",
    )
    blocking_file = write(tmp_path / "not-a-directory", "block")
    output = blocking_file / "result"

    result = run(["plan", str(cards), "--config", str(config), "--out", str(output)])

    assert result == 2
    assert "cannot write output" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("not json", "invalid JSON"),
        ('{"schema_version": 2}', "schema_version"),
        (
            '{"schema_version":1,"title":"X","geometry":{},"metrics":{},"pockets":[]}',
            "geometry",
        ),
    ],
)
def test_reject_invalid_prior_layout(tmp_path: Path, text: str, message: str) -> None:
    path = write(tmp_path / "layout.json", text)

    with pytest.raises(InputError, match=message):
        load_prior_layout(path)


def test_reject_corrupt_prior_pockets(tmp_path: Path) -> None:
    base: dict[str, Any] = {
        "schema_version": 1,
        "title": "X",
        "geometry": {"rows": 1, "columns": 1, "pages": 2, "capacity": 2},
        "metrics": {},
        "pockets": [
            {
                "slot": 1,
                "kind": "card",
                "card": {"id": "a", "title": "A", "section": "S", "rank": 1},
            },
            {"slot": 2, "kind": "empty"},
        ],
    }
    cases: list[tuple[object, str]] = []
    root_list: object = []
    cases.append((root_list, "JSON object"))

    geometry_string = deepcopy(base)
    geometry_string["geometry"] = "bad"
    cases.append((geometry_string, "geometry must be an object"))

    wrong_capacity = deepcopy(base)
    wrong_capacity["geometry"]["capacity"] = 3
    cases.append((wrong_capacity, "capacity is inconsistent"))

    short_pockets = deepcopy(base)
    short_pockets["pockets"] = []
    cases.append((short_pockets, "exactly 2 entries"))

    non_object_pocket = deepcopy(base)
    non_object_pocket["pockets"][0] = "bad"
    cases.append((non_object_pocket, "pocket 1 must be an object"))

    wrong_slot = deepcopy(base)
    wrong_slot["pockets"][0]["slot"] = 2
    cases.append((wrong_slot, "sequence is invalid"))

    wrong_kind = deepcopy(base)
    wrong_kind["pockets"][0]["kind"] = "mystery"
    cases.append((wrong_kind, "invalid kind"))

    non_object_card = deepcopy(base)
    non_object_card["pockets"][0]["card"] = "bad"
    cases.append((non_object_card, "card must be an object"))

    empty_card_id = deepcopy(base)
    empty_card_id["pockets"][0]["card"]["id"] = ""
    cases.append((empty_card_id, "card id is invalid"))

    bad_rank = deepcopy(base)
    bad_rank["pockets"][0]["card"]["rank"] = 0
    cases.append((bad_rank, "card rank is invalid"))

    duplicate_id = deepcopy(base)
    duplicate_id["pockets"][1] = {
        "slot": 2,
        "kind": "placeholder",
        "card": {"id": "a", "title": "Again", "section": "S", "rank": 2},
    }
    cases.append((duplicate_id, "duplicate card id"))

    path = tmp_path / "layout.json"
    for document, message in cases:
        write(path, json.dumps(document))
        with pytest.raises(InputError, match=message):
            load_prior_layout(path)
