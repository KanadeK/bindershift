import csv
import io
import json
from dataclasses import asdict
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from bindershift.io import InputError
from bindershift.models import LayoutPlan, Move, Placement


def layout_document(plan: LayoutPlan) -> dict[str, Any]:
    pockets: list[dict[str, Any]] = []
    for placement in plan.placements:
        pocket: dict[str, Any] = {"slot": placement.slot, "kind": placement.kind}
        if placement.card_id is not None:
            pocket["card"] = {
                "id": placement.card_id,
                "title": placement.title,
                "section": placement.section,
                "rank": placement.rank,
            }
        pockets.append(pocket)
    return {
        "schema_version": 1,
        "title": plan.config.title,
        "geometry": {
            "rows": plan.config.rows,
            "columns": plan.config.columns,
            "pages": plan.config.pages,
            "capacity": plan.config.capacity,
        },
        "metrics": asdict(plan.metrics),
        "pockets": pockets,
    }


def render_json(plan: LayoutPlan) -> str:
    return json.dumps(layout_document(plan), ensure_ascii=False, indent=2) + "\n"


def _spreadsheet_safe(value: str) -> str:
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{value}"
    return value


def render_moves_csv(plan: LayoutPlan) -> str:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["action", "card_id", "title", "from_pocket", "to_pocket"])
    for move in plan.moves:
        writer.writerow(
            [
                move.action,
                _spreadsheet_safe(move.card_id),
                _spreadsheet_safe(move.title),
                move.from_slot if move.from_slot is not None else "",
                move.to_slot if move.to_slot is not None else "",
            ]
        )
    return stream.getvalue()


def _pocket_html(placement: Placement) -> str:
    if placement.card_id is not None:
        badge = "Owned" if placement.kind == "card" else "Missing"
        return (
            f'<article class="pocket {placement.kind}">'
            f'<span class="slot">#{placement.slot}</span>'
            f'<span class="badge">{badge}</span>'
            f"<strong>{escape(placement.title or '')}</strong>"
            f"<small>{escape(placement.section or '')} · {escape(placement.card_id)}</small>"
            "</article>"
        )
    label = "Reserved gap" if placement.kind == "reserved" else "Unused"
    return (
        f'<article class="pocket {placement.kind}">'
        f'<span class="slot">#{placement.slot}</span><strong>{label}</strong>'
        "</article>"
    )


def _move_row(move: Move) -> str:
    source = f"#{move.from_slot}" if move.from_slot is not None else "—"
    target = f"#{move.to_slot}" if move.to_slot is not None else "—"
    return (
        "<tr>"
        f"<td>{escape(move.action.title())}</td>"
        f"<td>{escape(move.title)}</td>"
        f"<td><code>{escape(move.card_id)}</code></td>"
        f"<td>{source}</td><td>{target}</td>"
        "</tr>"
    )


def render_html(plan: LayoutPlan) -> str:
    config = plan.config
    pockets_per_page = config.rows * config.columns
    pages: list[str] = []
    for page_index in range(config.pages):
        start = page_index * pockets_per_page
        page_pockets = plan.placements[start : start + pockets_per_page]
        cells = "".join(_pocket_html(placement) for placement in page_pockets)
        pages.append(
            f'<section class="page"><h2>Page {page_index + 1}</h2>'
            f'<div class="grid" style="--columns:{config.columns}">{cells}</div></section>'
        )

    metrics = plan.metrics
    move_rows = "".join(_move_row(move) for move in plan.moves)
    if not move_rows:
        move_rows = '<tr><td colspan="5">No physical moves required.</td></tr>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(config.title)} — BinderShift</title>
<style>
:root{{--ink:#1d2330;--muted:#687083;--paper:#f6f2e9;--card:#fff;--line:#c9c2b5;--accent:#6d49a8}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 system-ui,sans-serif}}
main{{max-width:1100px;margin:auto;padding:32px}}header{{border-bottom:3px solid var(--ink);padding-bottom:18px}}
h1{{margin:0;font-size:clamp(2rem,6vw,4.5rem);letter-spacing:-.05em}}.lede{{color:var(--muted);max-width:70ch}}
.metrics{{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0}}.metric{{background:var(--ink);color:#fff;padding:9px 13px;border-radius:999px}}
.page{{break-inside:avoid;margin:34px 0}}.page h2{{font-size:1rem;text-transform:uppercase;letter-spacing:.14em}}
.grid{{display:grid;grid-template-columns:repeat(var(--columns),minmax(0,1fr));gap:10px}}
.pocket{{position:relative;min-height:132px;padding:14px;border:2px solid var(--line);border-radius:14px;background:var(--card);display:flex;flex-direction:column;justify-content:center}}
.pocket.card{{border-color:var(--ink)}}.pocket.placeholder{{border-style:dashed;background:#fff8da}}.pocket.reserved{{background:#eee8f7;color:var(--accent)}}.pocket.empty{{background:transparent;color:var(--muted)}}
.slot{{position:absolute;top:8px;left:10px;color:var(--muted);font-size:.78rem}}.badge{{position:absolute;top:8px;right:10px;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em}}
.pocket strong{{font-size:1rem}}.pocket small{{color:var(--muted);margin-top:5px}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{padding:10px;border:1px solid var(--line);text-align:left}}th{{background:var(--ink);color:#fff}}
footer{{color:var(--muted);margin-top:30px}}@media(max-width:650px){{main{{padding:18px}}.pocket{{min-height:105px;padding:10px}}}}
@media print{{body{{background:#fff}}main{{max-width:none;padding:0}}.page{{break-after:page}}}}
</style>
</head>
<body><main>
<header><h1>{escape(config.title)}</h1><p class="lede">A deterministic pocket map generated offline by BinderShift.</p></header>
<div class="metrics">
<span class="metric">{metrics.relocations} relocated</span>
<span class="metric">{metrics.insertions} inserted</span>
<span class="metric">{metrics.removals} removed</span>
<span class="metric">{config.capacity} pockets</span>
</div>
{"".join(pages)}
<section><h2>Move checklist</h2><table><thead><tr><th>Action</th><th>Card</th><th>ID</th><th>From</th><th>To</th></tr></thead><tbody>{move_rows}</tbody></table></section>
<footer>Stage every card marked “Stage” before placing cards into their final pockets.</footer>
</main></body></html>
"""


def write_plan(plan: LayoutPlan, output: Path) -> None:
    if output.exists():
        raise InputError(f"output path already exists: {output}")
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temporary:
            directory = Path(temporary)
            (directory / "layout.json").write_text(render_json(plan), encoding="utf-8")
            (directory / "moves.csv").write_text(render_moves_csv(plan), encoding="utf-8")
            (directory / "report.html").write_text(render_html(plan), encoding="utf-8")
            directory.replace(output)
    except OSError as error:
        raise InputError(f"cannot write output {output}: {error.strerror or error}") from None
