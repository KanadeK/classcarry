# ClassCarry

[简体中文](README.zh-CN.md) · [Specification](docs/spec.md) ·
[Repair guide](docs/REPAIR.md)

[![CI](https://github.com/KanadeK/classcarry/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/classcarry/actions/workflows/ci.yml)
![Python 3.11–3.14](https://img.shields.io/badge/Python-3.11--3.14-173f35)
![MIT](https://img.shields.io/badge/license-MIT-d99b43)

**A timetable says what happens. ClassCarry proves what can actually fit in the bag.**

ClassCarry is an offline command-line compiler for school-bag logistics. Give it a timetable,
item weights, starting locations, locker-access moments, homework needs, and your own bag ceiling.
It returns an exact minimum-carry plan—or an explicit reason the modeled week cannot work.

It is not another reminder checklist:

- locations persist across days, so a folder left at school stays at school;
- locker swaps happen only where the schedule permits them;
- every class and homework requirement is checked;
- the solver minimizes peak bag weight, then cumulative load score, then transfers;
- search exhaustion is reported as **incomplete**, never mislabeled **infeasible**.

No account, network call, runtime dependency, or student data upload is involved.

## Quick start from source

Install [uv](https://docs.astral.sh/uv/), then:

    git clone https://github.com/KanadeK/classcarry.git
    cd classcarry
    uv sync --locked
    uv run classcarry validate examples/feasible-week.json
    uv run classcarry plan examples/feasible-week.json --output-dir out

Open `out/report.html` locally, inspect `out/plan.json`, or import
`out/transfers.csv`.

## Install the released wheel

The v0.1.0 Release contains a universal wheel, source archive, and example bundle:

    uv tool install https://github.com/KanadeK/classcarry/releases/download/v0.1.0/classcarry-0.1.0-py3-none-any.whl
    classcarry --version

ClassCarry is distributed through GitHub Releases for v0.1.0; it is not published on PyPI.

## What the input describes

The committed [five-day example](examples/feasible-week.json) is ready to run. Its essential
shape is:

    {
      "schema_version": 1,
      "name": "My week",
      "bag": {"empty_weight_g": 450, "max_total_weight_g": 2200},
      "items": [
        {"id": "math", "label": "Mathematics book", "weight_g": 650,
         "initial_location": "home"}
      ],
      "days": [
        {
          "name": "Monday",
          "periods": [
            {"name": "Mathematics", "requires": ["math"],
             "locker_access_before": false}
          ],
          "after_school_locker_access": true,
          "homework": ["math"]
        }
      ]
    }

Locations are `home`, `locker`, and `bag`. Item IDs use lowercase letters, digits,
underscores, and hyphens. Unknown fields and unknown item references fail validation instead of
being silently ignored. See the [full schema and timeline semantics](docs/spec.md).

## Outputs

A feasible run creates exactly three files in a new directory:

| File | Purpose |
| --- | --- |
| `plan.json` | Stable machine-readable verdict, objective, timeline, and transfers |
| `transfers.csv` | Spreadsheet-safe pickup and put-down instructions |
| `report.html` | Self-contained, script-free visual report |

The HTML renderer escapes all input text. CSV cells beginning with spreadsheet formula markers
are neutralized. ClassCarry never overwrites an existing output path.

## Examples and verdicts

| Example | Expected result | Exit |
| --- | --- | ---: |
| [feasible-week.json](examples/feasible-week.json) | exact five-day plan, 2,000 g peak | 0 |
| [over-limit.json](examples/over-limit.json) | `required_set_over_limit` | 1 |
| [stranded-homework.json](examples/stranded-homework.json) | `item_stranded` | 1 |
| [invalid-unknown-item.json](examples/invalid-unknown-item.json) | invalid reference | 2 |

Exit code 3 means the exact frontier crossed `--max-states`. Increase the limit only if the
machine has enough memory, or simplify the schedule. It does **not** mean the week is impossible.

## How the solver works

Each item occupies exactly one state: home, locker, or bag. ClassCarry expands the week into home
access, travel, optional locker access, class, return travel, arrival-home, and homework events.
At each access point it enumerates legal transfers and retains the non-dominated cost histories
for every distinct complete location state. It does not heuristically discard different states,
because later access may make them behave differently.

The objective is lexicographic:

1. minimum peak total bag weight;
2. minimum sum of total bag weight across modeled carry and class steps;
3. minimum number of transfers.

The [architecture note](docs/ARCHITECTURE.md) describes the state model and exactness boundary.

## Development and acceptance

The one-command release gate is:

    uv run python scripts/check.py

It checks the lockfile, format, lint, strict typing, branch coverage, documentation links, all four
examples, dependency advisories, wheel/sdist contents, deterministic demo archive, and a fresh
wheel installation. CI runs the same gate on Linux/Python 3.11 and Windows/Python 3.14.

If anything fails, follow [docs/REPAIR.md](docs/REPAIR.md) from the first failing command.
Contributions should read [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Scope and safety

ClassCarry does not provide medical advice and does not calculate a recommended limit. The
`max_total_weight_g` value is supplied by the user based on guidance they choose outside this
software. The [research scan](docs/COMPETITOR_SCAN.md) explains the product boundary and nearest
sampled alternatives.

MIT licensed. See [LICENSE](LICENSE).
