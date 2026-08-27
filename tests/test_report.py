from __future__ import annotations

import pytest

from classcarry.model import parse_schedule
from classcarry.report import render_csv, render_html
from classcarry.solver import solve


def test_no_transfer_report_and_non_feasible_guard() -> None:
    schedule = parse_schedule(
        {
            "schema_version": 1,
            "name": "Already packed",
            "bag": {"empty_weight_g": 300, "max_total_weight_g": 1200},
            "items": [
                {
                    "id": "math",
                    "label": "Math",
                    "weight_g": 600,
                    "initial_location": "bag",
                }
            ],
            "days": [
                {
                    "name": "Monday",
                    "periods": [
                        {
                            "name": "Math",
                            "requires": ["math"],
                            "locker_access_before": False,
                        }
                    ],
                    "after_school_locker_access": False,
                    "homework": [],
                }
            ],
        }
    )
    feasible = solve(schedule)
    impossible_data = {
        "schema_version": 1,
        "name": "Too heavy",
        "bag": {"empty_weight_g": 300, "max_total_weight_g": 500},
        "items": [{"id": "math", "label": "Math", "weight_g": 600, "initial_location": "home"}],
        "days": [
            {
                "name": "Monday",
                "periods": [{"name": "Math", "requires": ["math"], "locker_access_before": False}],
                "after_school_locker_access": False,
                "homework": [],
            }
        ],
    }
    impossible = solve(parse_schedule(impossible_data))

    assert "No transfers required." in render_html(schedule, feasible)
    with pytest.raises(ValueError, match="feasible plan"):
        render_csv(impossible)
