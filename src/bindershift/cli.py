import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bindershift import __version__
from bindershift.io import InputError, load_cards, load_config, load_prior_layout
from bindershift.planner import plan_fresh, plan_migration
from bindershift.render import write_plan


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bindershift",
        description="Plan ordered card binders with deliberate gaps and minimal relocations.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan = subparsers.add_parser("plan", help="create a balanced layout from scratch")
    plan.add_argument("cards", type=Path, help="collection CSV")
    plan.add_argument("--config", type=Path, required=True, help="binder TOML")
    plan.add_argument("--out", type=Path, required=True, help="new output directory")

    migrate = subparsers.add_parser("migrate", help="update a prior BinderShift layout")
    migrate.add_argument("cards", type=Path, help="updated collection CSV")
    migrate.add_argument("--config", type=Path, required=True, help="binder TOML")
    migrate.add_argument(
        "--from-layout", type=Path, required=True, help="prior BinderShift layout.json"
    )
    migrate.add_argument("--out", type=Path, required=True, help="new output directory")
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        config = load_config(args.config)
        cards = load_cards(args.cards)
        if args.command == "plan":
            result = plan_fresh(cards, config)
        else:
            prior = load_prior_layout(args.from_layout)
            result = plan_migration(cards, config, prior)
        write_plan(result, args.out)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.command == "plan":
        print(f"planned {len(cards)} entries across {config.capacity} pockets -> {args.out}")
    else:
        print(
            f"planned {len(cards)} entries; {result.metrics.relocations} relocated, "
            f"{result.metrics.insertions} inserted, {result.metrics.removals} removed -> {args.out}"
        )
    return 0


def main() -> int:
    return run()
