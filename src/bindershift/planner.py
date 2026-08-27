from collections.abc import Sequence
from itertools import groupby
from operator import attrgetter
from typing import TypeAlias

from bindershift.io import InputError
from bindershift.models import (
    BinderConfig,
    Card,
    LayoutPlan,
    Metrics,
    Move,
    Placement,
    PriorItem,
    PriorLayout,
)

Cost: TypeAlias = tuple[int, int, int]


def balanced_positions(*, item_count: int, block_size: int) -> tuple[int, ...]:
    assert 0 <= item_count <= block_size
    if item_count == 0:
        return ()
    denominator = item_count + 1
    return tuple(
        ((index + 1) * (block_size + 1) + denominator // 2) // denominator
        for index in range(item_count)
    )


def _section_blocks(
    cards: tuple[Card, ...], config: BinderConfig
) -> tuple[tuple[tuple[Card, ...], int, int], ...]:
    blocks: list[tuple[tuple[Card, ...], int, int]] = []
    next_slot = 1
    for _, group in groupby(cards, key=attrgetter("section")):
        section_cards = tuple(group)
        block_size = len(section_cards) + config.reserve_after_section
        blocks.append((section_cards, next_slot, block_size))
        next_slot += block_size
    required = next_slot - 1
    if required > config.capacity:
        raise InputError(
            f"layout needs {required} pockets but binder capacity is {config.capacity}"
        )
    return tuple(blocks)


def _pocket_plan(
    cards: tuple[Card, ...],
    config: BinderConfig,
    slots: dict[str, int],
    reserved_slots: set[int],
    *,
    prior: PriorLayout | None,
    balance_deviation: int,
) -> LayoutPlan:
    cards_by_id = {item.id: item for item in cards}
    items_by_slot = {slots[item.id]: item for item in cards}
    placements: list[Placement] = []
    for slot in range(1, config.capacity + 1):
        item = items_by_slot.get(slot)
        if item is not None:
            placements.append(
                Placement(
                    slot=slot,
                    kind="card" if item.status == "owned" else "placeholder",
                    card_id=item.id,
                    title=item.title,
                    section=item.section,
                    rank=item.rank,
                )
            )
        elif slot in reserved_slots:
            placements.append(Placement(slot=slot, kind="reserved"))
        else:
            placements.append(Placement(slot=slot, kind="empty"))

    old_owned: dict[str, PriorItem] = {}
    if prior is not None:
        old_owned = {item.id: item for item in prior.items if item.status == "owned"}
    new_owned = {item.id: item for item in cards if item.status == "owned"}

    removed = sorted(
        (item for item in old_owned.values() if item.id not in new_owned),
        key=attrgetter("slot"),
    )
    relocated = sorted(
        (
            item
            for item_id, item in old_owned.items()
            if item_id in new_owned and item.slot != slots[item_id]
        ),
        key=attrgetter("slot"),
    )
    inserted = sorted(
        (item for item_id, item in new_owned.items() if item_id not in old_owned),
        key=lambda item: slots[item.id],
    )

    moves: list[Move] = [Move("remove", item.id, item.title, item.slot, None) for item in removed]
    moves.extend(Move("stage", item.id, item.title, item.slot, None) for item in relocated)
    placed = [cards_by_id[item.id] for item in relocated] + inserted
    placed.sort(key=lambda item: slots[item.id])
    moves.extend(Move("place", item.id, item.title, None, slots[item.id]) for item in placed)

    distance = sum(abs(item.slot - slots[item.id]) for item in relocated)
    return LayoutPlan(
        config=config,
        placements=tuple(placements),
        moves=tuple(moves),
        metrics=Metrics(
            relocations=len(relocated),
            distance=distance,
            balance_deviation=balance_deviation,
            insertions=len(inserted),
            removals=len(removed),
        ),
    )


def plan_fresh(cards: Sequence[Card], config: BinderConfig) -> LayoutPlan:
    ordered_cards = tuple(cards)
    blocks = _section_blocks(ordered_cards, config)
    slots: dict[str, int] = {}
    reserved_slots: set[int] = set()
    for section_cards, start, block_size in blocks:
        positions = balanced_positions(item_count=len(section_cards), block_size=block_size)
        section_slots = {start + position - 1 for position in positions}
        reserved_slots.update(range(start, start + block_size))
        reserved_slots.difference_update(section_slots)
        slots.update(
            {
                item.id: start + position - 1
                for item, position in zip(section_cards, positions, strict=True)
            }
        )
    return _pocket_plan(
        ordered_cards,
        config,
        slots,
        reserved_slots,
        prior=None,
        balance_deviation=0,
    )


def _add_cost(left: Cost, right: Cost) -> Cost:
    return (left[0] + right[0], left[1] + right[1], left[2] + right[2])


def _optimize_block(
    cards: tuple[Card, ...],
    *,
    start: int,
    block_size: int,
    old_owned: dict[str, PriorItem],
) -> tuple[tuple[int, ...], Cost]:
    item_count = len(cards)
    ideals = tuple(
        start + relative - 1
        for relative in balanced_positions(item_count=item_count, block_size=block_size)
    )
    parents: list[list[int | None]] = [[None] * (block_size + 1) for _ in range(item_count)]
    previous: dict[int, Cost] = {}

    for item_index, (item, ideal) in enumerate(zip(cards, ideals, strict=True)):
        current: dict[int, Cost] = {}
        minimum_slot = item_index + 1
        maximum_slot = block_size - (item_count - item_index - 1)
        best_previous: tuple[Cost, int] | None = None
        for relative_slot in range(minimum_slot, maximum_slot + 1):
            if item_index > 0:
                predecessor = relative_slot - 1
                predecessor_cost = previous.get(predecessor)
                if predecessor_cost is not None:
                    candidate = (predecessor_cost, predecessor)
                    if best_previous is None or candidate < best_previous:
                        best_previous = candidate
                assert best_previous is not None

            slot = start + relative_slot - 1
            old = old_owned.get(item.id) if item.status == "owned" else None
            item_cost: Cost = (
                int(old is not None and old.slot != slot),
                abs(old.slot - slot) if old is not None else 0,
                abs(slot - ideal),
            )
            if item_index == 0:
                current[relative_slot] = item_cost
            else:
                assert best_previous is not None
                current[relative_slot] = _add_cost(best_previous[0], item_cost)
                parents[item_index][relative_slot] = best_previous[1]
        previous = current

    final_cost, relative_slot = min((cost, slot) for slot, cost in previous.items())
    selected = [relative_slot]
    for item_index in range(item_count - 1, 0, -1):
        backpointer = parents[item_index][relative_slot]
        if backpointer is None:
            raise AssertionError("optimizer backpointer is missing")
        selected.append(backpointer)
        relative_slot = backpointer
    selected.reverse()
    return tuple(start + slot - 1 for slot in selected), final_cost


def plan_migration(cards: Sequence[Card], config: BinderConfig, prior: PriorLayout) -> LayoutPlan:
    if (prior.rows, prior.columns, prior.pages) != (
        config.rows,
        config.columns,
        config.pages,
    ):
        raise InputError("prior layout geometry does not match the current binder")

    ordered_cards = tuple(cards)
    blocks = _section_blocks(ordered_cards, config)
    old_owned = {item.id: item for item in prior.items if item.status == "owned"}
    slots: dict[str, int] = {}
    reserved_slots: set[int] = set()
    total_cost: Cost = (0, 0, 0)
    for section_cards, start, block_size in blocks:
        positions, cost = _optimize_block(
            section_cards,
            start=start,
            block_size=block_size,
            old_owned=old_owned,
        )
        section_slots = set(positions)
        reserved_slots.update(range(start, start + block_size))
        reserved_slots.difference_update(section_slots)
        slots.update({item.id: slot for item, slot in zip(section_cards, positions, strict=True)})
        total_cost = _add_cost(total_cost, cost)

    return _pocket_plan(
        ordered_cards,
        config,
        slots,
        reserved_slots,
        prior=prior,
        balance_deviation=total_cost[2],
    )
