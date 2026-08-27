# Example scenarios

- `feasible-week.json` exercises five days, persistent locations, locker swaps, and homework.
- `over-limit.json` is valid input with a class requirement that provably exceeds the ceiling.
- `stranded-homework.json` is valid input whose folder cannot leave an inaccessible locker.
- `invalid-unknown-item.json` violates the schema by referring to an undeclared item.

Run them from the repository root:

    uv run classcarry validate examples/feasible-week.json
    uv run classcarry plan examples/feasible-week.json --output-dir out
    uv run classcarry plan examples/over-limit.json --output-dir out-over-limit

The second `plan` command exits 1 and does not create its output directory.
