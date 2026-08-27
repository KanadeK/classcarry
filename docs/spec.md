# ClassCarry v0.1.0 specification

## Product contract

Given a JSON week, ClassCarry must either:

- produce an exact feasible plan that never exceeds the user-supplied bag ceiling and makes every
  required item available at the correct class or homework event;
- prove the modeled constraints infeasible; or
- state that the configured search budget was exhausted and no conclusion was reached.

It must never emit a partial plan as a feasible one.

## Input schema v1

Top-level fields:

- `schema_version`: integer `1`.
- `name`: non-empty string.
- `bag`: object with non-negative integer `empty_weight_g` and `max_total_weight_g`.
- `items`: non-empty array of unique item objects.
- `days`: non-empty array of day objects.

An item has `id`, `label`, `weight_g`, and `initial_location`. IDs match
`[a-z0-9][a-z0-9_-]{0,63}`. Locations are `home`, `locker`, or `bag`.

A day has `name`, `periods`, `after_school_locker_access`, and `homework`. A period has `name`,
`requires`, and `locker_access_before`. Required item IDs must exist. Unknown fields are rejected
so misspellings do not silently change a plan.

## Timeline semantics

For every day the compiler models:

1. home access before departure;
2. carrying the bag to school;
3. optional locker access before each period, then that class requirement;
4. optional locker access after school;
5. carrying the bag home;
6. home access and the homework requirement.

At a home-access event, items in the bag or at home can move between those locations. At a
locker-access event, items in the bag or locker can move between those locations. A class item
must be in the bag. A homework item must not be stranded in the locker. Locations persist across
days.

The total bag weight is the empty bag plus all items currently in it. Capacity is enforced at
every modeled carry or class step. The secondary objective sums total bag weight over those
steps and is reported as `carried_load_score_g_steps`; it is a comparison score, not a medical
measure.

## Commands and exit codes

- `classcarry validate INPUT [--format text|json]`
- `classcarry plan INPUT --output-dir DIR [--max-states N]`
- `classcarry --version`

Exit codes are `0` feasible/valid, `1` proven infeasible, `2` invalid input, command, or I/O, and
`3` search incomplete. `plan` creates no output directory for exits 1–3. It refuses to overwrite
an existing output path.

## Feasible output contract

The new output directory contains exactly:

- `plan.json`: schema version, source name, feasible verdict, objective, ordered steps, transfers,
  and diagnostics;
- `transfers.csv`: day, event, item, source, and destination;
- `report.html`: one self-contained, script-free report with escaped input text.

## Limits and diagnostics

The default exact-search frontier limit is 100,000 active state-cost labels. A location state can
retain multiple non-dominated histories when peak, cumulative load, and transfer count trade off.
Crossing the limit returns exit 3 with `search_limit`, including the event and limit. Known
structural failures include
`required_set_over_limit` and `item_stranded`; a general exhausted frontier is
`blocked_requirement`.

## Acceptance

`uv run python scripts/check.py` must validate formatting, lint, strict typing, at least 90% branch
coverage, local Markdown links, all committed examples, dependency audit, wheel/sdist contents,
and a fresh wheel installation. The same gate must pass on Linux/Python 3.11 and Windows/Python
3.14 in GitHub Actions.
