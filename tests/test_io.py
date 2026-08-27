from pathlib import Path

import pytest

from bindershift.io import InputError, load_cards, load_config


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_load_config_and_rank_sorted_cards(tmp_path: Path) -> None:
    config_path = write(
        tmp_path / "binder.toml",
        """
schema_version = 1
title = "  Field Notes  "

[binder]
rows = 3
columns = 3
pages = 4

[policy]
reserve_after_section = 2
""".strip(),
    )
    cards_path = write(
        tmp_path / "cards.csv",
        """id,title,section,rank,status
b,Beta,Second,3,missing
a,Alpha,First,1,owned
c,Charlie,First,02,owned
""",
    )

    config = load_config(config_path)
    cards = load_cards(cards_path)

    assert config.title == "Field Notes"
    assert config.capacity == 36
    assert config.reserve_after_section == 2
    assert [card.id for card in cards] == ["a", "c", "b"]
    assert cards[2].status == "missing"


@pytest.mark.parametrize(
    ("csv_text", "message"),
    [
        ("id,title,section,rank,status\n", "at least one"),
        (
            "id,title,section,rank,status\na,Alpha,A,1,owned\na,Beta,A,2,owned\n",
            "duplicate id",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,1,owned\nb,Beta,A,1,owned\n",
            "duplicate rank",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,nope,owned\n",
            "positive integer",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,1,wanted\n",
            "owned or missing",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,0,owned\n",
            "positive integer",
        ),
        (
            "id,title,section,rank,status\na,,A,1,owned\n",
            "title must not be empty",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,1,owned,extra\n",
            "wrong number of columns",
        ),
        (
            'id,title,section,rank,status\na,"Alpha,A,1,owned\n',
            "invalid CSV",
        ),
        (
            "id,title,section,rank,status\na,Alpha,A,1,owned\nb,Beta,B,2,owned\nc,Again,A,3,owned\n",
            "contiguous",
        ),
        (
            "id,title,section,rank\na,Alpha,A,1\n",
            "header",
        ),
    ],
)
def test_reject_invalid_collection(tmp_path: Path, csv_text: str, message: str) -> None:
    path = write(tmp_path / "cards.csv", csv_text)

    with pytest.raises(InputError, match=message):
        load_cards(path)


@pytest.mark.parametrize(
    ("toml_text", "message"),
    [
        (
            """
schema_version = 2
title = "X"
[binder]
rows = 3
columns = 3
pages = 1
[policy]
reserve_after_section = 0
""",
            "schema_version",
        ),
        (
            """
schema_version = 1
title = "X"
[binder]
rows = 0
columns = 3
pages = 1
[policy]
reserve_after_section = 0
""",
            "positive integer",
        ),
        (
            """
schema_version = 1
title = "X"
[binder]
rows = 10
columns = 10
pages = 21
[policy]
reserve_after_section = 0
""",
            "2,000",
        ),
        (
            """
schema_version = 1
title = "X"
surprise = true
[binder]
rows = 3
columns = 3
pages = 1
[policy]
reserve_after_section = 0
""",
            "unknown key",
        ),
        ("schema_version =", "invalid TOML"),
        (
            """
schema_version = 1
title = "  "
[binder]
rows = 3
columns = 3
pages = 1
[policy]
reserve_after_section = 0
""",
            "non-empty string",
        ),
        (
            """
schema_version = 1
title = "X"
binder = 3
[policy]
reserve_after_section = 0
""",
            "TOML table",
        ),
        (
            """
schema_version = 1
title = "X"
[binder]
rows = 3
columns = 3
pages = 1
[policy]
reserve_after_section = -1
""",
            "non-negative integer",
        ),
    ],
)
def test_reject_invalid_config(tmp_path: Path, toml_text: str, message: str) -> None:
    path = write(tmp_path / "binder.toml", toml_text.strip())

    with pytest.raises(InputError, match=message):
        load_config(path)


def test_missing_input_is_a_user_error(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="cannot read"):
        load_cards(tmp_path / "absent.csv")


def test_non_utf8_input_is_a_user_error(tmp_path: Path) -> None:
    path = tmp_path / "cards.csv"
    path.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(InputError, match="cannot decode"):
        load_cards(path)
