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


def test_top_level_shape_version_and_required_fields_are_strict() -> None:
    with pytest.raises(InputError, match="expected an object"):
        parse_schedule([])

    missing = minimal_input()
    del missing["name"]
    with pytest.raises(InputError, match="missing field name"):
        parse_schedule(missing)

    wrong_version = minimal_input()
    wrong_version["schema_version"] = 2
    with pytest.raises(InputError, match="expected 1, got 2"):
        parse_schedule(wrong_version)


def test_item_ids_locations_and_duplicates_are_strict() -> None:
    invalid_id = minimal_input()
    invalid_id["items"] = [
        {"id": "Math Book", "label": "Math", "weight_g": 1, "initial_location": "home"}
    ]
    with pytest.raises(InputError, match="expected lowercase"):
        parse_schedule(invalid_id)

    invalid_location = minimal_input()
    invalid_location["items"] = [
        {"id": "math", "label": "Math", "weight_g": 1, "initial_location": "school"}
    ]
    with pytest.raises(InputError, match="expected home, locker, or bag"):
        parse_schedule(invalid_location)

    duplicate = minimal_input()
    items = duplicate["items"]
    assert isinstance(items, list)
    items.append(dict(items[0]))
    with pytest.raises(InputError, match="duplicate item id math"):
        parse_schedule(duplicate)


def test_arrays_booleans_and_homework_references_are_strict() -> None:
    wrong_items = minimal_input()
    wrong_items["items"] = "math"
    with pytest.raises(InputError, match="items: expected an array"):
        parse_schedule(wrong_items)

    wrong_boolean = minimal_input()
    days = wrong_boolean["days"]
    assert isinstance(days, list)
    day = days[0]
    assert isinstance(day, dict)
    day["after_school_locker_access"] = 0
    with pytest.raises(InputError, match="expected a boolean"):
        parse_schedule(wrong_boolean)

    unknown_homework = minimal_input()
    days = unknown_homework["days"]
    assert isinstance(days, list)
    day = days[0]
    assert isinstance(day, dict)
    day["homework"] = ["essay"]
    with pytest.raises(InputError, match=r"homework\[0\].*essay"):
        parse_schedule(unknown_homework)


def test_duplicate_requirement_is_rejected() -> None:
    data = minimal_input()
    days = data["days"]
    assert isinstance(days, list)
    day = days[0]
    assert isinstance(day, dict)
    periods = day["periods"]
    assert isinstance(periods, list)
    period = periods[0]
    assert isinstance(period, dict)
    period["requires"] = ["math", "math"]

    with pytest.raises(InputError, match="duplicate item id math"):
        parse_schedule(data)
