"""Validated, immutable input model for ClassCarry."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import cast

ITEM_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


class InputError(ValueError):
    """Raised when an input document violates schema v1."""


class Location(StrEnum):
    HOME = "home"
    LOCKER = "locker"
    BAG = "bag"


@dataclass(frozen=True, slots=True)
class Bag:
    empty_weight_g: int
    max_total_weight_g: int


@dataclass(frozen=True, slots=True)
class Item:
    id: str
    label: str
    weight_g: int
    initial_location: Location


@dataclass(frozen=True, slots=True)
class Period:
    name: str
    requires: tuple[str, ...]
    locker_access_before: bool


@dataclass(frozen=True, slots=True)
class Day:
    name: str
    periods: tuple[Period, ...]
    after_school_locker_access: bool
    homework: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Schedule:
    schema_version: int
    name: str
    bag: Bag
    items: tuple[Item, ...]
    days: tuple[Day, ...]


def _mapping(value: object, path: str) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise InputError(f"{path}: expected an object with string keys")
    return cast(dict[str, object], value)


def _array(value: object, path: str) -> list[object]:
    if not isinstance(value, list):
        raise InputError(f"{path}: expected an array")
    return cast(list[object], value)


def _fields(value: dict[str, object], path: str, expected: set[str]) -> None:
    missing = sorted(expected - value.keys())
    if missing:
        raise InputError(f"{path}: missing field {missing[0]}")
    unknown = sorted(value.keys() - expected)
    if unknown:
        raise InputError(f"{path}: unknown field {unknown[0]}")


def _string(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{path}: expected a non-empty string")
    return value


def _non_negative_integer(value: object, path: str) -> int:
    if type(value) is not int or value < 0:
        raise InputError(f"{path}: expected a non-negative integer")
    return value


def _boolean(value: object, path: str) -> bool:
    if type(value) is not bool:
        raise InputError(f"{path}: expected a boolean")
    return value


def _item_ids(value: object, path: str) -> tuple[str, ...]:
    values = _array(value, path)
    result: list[str] = []
    for index, item_id in enumerate(values):
        parsed = _string(item_id, f"{path}[{index}]")
        if parsed in result:
            raise InputError(f"{path}[{index}]: duplicate item id {parsed}")
        result.append(parsed)
    return tuple(result)


def _parse_bag(value: object) -> Bag:
    data = _mapping(value, "bag")
    _fields(data, "bag", {"empty_weight_g", "max_total_weight_g"})
    return Bag(
        empty_weight_g=_non_negative_integer(data["empty_weight_g"], "bag.empty_weight_g"),
        max_total_weight_g=_non_negative_integer(
            data["max_total_weight_g"], "bag.max_total_weight_g"
        ),
    )


def _parse_items(value: object) -> tuple[Item, ...]:
    values = _array(value, "items")
    if not values:
        raise InputError("items: expected at least one item")

    items: list[Item] = []
    seen: set[str] = set()
    expected = {"id", "label", "weight_g", "initial_location"}
    for index, value_item in enumerate(values):
        path = f"items[{index}]"
        data = _mapping(value_item, path)
        _fields(data, path, expected)
        item_id = _string(data["id"], f"{path}.id")
        if ITEM_ID.fullmatch(item_id) is None:
            raise InputError(f"{path}.id: expected lowercase letters, digits, '_' or '-'")
        if item_id in seen:
            raise InputError(f"{path}.id: duplicate item id {item_id}")
        location_text = _string(data["initial_location"], f"{path}.initial_location")
        try:
            location = Location(location_text)
        except ValueError:
            raise InputError(f"{path}.initial_location: expected home, locker, or bag") from None
        items.append(
            Item(
                id=item_id,
                label=_string(data["label"], f"{path}.label"),
                weight_g=_non_negative_integer(data["weight_g"], f"{path}.weight_g"),
                initial_location=location,
            )
        )
        seen.add(item_id)
    return tuple(items)


def _parse_period(value: object, day_index: int, period_index: int) -> Period:
    path = f"days[{day_index}].periods[{period_index}]"
    data = _mapping(value, path)
    _fields(data, path, {"name", "requires", "locker_access_before"})
    return Period(
        name=_string(data["name"], f"{path}.name"),
        requires=_item_ids(data["requires"], f"{path}.requires"),
        locker_access_before=_boolean(data["locker_access_before"], f"{path}.locker_access_before"),
    )


def _parse_days(value: object) -> tuple[Day, ...]:
    values = _array(value, "days")
    if not values:
        raise InputError("days: expected at least one day")

    days: list[Day] = []
    expected = {"name", "periods", "after_school_locker_access", "homework"}
    for day_index, value_day in enumerate(values):
        path = f"days[{day_index}]"
        data = _mapping(value_day, path)
        _fields(data, path, expected)
        period_values = _array(data["periods"], f"{path}.periods")
        periods = tuple(
            _parse_period(period, day_index, period_index)
            for period_index, period in enumerate(period_values)
        )
        days.append(
            Day(
                name=_string(data["name"], f"{path}.name"),
                periods=periods,
                after_school_locker_access=_boolean(
                    data["after_school_locker_access"],
                    f"{path}.after_school_locker_access",
                ),
                homework=_item_ids(data["homework"], f"{path}.homework"),
            )
        )
    return tuple(days)


def parse_schedule(value: object) -> Schedule:
    """Parse a schema-v1 JSON value or raise an actionable InputError."""

    data = _mapping(value, "$")
    _fields(data, "$", {"schema_version", "name", "bag", "items", "days"})
    schema_version = _non_negative_integer(data["schema_version"], "schema_version")
    if schema_version != 1:
        raise InputError(f"schema_version: expected 1, got {schema_version}")

    items = _parse_items(data["items"])
    days = _parse_days(data["days"])
    known_ids = {item.id for item in items}
    for day_index, day in enumerate(days):
        for period_index, period in enumerate(day.periods):
            for item_index, item_id in enumerate(period.requires):
                if item_id not in known_ids:
                    raise InputError(
                        f"days[{day_index}].periods[{period_index}].requires[{item_index}]: "
                        f"unknown item id {item_id}"
                    )
        for item_index, item_id in enumerate(day.homework):
            if item_id not in known_ids:
                raise InputError(
                    f"days[{day_index}].homework[{item_index}]: unknown item id {item_id}"
                )

    return Schedule(
        schema_version=schema_version,
        name=_string(data["name"], "name"),
        bag=_parse_bag(data["bag"]),
        items=items,
        days=days,
    )
