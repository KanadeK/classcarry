"""Serialize feasible ClassCarry plans to inspectable local artifacts."""

from __future__ import annotations

import csv
import html
import io
import json
from pathlib import Path

from classcarry.model import Schedule
from classcarry.solver import PlanResult, Verdict


def _require_feasible(result: PlanResult) -> None:
    if result.verdict is not Verdict.FEASIBLE or result.objective is None:
        raise ValueError("reports require a feasible plan")


def plan_payload(schedule: Schedule, result: PlanResult) -> dict[str, object]:
    """Return the stable JSON-compatible output payload."""

    _require_feasible(result)
    objective = result.objective
    assert objective is not None
    return {
        "schema_version": 1,
        "source": {"name": schedule.name},
        "verdict": result.verdict.value,
        "objective": {
            "peak_total_weight_g": objective.peak_total_weight_g,
            "carried_load_score_g_steps": objective.carried_load_score_g_steps,
            "transfers": objective.transfers,
        },
        "states_explored": result.states_explored,
        "steps": [
            {
                "day": step.day,
                "kind": step.kind,
                "event": step.event,
                "required_items": list(step.required_items),
                "bag_items": list(step.bag_items),
                "bag_total_weight_g": step.bag_total_weight_g,
            }
            for step in result.steps
        ],
        "transfers": [
            {
                "day": transfer.day,
                "event": transfer.event,
                "item_id": transfer.item_id,
                "from": transfer.from_location,
                "to": transfer.to_location,
            }
            for transfer in result.transfers
        ],
        "diagnostics": [],
    }


def render_json(schedule: Schedule, result: PlanResult) -> str:
    return json.dumps(plan_payload(schedule, result), indent=2, ensure_ascii=False) + "\n"


def _spreadsheet_safe(value: str) -> str:
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def render_csv(result: PlanResult) -> str:
    _require_feasible(result)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("day", "event", "item_id", "from_location", "to_location"))
    for transfer in result.transfers:
        writer.writerow(
            (
                _spreadsheet_safe(transfer.day),
                _spreadsheet_safe(transfer.event),
                _spreadsheet_safe(transfer.item_id),
                transfer.from_location,
                transfer.to_location,
            )
        )
    return stream.getvalue()


def render_html(schedule: Schedule, result: PlanResult) -> str:
    _require_feasible(result)
    objective = result.objective
    assert objective is not None

    step_rows = "".join(
        "<tr>"
        f"<td>{html.escape(step.day)}</td>"
        f"<td>{html.escape(step.event)}</td>"
        f"<td>{html.escape(', '.join(step.required_items) or '—')}</td>"
        f"<td>{html.escape(', '.join(step.bag_items) or 'empty')}</td>"
        f"<td>{step.bag_total_weight_g:,} g</td>"
        "</tr>"
        for step in result.steps
    )
    transfer_rows = "".join(
        "<tr>"
        f"<td>{html.escape(transfer.day)}</td>"
        f"<td>{html.escape(transfer.event)}</td>"
        f"<td><code>{html.escape(transfer.item_id)}</code></td>"
        f"<td>{html.escape(transfer.from_location)} → {html.escape(transfer.to_location)}</td>"
        "</tr>"
        for transfer in result.transfers
    )
    if not transfer_rows:
        transfer_rows = '<tr><td colspan="4">No transfers required.</td></tr>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; style-src 'unsafe-inline'">
  <title>ClassCarry — {html.escape(schedule.name)}</title>
  <style>
    :root {{ color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
    body {{ margin: 0; background: #f4f1e8; color: #1f2a24; }}
    main {{ width: min(1100px, calc(100% - 32px)); margin: 36px auto 72px; }}
    header {{ padding: 28px; background: #173f35; color: #fffdf6; border-radius: 18px; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(2rem, 5vw, 3.6rem); }}
    h2 {{ margin-top: 36px; }}
    .lede {{ margin: 0; color: #dcebe4; }}
    .metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 18px 0; }}
    .metric {{ background: #fff; border: 1px solid #d5d0c3; border-radius: 12px; padding: 16px; }}
    .metric strong {{ display: block; font-size: 1.5rem; }}
    .table-wrap {{ overflow-x: auto; background: #fff; border: 1px solid #d5d0c3;
                   border-radius: 12px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 11px 13px; text-align: left; border-bottom: 1px solid #ebe6da; }}
    th {{ background: #e7efe9; }}
    code {{ font-family: ui-monospace, monospace; }}
    footer {{ margin-top: 28px; color: #5d655f; }}
    @media (max-width: 700px) {{ .metrics {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>{html.escape(schedule.name)}</h1>
    <p class="lede">Exact offline school-bag plan · feasible</p>
  </header>
  <section class="metrics" aria-label="Plan objective">
    <div class="metric"><span>Peak total bag</span>
      <strong>{objective.peak_total_weight_g:,} g</strong></div>
    <div class="metric"><span>Load score</span>
      <strong>{objective.carried_load_score_g_steps:,}</strong></div>
    <div class="metric"><span>Transfers</span><strong>{objective.transfers}</strong></div>
  </section>
  <h2>Timeline</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Day</th><th>Event</th><th>Required</th>
      <th>Bag after event</th><th>Total</th></tr></thead>
    <tbody>{step_rows}</tbody>
  </table></div>
  <h2>Transfers</h2>
  <div class="table-wrap"><table>
    <thead><tr><th>Day</th><th>Event</th><th>Item</th><th>Move</th></tr></thead>
    <tbody>{transfer_rows}</tbody>
  </table></div>
  <footer>Generated locally by ClassCarry 0.1.0. The configured ceiling is user-supplied,
    not medical advice.</footer>
</main>
</body>
</html>
"""


def write_plan(directory: Path, schedule: Schedule, result: PlanResult) -> None:
    """Write the three-file report contract into an existing empty directory."""

    (directory / "plan.json").write_text(render_json(schedule, result), encoding="utf-8")
    (directory / "transfers.csv").write_text(render_csv(result), encoding="utf-8")
    (directory / "report.html").write_text(render_html(schedule, result), encoding="utf-8")
