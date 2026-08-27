"""Deterministic exact planner for ClassCarry schedules."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from classcarry.model import Bag, Item, Location, Schedule

DEFAULT_MAX_STATES = 100_000
State = tuple[Location, ...]


class Verdict(StrEnum):
    FEASIBLE = "feasible"
    INFEASIBLE = "infeasible"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True, slots=True, order=True)
class Objective:
    peak_total_weight_g: int
    carried_load_score_g_steps: int
    transfers: int


@dataclass(frozen=True, slots=True)
class PlanStep:
    day: str
    kind: str
    event: str
    required_items: tuple[str, ...]
    bag_items: tuple[str, ...]
    bag_total_weight_g: int


@dataclass(frozen=True, slots=True)
class Transfer:
    day: str
    event: str
    item_id: str
    from_location: str
    to_location: str


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: str
    message: str
    day: str
    event: str
    item_ids: tuple[str, ...] = ()
    limit: int | None = None


@dataclass(frozen=True, slots=True)
class PlanResult:
    verdict: Verdict
    objective: Objective | None
    steps: tuple[PlanStep, ...]
    transfers: tuple[Transfer, ...]
    diagnostics: tuple[Diagnostic, ...]
    states_explored: int


@dataclass(frozen=True, slots=True)
class _Event:
    day: str
    kind: str
    event: str
    storage: Location | None = None
    required: tuple[int, ...] = ()
    allowed: frozenset[Location] = frozenset()
    counts_load: bool = False


@dataclass(frozen=True, slots=True)
class _Node:
    objective: Objective
    steps: tuple[PlanStep, ...]
    transfers: tuple[Transfer, ...]


def _dominates(left: Objective, right: Objective) -> bool:
    return (
        left.peak_total_weight_g <= right.peak_total_weight_g
        and left.carried_load_score_g_steps <= right.carried_load_score_g_steps
        and left.transfers <= right.transfers
    )


def _insert_nondominated(nodes: list[_Node], candidate: _Node) -> tuple[list[_Node], int, bool]:
    if any(_dominates(node.objective, candidate.objective) for node in nodes):
        return nodes, 0, False
    retained = [node for node in nodes if not _dominates(candidate.objective, node.objective)]
    delta = 1 - (len(nodes) - len(retained))
    retained.append(candidate)
    retained.sort(key=lambda node: node.objective)
    return retained, delta, True


def _bag_weight(state: State, items: tuple[Item, ...], bag: Bag) -> int:
    return bag.empty_weight_g + sum(
        item.weight_g
        for item, location in zip(items, state, strict=True)
        if location is Location.BAG
    )


def _bag_items(state: State, items: tuple[Item, ...]) -> tuple[str, ...]:
    return tuple(
        item.id for item, location in zip(items, state, strict=True) if location is Location.BAG
    )


def _timeline(schedule: Schedule) -> tuple[_Event, ...]:
    item_indexes = {item.id: index for index, item in enumerate(schedule.items)}
    events: list[_Event] = []
    for day in schedule.days:
        events.extend(
            (
                _Event(day.name, "home_access", "Morning home access", storage=Location.HOME),
                _Event(day.name, "carry", "Travel to school", counts_load=True),
            )
        )
        for period in day.periods:
            if period.locker_access_before:
                events.append(
                    _Event(
                        day.name,
                        "locker_access",
                        f"Locker before {period.name}",
                        storage=Location.LOCKER,
                    )
                )
            events.append(
                _Event(
                    day.name,
                    "class",
                    period.name,
                    required=tuple(item_indexes[item_id] for item_id in period.requires),
                    allowed=frozenset({Location.BAG}),
                    counts_load=True,
                )
            )
        if day.after_school_locker_access:
            events.append(
                _Event(
                    day.name,
                    "locker_access",
                    "After-school locker access",
                    storage=Location.LOCKER,
                )
            )
        events.extend(
            (
                _Event(day.name, "carry", "Travel home", counts_load=True),
                _Event(day.name, "home_access", "Arrival home", storage=Location.HOME),
                _Event(
                    day.name,
                    "homework",
                    "Homework",
                    required=tuple(item_indexes[item_id] for item_id in day.homework),
                    allowed=frozenset({Location.HOME, Location.BAG}),
                ),
            )
        )
    return tuple(events)


def _step(event: _Event, state: State, schedule: Schedule) -> PlanStep:
    return PlanStep(
        day=event.day,
        kind=event.kind,
        event=event.event,
        required_items=tuple(schedule.items[index].id for index in event.required),
        bag_items=_bag_items(state, schedule.items),
        bag_total_weight_g=_bag_weight(state, schedule.items, schedule.bag),
    )


def _static_failure(schedule: Schedule) -> Diagnostic | None:
    if schedule.bag.empty_weight_g > schedule.bag.max_total_weight_g:
        return Diagnostic(
            code="empty_bag_over_limit",
            message=(
                f"The empty bag weighs {schedule.bag.empty_weight_g} g, above the configured "
                f"{schedule.bag.max_total_weight_g} g limit."
            ),
            day=schedule.days[0].name,
            event="Morning home access",
        )

    item_by_id = {item.id: item for item in schedule.items}
    for day in schedule.days:
        for period in day.periods:
            required_weight = schedule.bag.empty_weight_g + sum(
                item_by_id[item_id].weight_g for item_id in period.requires
            )
            if required_weight > schedule.bag.max_total_weight_g:
                return Diagnostic(
                    code="required_set_over_limit",
                    message=(
                        f"{day.name} / {period.name} requires {required_weight} g including the "
                        f"empty bag, above the {schedule.bag.max_total_weight_g} g limit."
                    ),
                    day=day.name,
                    event=period.name,
                    item_ids=period.requires,
                )
    return None


def solve(schedule: Schedule, *, max_states: int = DEFAULT_MAX_STATES) -> PlanResult:
    """Find the exact lexicographically minimum plan within a frontier budget."""

    if type(max_states) is not int or max_states < 1:
        raise ValueError("max_states must be a positive integer")

    static_failure = _static_failure(schedule)
    if static_failure is not None:
        return PlanResult(
            verdict=Verdict.INFEASIBLE,
            objective=None,
            steps=(),
            transfers=(),
            diagnostics=(static_failure,),
            states_explored=0,
        )

    initial_state = tuple(item.initial_location for item in schedule.items)
    frontier: dict[State, list[_Node]] = {initial_state: [_Node(Objective(0, 0, 0), (), ())]}
    states_explored = 1

    for event in _timeline(schedule):
        if event.storage is not None:
            next_frontier: dict[State, list[_Node]] = {}
            label_count = 0
            ordered = sorted(
                frontier.items(), key=lambda pair: tuple(location.value for location in pair[0])
            )
            for state, nodes in ordered:
                accessible = tuple(
                    index
                    for index, location in enumerate(state)
                    if location is Location.BAG or location is event.storage
                )
                for node in nodes:
                    for mask in range(1 << len(accessible)):
                        locations = list(state)
                        changes: list[Transfer] = []
                        for bit, item_index in enumerate(accessible):
                            destination = Location.BAG if mask & (1 << bit) else event.storage
                            source = locations[item_index]
                            locations[item_index] = destination
                            if source is not destination:
                                changes.append(
                                    Transfer(
                                        day=event.day,
                                        event=event.event,
                                        item_id=schedule.items[item_index].id,
                                        from_location=source.value,
                                        to_location=destination.value,
                                    )
                                )
                        new_state = tuple(locations)
                        if (
                            _bag_weight(new_state, schedule.items, schedule.bag)
                            > schedule.bag.max_total_weight_g
                        ):
                            continue
                        objective = Objective(
                            node.objective.peak_total_weight_g,
                            node.objective.carried_load_score_g_steps,
                            node.objective.transfers + len(changes),
                        )
                        candidate = _Node(
                            objective=objective,
                            steps=(*node.steps, _step(event, new_state, schedule)),
                            transfers=(*node.transfers, *changes),
                        )
                        existing = next_frontier.get(new_state, [])
                        retained, delta, inserted = _insert_nondominated(existing, candidate)
                        if not inserted:
                            continue
                        if label_count + delta > max_states:
                            diagnostic = Diagnostic(
                                code="search_limit",
                                message=(
                                    f"The frontier at {event.day} / {event.event} would exceed "
                                    f"{max_states} state-cost labels; no feasibility conclusion "
                                    "was reached."
                                ),
                                day=event.day,
                                event=event.event,
                                limit=max_states,
                            )
                            return PlanResult(
                                verdict=Verdict.INCOMPLETE,
                                objective=None,
                                steps=(),
                                transfers=(),
                                diagnostics=(diagnostic,),
                                states_explored=states_explored,
                            )
                        if not existing:
                            states_explored += 1
                        next_frontier[new_state] = retained
                        label_count += delta
            frontier = next_frontier
            continue

        next_frontier = {}
        for state, nodes in frontier.items():
            if any(state[index] not in event.allowed for index in event.required):
                continue
            weight = _bag_weight(state, schedule.items, schedule.bag)
            for node in nodes:
                objective = node.objective
                if event.counts_load:
                    objective = Objective(
                        max(objective.peak_total_weight_g, weight),
                        objective.carried_load_score_g_steps + weight,
                        objective.transfers,
                    )
                candidate = _Node(
                    objective=objective,
                    steps=(*node.steps, _step(event, state, schedule)),
                    transfers=node.transfers,
                )
                retained, _, inserted = _insert_nondominated(
                    next_frontier.get(state, []), candidate
                )
                if inserted:
                    next_frontier[state] = retained

        if not next_frontier:
            stranded = tuple(
                schedule.items[index].id
                for index in event.required
                if all(state[index] not in event.allowed for state in frontier)
            )
            code = "item_stranded" if stranded else "blocked_requirement"
            item_ids = stranded or tuple(schedule.items[index].id for index in event.required)
            message = (
                f"{event.day} / {event.event} cannot access required item(s): "
                f"{', '.join(item_ids)}."
            )
            diagnostic = Diagnostic(
                code=code,
                message=message,
                day=event.day,
                event=event.event,
                item_ids=item_ids,
            )
            return PlanResult(
                verdict=Verdict.INFEASIBLE,
                objective=None,
                steps=(),
                transfers=(),
                diagnostics=(diagnostic,),
                states_explored=states_explored,
            )
        frontier = next_frontier

    final_state, final_node = min(
        ((state, node) for state, nodes in frontier.items() for node in nodes),
        key=lambda pair: (
            pair[1].objective,
            tuple(location.value for location in pair[0]),
        ),
    )
    del final_state
    return PlanResult(
        verdict=Verdict.FEASIBLE,
        objective=final_node.objective,
        steps=final_node.steps,
        transfers=final_node.transfers,
        diagnostics=(),
        states_explored=states_explored,
    )
