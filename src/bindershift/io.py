import csv
import io
import json
import tomllib
from pathlib import Path
from typing import Any, NoReturn, cast

from bindershift.models import BinderConfig, Card, CardStatus, PriorItem, PriorLayout

COLLECTION_HEADER = ["id", "title", "section", "rank", "status"]
MAX_CAPACITY = 2_000


class InputError(ValueError):
    """An invalid user-provided input or output boundary."""


def _fail(message: str) -> NoReturn:
    raise InputError(message)


def _read_text(path: Path, *, encoding: str) -> str:
    try:
        return path.read_text(encoding=encoding)
    except OSError as error:
        raise InputError(f"cannot read {path}: {error.strerror or error}") from None
    except UnicodeError as error:
        raise InputError(f"cannot decode {path} as {encoding}: {error}") from None


def _check_keys(table: dict[str, Any], allowed: set[str], context: str) -> None:
    unknown = set(table) - allowed
    if unknown:
        _fail(f"{context} has unknown key: {min(unknown)}")
    missing = allowed - set(table)
    if missing:
        _fail(f"{context} is missing key: {min(missing)}")


def _table(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data[key]
    if not isinstance(value, dict):
        _fail(f"{key} must be a TOML table")
    return cast(dict[str, Any], value)


def _positive_int(table: dict[str, Any], key: str, context: str) -> int:
    value = table[key]
    if type(value) is not int or value <= 0:
        _fail(f"{context}.{key} must be a positive integer")
    return value


def load_config(path: Path) -> BinderConfig:
    text = _read_text(path, encoding="utf-8")
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"invalid TOML in {path}: {error}") from None

    _check_keys(data, {"schema_version", "title", "binder", "policy"}, "config")
    if data["schema_version"] != 1 or type(data["schema_version"]) is not int:
        _fail("config schema_version must be 1")

    title = data["title"]
    if not isinstance(title, str) or not title.strip():
        _fail("config title must be a non-empty string")

    binder = _table(data, "binder")
    policy = _table(data, "policy")
    _check_keys(binder, {"rows", "columns", "pages"}, "binder")
    _check_keys(policy, {"reserve_after_section"}, "policy")

    rows = _positive_int(binder, "rows", "binder")
    columns = _positive_int(binder, "columns", "binder")
    pages = _positive_int(binder, "pages", "binder")
    reserve = policy["reserve_after_section"]
    if type(reserve) is not int or reserve < 0:
        _fail("policy.reserve_after_section must be a non-negative integer")

    config = BinderConfig(
        title=title.strip(),
        rows=rows,
        columns=columns,
        pages=pages,
        reserve_after_section=reserve,
    )
    if config.capacity > MAX_CAPACITY:
        _fail(f"binder capacity cannot exceed {MAX_CAPACITY:,} pockets")
    return config


def load_cards(path: Path) -> tuple[Card, ...]:
    text = _read_text(path, encoding="utf-8-sig")
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames != COLLECTION_HEADER:
            _fail(f"collection header must be exactly {','.join(COLLECTION_HEADER)}")

        cards: list[Card] = []
        ids: set[str] = set()
        ranks: set[int] = set()
        for line_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                _fail(f"collection row {line_number} has the wrong number of columns")
            values = {key: cast(str, value).strip() for key, value in row.items()}
            for key in ("id", "title", "section"):
                if not values[key]:
                    _fail(f"collection row {line_number} {key} must not be empty")
            try:
                rank = int(values["rank"])
            except ValueError:
                _fail(f"collection row {line_number} rank must be a positive integer")
            if rank <= 0:
                _fail(f"collection row {line_number} rank must be a positive integer")
            if values["status"] not in {"owned", "missing"}:
                _fail(f"collection row {line_number} status must be owned or missing")
            if values["id"] in ids:
                _fail(f"collection has duplicate id: {values['id']}")
            if rank in ranks:
                _fail(f"collection has duplicate rank: {rank}")
            ids.add(values["id"])
            ranks.add(rank)
            cards.append(
                Card(
                    id=values["id"],
                    title=values["title"],
                    section=values["section"],
                    rank=rank,
                    status=cast(CardStatus, values["status"]),
                )
            )
    except csv.Error as error:
        raise InputError(f"invalid CSV in {path}: {error}") from None

    if not cards:
        _fail("collection must contain at least one card")
    cards.sort(key=lambda item: item.rank)

    closed_sections: set[str] = set()
    current_section = cards[0].section
    for item in cards[1:]:
        if item.section == current_section:
            continue
        closed_sections.add(current_section)
        if item.section in closed_sections:
            _fail(f"collection section must be contiguous after rank sorting: {item.section}")
        current_section = item.section
    return tuple(cards)


def load_prior_layout(path: Path) -> PriorLayout:
    text = _read_text(path, encoding="utf-8")
    try:
        value = json.loads(text)
    except json.JSONDecodeError as error:
        raise InputError(f"invalid JSON in {path}: {error.msg}") from None
    if not isinstance(value, dict):
        _fail("prior layout must be a JSON object")
    data = cast(dict[str, Any], value)
    if data.get("schema_version") != 1 or type(data.get("schema_version")) is not int:
        _fail("prior layout schema_version must be 1")
    _check_keys(data, {"schema_version", "title", "geometry", "metrics", "pockets"}, "layout")

    geometry_value = data["geometry"]
    if not isinstance(geometry_value, dict):
        _fail("prior layout geometry must be an object")
    geometry = cast(dict[str, Any], geometry_value)
    _check_keys(geometry, {"rows", "columns", "pages", "capacity"}, "geometry")
    rows = _positive_int(geometry, "rows", "geometry")
    columns = _positive_int(geometry, "columns", "geometry")
    pages = _positive_int(geometry, "pages", "geometry")
    capacity = rows * columns * pages
    if geometry["capacity"] != capacity or type(geometry["capacity"]) is not int:
        _fail("prior layout geometry capacity is inconsistent")

    pockets_value = data["pockets"]
    if not isinstance(pockets_value, list) or len(pockets_value) != capacity:
        _fail(f"prior layout pockets must contain exactly {capacity} entries")

    items: list[PriorItem] = []
    ids: set[str] = set()
    for expected_slot, pocket_value in enumerate(pockets_value, start=1):
        if not isinstance(pocket_value, dict):
            _fail(f"prior layout pocket {expected_slot} must be an object")
        pocket = cast(dict[str, Any], pocket_value)
        if pocket.get("slot") != expected_slot or type(pocket.get("slot")) is not int:
            _fail(f"prior layout pocket sequence is invalid at slot {expected_slot}")
        kind = pocket.get("kind")
        if kind in {"reserved", "empty"}:
            _check_keys(pocket, {"slot", "kind"}, f"pocket {expected_slot}")
            continue
        if kind not in {"card", "placeholder"}:
            _fail(f"prior layout pocket {expected_slot} has invalid kind")
        _check_keys(pocket, {"slot", "kind", "card"}, f"pocket {expected_slot}")
        card_value = pocket["card"]
        if not isinstance(card_value, dict):
            _fail(f"prior layout pocket {expected_slot} card must be an object")
        card = cast(dict[str, Any], card_value)
        _check_keys(card, {"id", "title", "section", "rank"}, f"pocket {expected_slot} card")
        for key in ("id", "title", "section"):
            if not isinstance(card[key], str) or not card[key].strip():
                _fail(f"prior layout pocket {expected_slot} card {key} is invalid")
        if type(card["rank"]) is not int or card["rank"] <= 0:
            _fail(f"prior layout pocket {expected_slot} card rank is invalid")
        card_id = cast(str, card["id"]).strip()
        if card_id in ids:
            _fail(f"prior layout has duplicate card id: {card_id}")
        ids.add(card_id)
        items.append(
            PriorItem(
                id=card_id,
                title=cast(str, card["title"]).strip(),
                status="owned" if kind == "card" else "missing",
                slot=expected_slot,
            )
        )

    return PriorLayout(rows=rows, columns=columns, pages=pages, items=tuple(items))
