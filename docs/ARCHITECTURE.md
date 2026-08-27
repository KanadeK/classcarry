# Architecture

ClassCarry is a standard-library runtime package with four narrow boundaries:

1. `model.py` validates untrusted JSON and creates immutable domain objects.
2. `solver.py` expands the school timeline and runs deterministic exact dynamic programming over
   item locations (`home`, `locker`, `bag`).
3. `report.py` serializes a successful plan to JSON, spreadsheet-safe CSV, and escaped static
   HTML.
4. `cli.py` owns argument parsing, files, exit codes, and user-facing errors.

Each frontier key is the complete location tuple in item order. An identical location state may
retain several component-wise non-dominated cost histories. This is necessary because a future
heavy class can equalize two earlier peak weights, making the history with the lower cumulative
load preferable. Different states are not heuristically pruned, because their future accessibility
differs. If active state-cost labels would cross the configured limit, the solver stops with an
incomplete verdict.

The package performs no network access and runs no input-derived code. HTML text is escaped and
CSV cells that spreadsheet programs could treat as formulas are neutralized at serialization.
