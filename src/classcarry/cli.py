"""Command-line interface and process exit-code boundary."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from classcarry import __version__
from classcarry.model import InputError, Schedule, parse_schedule
from classcarry.report import write_plan
from classcarry.solver import DEFAULT_MAX_STATES, Verdict, solve


def _positive_integer(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive integer") from None
    if parsed < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="classcarry",
        description="Compile school schedules and locker access into minimum-carry plans.",
    )
    parser.add_argument("--version", action="version", version=f"classcarry {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a schedule without planning")
    validate.add_argument("input", type=Path)
    validate.add_argument("--format", choices=("text", "json"), default="text")

    plan = commands.add_parser("plan", help="solve a schedule and write local reports")
    plan.add_argument("input", type=Path)
    plan.add_argument("--output-dir", type=Path, required=True)
    plan.add_argument(
        "--max-states",
        type=_positive_integer,
        default=DEFAULT_MAX_STATES,
        help="maximum active state-cost labels (default: %(default)s)",
    )
    return parser


def _load(path: Path) -> Schedule:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeError as error:
        raise InputError(f"{path}: expected UTF-8 text ({error})") from error
    except OSError as error:
        raise InputError(f"{path}: cannot read file ({error})") from error
    try:
        value: object = json.loads(text)
    except json.JSONDecodeError as error:
        raise InputError(
            f"{path}: invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}"
        ) from error
    return parse_schedule(value)


def _validate(path: Path, output_format: str) -> int:
    try:
        schedule = _load(path)
    except InputError as error:
        if output_format == "json":
            print(json.dumps({"status": "invalid", "error": str(error)}, ensure_ascii=False))
        else:
            print(f"INVALID: {error}", file=sys.stderr)
        return 2

    if output_format == "json":
        print(
            json.dumps(
                {
                    "status": "valid",
                    "schema_version": schedule.schema_version,
                    "name": schedule.name,
                    "items": len(schedule.items),
                    "days": len(schedule.days),
                },
                ensure_ascii=False,
            )
        )
    else:
        print(f"VALID: {schedule.name} ({len(schedule.items)} items, {len(schedule.days)} days)")
    return 0


def _plan(path: Path, output: Path, max_states: int) -> int:
    try:
        schedule = _load(path)
    except InputError as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 2

    result = solve(schedule, max_states=max_states)
    if result.verdict is Verdict.INFEASIBLE:
        diagnostic = result.diagnostics[0]
        print(f"INFEASIBLE [{diagnostic.code}]: {diagnostic.message}", file=sys.stderr)
        return 1
    if result.verdict is Verdict.INCOMPLETE:
        diagnostic = result.diagnostics[0]
        print(f"INCOMPLETE [{diagnostic.code}]: {diagnostic.message}", file=sys.stderr)
        return 3

    if output.exists():
        print(f"INVALID: output path already exists: {output}", file=sys.stderr)
        return 2

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(
            prefix=".classcarry-", dir=output.parent
        ) as temporary_name:
            temporary = Path(temporary_name)
            write_plan(temporary, schedule, result)
            temporary.replace(output)
    except OSError as error:
        print(f"INVALID: cannot write output {output} ({error})", file=sys.stderr)
        return 2

    objective = result.objective
    assert objective is not None
    print(
        f"FEASIBLE: peak {objective.peak_total_weight_g} g; "
        f"load score {objective.carried_load_score_g_steps}; "
        f"{objective.transfers} transfers; wrote {output}"
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run ClassCarry and return its documented process exit code."""

    arguments = _parser().parse_args(argv)
    command = cast(str, arguments.command)
    if command == "validate":
        return _validate(cast(Path, arguments.input), cast(str, arguments.format))
    return _plan(
        cast(Path, arguments.input),
        cast(Path, arguments.output_dir),
        cast(int, arguments.max_states),
    )
