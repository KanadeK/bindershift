from dataclasses import dataclass
from typing import Literal, TypeAlias

CardStatus: TypeAlias = Literal["owned", "missing"]
PocketKind: TypeAlias = Literal["card", "placeholder", "reserved", "empty"]
MoveAction: TypeAlias = Literal["remove", "stage", "place"]


@dataclass(frozen=True)
class Card:
    id: str
    title: str
    section: str
    rank: int
    status: CardStatus


@dataclass(frozen=True)
class BinderConfig:
    title: str
    rows: int
    columns: int
    pages: int
    reserve_after_section: int

    @property
    def capacity(self) -> int:
        return self.rows * self.columns * self.pages


@dataclass(frozen=True)
class PriorItem:
    id: str
    title: str
    status: CardStatus
    slot: int


@dataclass(frozen=True)
class PriorLayout:
    rows: int
    columns: int
    pages: int
    items: tuple[PriorItem, ...]


@dataclass(frozen=True)
class Placement:
    slot: int
    kind: PocketKind
    card_id: str | None = None
    title: str | None = None
    section: str | None = None
    rank: int | None = None


@dataclass(frozen=True)
class Move:
    action: MoveAction
    card_id: str
    title: str
    from_slot: int | None
    to_slot: int | None


@dataclass(frozen=True)
class Metrics:
    relocations: int
    distance: int
    balance_deviation: int
    insertions: int
    removals: int


@dataclass(frozen=True)
class LayoutPlan:
    config: BinderConfig
    placements: tuple[Placement, ...]
    moves: tuple[Move, ...]
    metrics: Metrics
