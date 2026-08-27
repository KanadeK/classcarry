# Contributing

ClassCarry welcomes focused bug fixes, schema discussions, reproducible examples, and measured
solver improvements.

1. Open an issue before changing the public schema or objective order.
2. Add a failing test that demonstrates the behavior.
3. Make the smallest implementation change that turns it green.
4. Run `uv run python scripts/check.py`.
5. Keep the runtime dependency-free unless an issue demonstrates that the maintenance tradeoff is
   worthwhile.

Pull requests must preserve offline operation, deterministic output, documented exit codes, and
the rule that an exhausted search is not infeasibility. A GUI, account system, notification
service, health recommendation, or unrelated generic optimizer is outside the v0.1 scope.

Report security issues through the process in [SECURITY.md](SECURITY.md), not a public issue.
