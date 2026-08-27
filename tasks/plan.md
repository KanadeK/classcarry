# v0.1.0 implementation plan

## Phase 1 — Contract and parser

Write the product/schema contract and competitor evidence. Add parser tests first, then immutable
models and strict boundary validation. Gate: valid input parses; typos and unknown item references
fail with JSON paths.

## Phase 2 — Exact planning engine

Add failing tests for feasible optimization, persistent locations, overweight requirements,
stranded homework, and search exhaustion. Implement deterministic exact state search and result
types. Gate: brute-force-sized fixtures produce expected optimum and distinct verdicts.

## Phase 3 — CLI and artifacts

Add subprocess tests for all exit codes and output rules. Implement CLI plus JSON, safe CSV, and
escaped HTML. Gate: feasible examples write exactly three files; failures write none.

## Phase 4 — Distribution and release

Complete examples, bilingual usage docs, repair guide, release notes, full local checker, CI,
release workflow, wheel/sdist and demo archive. Gate: fresh-install acceptance passes locally and
on GitHub's Linux and Windows runners.

## Phase 5 — Public verification

Create the public repository, push explicit commits and annotated v0.1.0 tag, observe workflows,
verify release assets/contributors/public fresh install, then email the delivery links and exact
acceptance command to the owner.
