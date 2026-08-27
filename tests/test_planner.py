from itertools import combinations

import pytest

from bindershift.io import InputError
from bindershift.models import BinderConfig, Card, CardStatus, LayoutPlan, PriorItem, PriorLayout
from bindershift.planner import balanced_positions, plan_fresh, plan_migration


def config(*, pages: int, reserve: int) -> BinderConfig:
    return BinderConfig(
        title="Test binder",
        rows=1,
        columns=1,
        pages=pages,
        reserve_after_section=reserve,
    )


def card(card_id: str, rank: int, *, section: str = "Set", status: CardStatus = "owned") -> Card:
    return Card(id=card_id, title=card_id.upper(), section=section, rank=rank, status=status)


def slots_by_id(plan: LayoutPlan) -> dict[str, int]:
    placements = plan.placements
    return {
        placement.card_id: placement.slot
        for placement in placements
        if placement.card_id is not None
    }


def test_balanced_positions_are_stable() -> None:
    assert balanced_positions(item_count=0, block_size=3) == ()
    assert balanced_positions(item_count=2, block_size=4) == (2, 3)
    assert balanced_positions(item_count=3, block_size=5) == (2, 3, 5)
    assert balanced_positions(item_count=4, block_size=4) == (1, 2, 3, 4)


def test_fresh_plan_balances_sections_and_classifies_pockets() -> None:
    cards = (
        card("a", 1, section="First"),
        card("b", 2, section="First", status="missing"),
        card("c", 3, section="Second"),
    )

    plan = plan_fresh(cards, config(pages=9, reserve=2))

    assert slots_by_id(plan) == {"a": 2, "b": 3, "c": 6}
    assert [placement.kind for placement in plan.placements] == [
        "reserved",
        "card",
        "placeholder",
        "reserved",
        "reserved",
        "card",
        "reserved",
        "empty",
        "empty",
    ]
    assert plan.metrics.insertions == 2
    assert plan.metrics.relocations == 0
    assert [move.action for move in plan.moves] == ["place", "place"]


def test_insufficient_capacity_is_rejected() -> None:
    cards = (card("a", 1), card("b", 2))

    with pytest.raises(InputError, match="needs 3 pockets"):
        plan_fresh(cards, config(pages=2, reserve=1))


def test_migration_can_insert_without_moving_existing_cards() -> None:
    cards = (card("a", 1), card("x", 2), card("b", 3), card("c", 4))
    prior = PriorLayout(
        rows=1,
        columns=1,
        pages=6,
        items=(
            PriorItem(id="a", title="A", status="owned", slot=1),
            PriorItem(id="b", title="B", status="owned", slot=3),
            PriorItem(id="c", title="C", status="owned", slot=5),
        ),
    )

    plan = plan_migration(cards, config(pages=6, reserve=2), prior)

    assert slots_by_id(plan) == {"a": 1, "x": 2, "b": 3, "c": 5}
    assert plan.metrics.relocations == 0
    assert plan.metrics.insertions == 1
    assert [(move.action, move.card_id, move.to_slot) for move in plan.moves] == [("place", "x", 2)]


def test_migration_cost_matches_exhaustive_oracle() -> None:
    cards = (card("a", 1), card("b", 2), card("c", 3), card("d", 4))
    prior = PriorLayout(
        rows=1,
        columns=1,
        pages=7,
        items=(
            PriorItem(id="a", title="A", status="owned", slot=1),
            PriorItem(id="b", title="B", status="owned", slot=4),
            PriorItem(id="c", title="C", status="owned", slot=5),
            PriorItem(id="d", title="D", status="owned", slot=7),
        ),
    )
    expected_balanced = balanced_positions(item_count=4, block_size=7)
    old = {item.id: item.slot for item in prior.items}

    oracle = min(
        (
            sum(slot != old[item.id] for item, slot in zip(cards, candidate, strict=True)),
            sum(abs(slot - old[item.id]) for item, slot in zip(cards, candidate, strict=True)),
            sum(
                abs(slot - ideal) for slot, ideal in zip(candidate, expected_balanced, strict=True)
            ),
            candidate,
        )
        for candidate in combinations(range(1, 8), 4)
    )

    plan = plan_migration(cards, config(pages=7, reserve=3), prior)
    actual_positions = tuple(slots_by_id(plan)[item.id] for item in cards)

    assert (
        plan.metrics.relocations,
        plan.metrics.distance,
        plan.metrics.balance_deviation,
        actual_positions,
    ) == oracle


def test_migration_matches_exhaustive_oracle_across_small_binders() -> None:
    for item_count, block_size in ((2, 4), (3, 5), (4, 6)):
        cards = tuple(card(chr(97 + index), index + 1) for index in range(item_count))
        ideals = balanced_positions(item_count=item_count, block_size=block_size)
        for old_positions in combinations(range(1, block_size + 1), item_count):
            old = dict(zip((item.id for item in cards), old_positions, strict=True))
            prior = PriorLayout(
                rows=1,
                columns=1,
                pages=block_size,
                items=tuple(
                    PriorItem(id=item.id, title=item.title, status="owned", slot=old[item.id])
                    for item in cards
                ),
            )
            oracle = min(
                (
                    sum(slot != old[item.id] for item, slot in zip(cards, candidate, strict=True)),
                    sum(
                        abs(slot - old[item.id])
                        for item, slot in zip(cards, candidate, strict=True)
                    ),
                    sum(abs(slot - ideal) for slot, ideal in zip(candidate, ideals, strict=True)),
                    candidate,
                )
                for candidate in combinations(range(1, block_size + 1), item_count)
            )

            plan = plan_migration(
                cards,
                config(pages=block_size, reserve=block_size - item_count),
                prior,
            )
            positions = tuple(slots_by_id(plan)[item.id] for item in cards)
            assert (
                plan.metrics.relocations,
                plan.metrics.distance,
                plan.metrics.balance_deviation,
                positions,
            ) == oracle


def test_migration_removes_retired_and_stages_moved_cards() -> None:
    cards = (card("a", 1), card("b", 2, status="missing"))
    prior = PriorLayout(
        rows=1,
        columns=1,
        pages=4,
        items=(
            PriorItem(id="retired", title="Retired", status="owned", slot=1),
            PriorItem(id="a", title="A", status="owned", slot=3),
            PriorItem(id="b", title="B", status="owned", slot=4),
        ),
    )

    plan = plan_migration(cards, config(pages=4, reserve=1), prior)

    assert plan.metrics.removals == 2
    assert plan.metrics.relocations == 1
    assert [(move.action, move.card_id) for move in plan.moves] == [
        ("remove", "retired"),
        ("remove", "b"),
        ("stage", "a"),
        ("place", "a"),
    ]


def test_prior_geometry_must_match() -> None:
    prior = PriorLayout(rows=1, columns=1, pages=5, items=())

    with pytest.raises(InputError, match="geometry"):
        plan_migration((card("a", 1),), config(pages=4, reserve=1), prior)
