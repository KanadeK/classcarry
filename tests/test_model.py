from __future__ import annotations

import pytest

from classcarry.model import InputError, Location, parse_schedule


def minimal_input() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "Tiny week",
        "bag": {"empty_weight_g": 300, "max_total_weight_g": 1500},
        "items": [
            {
                "id": "math",
                "label": "Math book",
                "weight_g": 600,
                "initial_location": "home",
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
                "homework": ["math"],
            }
        ],
    }


def test_parse_valid_schedule() -> None:
    schedule = parse_schedule(minimal_input())

    assert schedule.name == "Tiny week"
    assert schedule.bag.max_total_weight_g == 1500
    assert schedule.items[0].initial_location is Location.HOME
    assert schedule.days[0].periods[0].requires == ("math",)


def test_unknown_item_reference_reports_json_path() -> None:
    data = minimal_input()
    days = data["days"]
    assert isinstance(days, list)
    day = days[0]
    assert isinstance(day, dict)
    periods = day["periods"]
    assert isinstance(periods, list)
    period = periods[0]
    assert isinstance(period, dict)
    period["requires"] = ["science"]

    with pytest.raises(InputError, match=r"days\[0\]\.periods\[0\]\.requires\[0\].*science"):
        parse_schedule(data)


def test_unknown_field_is_rejected_instead_of_ignored() -> None:
    data = minimal_input()
    items = data["items"]
    assert isinstance(items, list)
    item = items[0]
    assert isinstance(item, dict)
    item["wieght_g"] = 600

    with pytest.raises(InputError, match=r"items\[0\].*unknown field.*wieght_g"):
        parse_schedule(data)


@pytest.mark.parametrize("value", [True, -1, 2.5, "600"])
def test_weight_requires_non_negative_integer(value: object) -> None:
    data = minimal_input()
    items = data["items"]
    assert isinstance(items, list)
    item = items[0]
    assert isinstance(item, dict)
    item["weight_g"] = value

    with pytest.raises(InputError, match=r"items\[0\]\.weight_g"):
        parse_schedule(data)
