from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path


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


def run_cli(*arguments: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "classcarry", *(str(argument) for argument in arguments)],
        check=False,
        capture_output=True,
        text=True,
    )


def test_validate_and_version_commands(tmp_path: Path) -> None:
    source = tmp_path / "week.json"
    write_input(source, valid_data())

    validated = run_cli("validate", source)
    version = run_cli("--version")

    assert validated.returncode == 0
    assert "VALID: CLI week" in validated.stdout
    assert version.returncode == 0
    assert version.stdout.strip() == "classcarry 0.1.0"


def test_validate_json_format_and_invalid_json(tmp_path: Path) -> None:
    source = tmp_path / "week.json"
    write_input(source, valid_data())

    valid = run_cli("validate", source, "--format", "json")
    source.write_text("{broken", encoding="utf-8")
    invalid = run_cli("validate", source)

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


def test_plan_writes_exact_artifact_contract(tmp_path: Path) -> None:
    source = tmp_path / "week.json"
    output = tmp_path / "out"
    write_input(source, valid_data())

    completed = run_cli("plan", source, "--output-dir", output)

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


def test_report_escapes_html_and_neutralizes_spreadsheet_cells(tmp_path: Path) -> None:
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

    completed = run_cli("plan", source, "--output-dir", output)

    assert completed.returncode == 0, completed.stderr
    html = (output / "report.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    with (output / "transfers.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["day"] == "'=Monday"


def test_infeasible_and_incomplete_plans_write_nothing(tmp_path: Path) -> None:
    data = valid_data()
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 900}
    source = tmp_path / "week.json"
    infeasible_output = tmp_path / "infeasible"
    incomplete_output = tmp_path / "incomplete"
    write_input(source, data)

    infeasible = run_cli("plan", source, "--output-dir", infeasible_output)
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 1300}
    write_input(source, data)
    incomplete = run_cli("plan", source, "--output-dir", incomplete_output, "--max-states", 1)

    assert infeasible.returncode == 1
    assert "INFEASIBLE [required_set_over_limit]" in infeasible.stderr
    assert not infeasible_output.exists()
    assert incomplete.returncode == 3
    assert "INCOMPLETE [search_limit]" in incomplete.stderr
    assert not incomplete_output.exists()


def test_existing_output_directory_is_not_overwritten(tmp_path: Path) -> None:
    source = tmp_path / "week.json"
    output = tmp_path / "out"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("owner data", encoding="utf-8")
    write_input(source, valid_data())

    completed = run_cli("plan", source, "--output-dir", output)

    assert completed.returncode == 2
    assert "already exists" in completed.stderr
    assert marker.read_text(encoding="utf-8") == "owner data"
    assert {path.name for path in output.iterdir()} == {"keep.txt"}
