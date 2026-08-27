# ClassCarry contributor rules

- Keep the product offline, deterministic, and usable from the command line.
- Do not add a GUI, account system, cloud service, hardware integration, or medical advice.
- Treat schema parsing, file paths, HTML, and CSV as system boundaries.
- Preserve exit codes: 0 feasible, 1 proven infeasible, 2 invalid input or I/O, 3 incomplete search.
- A search limit is never evidence of infeasibility.
- Add a failing test before changing behavior, then run `uv run python scripts/check.py`.
- Stage explicit paths only. Never use `git add .` or `git add -A`.
