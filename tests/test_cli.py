from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from classcarry.cli import main


@dataclass(frozen=True)
class CliResult:
    returncode: int
    stdout: str
    stderr: str


def valid_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "CLI week",
        "bag": {"empty_weight_g": 300, "max_total_weight_g": 1300},
        "items": [
            {"id": "math", "label": "Math", "weight_g": 700, "initial_location": "home"},
            {"id": "art", "label": "Art", "weight_g": 700, "initial_location": "locker"},
        ],
        "days": [
            {
                "name": "Monday",
                "periods": [
                    {"name": "Math", "requires": ["math"], "locker_access_before": False},
                    {"name": "Art", "requires": ["art"], "locker_access_before": True},
                ],
                "after_school_locker_access": True,
                "homework": [],
            }
        ],
    }


def write_input(path: Path, data: dict[str, object]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def run_cli(capsys: pytest.CaptureFixture[str], *arguments: object) -> CliResult:
    try:
        returncode = main([str(argument) for argument in arguments])
    except SystemExit as error:
        assert isinstance(error.code, int)
        returncode = error.code
    captured = capsys.readouterr()
    return CliResult(returncode, captured.out, captured.err)


def test_validate_and_version_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "week.json"
    write_input(source, valid_data())

    validated = run_cli(capsys, "validate", source)
    version = run_cli(capsys, "--version")

    assert validated.returncode == 0
    assert "VALID: CLI week" in validated.stdout
    assert version.returncode == 0
    assert version.stdout.strip() == "classcarry 0.1.0"


def test_validate_json_format_and_invalid_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "week.json"
    write_input(source, valid_data())

    valid = run_cli(capsys, "validate", source, "--format", "json")
    source.write_text("{broken", encoding="utf-8")
    invalid = run_cli(capsys, "validate", source)

    assert json.loads(valid.stdout) == {
        "status": "valid",
        "schema_version": 1,
        "name": "CLI week",
        "items": 2,
        "days": 1,
    }
    assert invalid.returncode == 2
    assert "INVALID:" in invalid.stderr
    assert "line 1" in invalid.stderr


def test_plan_writes_exact_artifact_contract(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "week.json"
    output = tmp_path / "out"
    write_input(source, valid_data())

    completed = run_cli(capsys, "plan", source, "--output-dir", output)

    assert completed.returncode == 0, completed.stderr
    assert {path.name for path in output.iterdir()} == {
        "plan.json",
        "transfers.csv",
        "report.html",
    }
    payload = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    assert payload["verdict"] == "feasible"
    assert payload["objective"]["peak_total_weight_g"] == 1000
    assert payload["steps"]
    assert payload["transfers"]


def test_report_escapes_html_and_neutralizes_spreadsheet_cells(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = valid_data()
    data["name"] = "<script>alert(1)</script>"
    days = data["days"]
    assert isinstance(days, list)
    day = days[0]
    assert isinstance(day, dict)
    day["name"] = "=Monday"
    source = tmp_path / "week.json"
    output = tmp_path / "out"
    write_input(source, data)

    completed = run_cli(capsys, "plan", source, "--output-dir", output)

    assert completed.returncode == 0, completed.stderr
    html = (output / "report.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    with (output / "transfers.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["day"] == "'=Monday"


def test_infeasible_and_incomplete_plans_write_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = valid_data()
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 900}
    source = tmp_path / "week.json"
    infeasible_output = tmp_path / "infeasible"
    incomplete_output = tmp_path / "incomplete"
    write_input(source, data)

    infeasible = run_cli(capsys, "plan", source, "--output-dir", infeasible_output)
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 1300}
    write_input(source, data)
    incomplete = run_cli(
        capsys, "plan", source, "--output-dir", incomplete_output, "--max-states", 1
    )

    assert infeasible.returncode == 1
    assert "INFEASIBLE [required_set_over_limit]" in infeasible.stderr
    assert not infeasible_output.exists()
    assert incomplete.returncode == 3
    assert "INCOMPLETE [search_limit]" in incomplete.stderr
    assert not incomplete_output.exists()


def test_existing_output_directory_is_not_overwritten(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "week.json"
    output = tmp_path / "out"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("owner data", encoding="utf-8")
    write_input(source, valid_data())

    completed = run_cli(capsys, "plan", source, "--output-dir", output)

    assert completed.returncode == 2
    assert "already exists" in completed.stderr
    assert marker.read_text(encoding="utf-8") == "owner data"
    assert {path.name for path in output.iterdir()} == {"keep.txt"}


def test_boundary_read_and_write_failures_return_exit_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = run_cli(capsys, "validate", tmp_path / "missing.json")
    invalid_utf8 = tmp_path / "invalid.json"
    invalid_utf8.write_bytes(b"\xff")
    encoded = run_cli(capsys, "validate", invalid_utf8, "--format", "json")

    source = tmp_path / "week.json"
    write_input(source, valid_data())
    parent_file = tmp_path / "not-a-directory"
    parent_file.write_text("data", encoding="utf-8")
    write_failed = run_cli(capsys, "plan", source, "--output-dir", parent_file / "output")

    assert missing.returncode == 2
    assert "cannot read file" in missing.stderr
    assert encoded.returncode == 2
    assert json.loads(encoded.stdout)["status"] == "invalid"
    assert write_failed.returncode == 2
    assert "cannot write output" in write_failed.stderr


def test_invalid_search_limit_is_a_command_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    completed = run_cli(
        capsys,
        "plan",
        "unused.json",
        "--output-dir",
        "unused",
        "--max-states",
        "0",
    )

    assert completed.returncode == 2
    assert "expected a positive integer" in completed.stderr
