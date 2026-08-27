from __future__ import annotations

from copy import deepcopy

from classcarry.model import parse_schedule
from classcarry.solver import Verdict, solve


def schedule_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "Locker swap",
        "bag": {"empty_weight_g": 300, "max_total_weight_g": 1300},
        "items": [
            {"id": "math", "label": "Math", "weight_g": 900, "initial_location": "home"},
            {"id": "art", "label": "Art", "weight_g": 900, "initial_location": "locker"},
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


def test_exact_solver_uses_locker_swap_to_minimize_peak() -> None:
    result = solve(parse_schedule(schedule_data()))

    assert result.verdict is Verdict.FEASIBLE
    assert result.objective is not None
    assert result.objective.peak_total_weight_g == 1200
    math_step = next(step for step in result.steps if step.kind == "class" and step.event == "Math")
    art_step = next(step for step in result.steps if step.kind == "class" and step.event == "Art")
    assert math_step.bag_items == ("math",)
    assert art_step.bag_items == ("art",)
    assert any(
        transfer.item_id == "math"
        and transfer.from_location == "bag"
        and transfer.to_location == "locker"
        for transfer in result.transfers
    )


def test_locations_persist_across_days() -> None:
    data = schedule_data()
    data["name"] = "Two days"
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 1300}
    data["items"] = [
        {"id": "science", "label": "Science", "weight_g": 700, "initial_location": "locker"}
    ]
    data["days"] = [
        {
            "name": "Monday",
            "periods": [
                {
                    "name": "Science lab",
                    "requires": ["science"],
                    "locker_access_before": True,
                }
            ],
            "after_school_locker_access": False,
            "homework": [],
        },
        {
            "name": "Tuesday",
            "periods": [
                {
                    "name": "Science",
                    "requires": ["science"],
                    "locker_access_before": False,
                }
            ],
            "after_school_locker_access": False,
            "homework": ["science"],
        },
    ]

    result = solve(parse_schedule(data))

    assert result.verdict is Verdict.FEASIBLE
    tuesday = next(step for step in result.steps if step.day == "Tuesday" and step.kind == "class")
    assert tuesday.bag_items == ("science",)


def test_required_set_over_limit_is_proven_infeasible() -> None:
    data = schedule_data()
    data["bag"] = {"empty_weight_g": 300, "max_total_weight_g": 1000}
    data["items"] = [{"id": "atlas", "label": "Atlas", "weight_g": 800, "initial_location": "home"}]
    data["days"] = [
        {
            "name": "Monday",
            "periods": [
                {"name": "Geography", "requires": ["atlas"], "locker_access_before": False}
            ],
            "after_school_locker_access": False,
            "homework": [],
        }
    ]

    result = solve(parse_schedule(data))

    assert result.verdict is Verdict.INFEASIBLE
    assert result.objective is None
    assert result.diagnostics[0].code == "required_set_over_limit"
    assert result.diagnostics[0].item_ids == ("atlas",)


def test_item_stranded_in_locker_is_proven_infeasible() -> None:
    data = schedule_data()
    data["items"] = [
        {"id": "essay", "label": "Essay folder", "weight_g": 200, "initial_location": "locker"}
    ]
    data["days"] = [
        {
            "name": "Monday",
            "periods": [],
            "after_school_locker_access": False,
            "homework": ["essay"],
        }
    ]

    result = solve(parse_schedule(data))

    assert result.verdict is Verdict.INFEASIBLE
    assert result.diagnostics[0].code == "item_stranded"
    assert result.diagnostics[0].item_ids == ("essay",)


def test_search_limit_is_incomplete_not_infeasible() -> None:
    result = solve(parse_schedule(schedule_data()), max_states=1)

    assert result.verdict is Verdict.INCOMPLETE
    assert result.diagnostics[0].code == "search_limit"
    assert result.diagnostics[0].limit == 1


def test_solver_is_deterministic() -> None:
    schedule = parse_schedule(deepcopy(schedule_data()))

    assert solve(schedule) == solve(schedule)


def test_future_peak_does_not_hide_a_better_load_score() -> None:
    data = {
        "schema_version": 1,
        "name": "Choose the later locker delivery",
        "bag": {"empty_weight_g": 0, "max_total_weight_g": 30},
        "items": [
            {"id": "x", "label": "Future folder", "weight_g": 4, "initial_location": "home"},
            {"id": "h", "label": "Day two book", "weight_g": 6, "initial_location": "home"},
            {"id": "f", "label": "Heavy locker kit", "weight_g": 20, "initial_location": "locker"},
        ],
        "days": [
            {
                "name": "Monday",
                "periods": [
                    {"name": "One", "requires": [], "locker_access_before": False},
                    {"name": "Two", "requires": [], "locker_access_before": False},
                    {"name": "Three", "requires": [], "locker_access_before": False},
                ],
                "after_school_locker_access": True,
                "homework": [],
            },
            {
                "name": "Tuesday",
                "periods": [
                    {
                        "name": "Combined lab",
                        "requires": ["x", "h", "f"],
                        "locker_access_before": True,
                    }
                ],
                "after_school_locker_access": False,
                "homework": [],
            },
        ],
    }

    result = solve(parse_schedule(data))

    assert result.objective is not None
    assert result.objective.peak_total_weight_g == 30
    assert result.objective.carried_load_score_g_steps == 70
