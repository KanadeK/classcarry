# Failure and repair guide

Work from the first failing command. Later failures are often consequences of the first one.

## Environment cannot sync

Expected:

    uv sync --locked

If uv is missing, install it from the [official uv instructions](https://docs.astral.sh/uv/).
If the Windows global cache path cannot be created, keep the cache inside the checkout:

    uv sync --locked --cache-dir .uv-cache

If `--locked` says the lockfile is stale after an intentional dependency edit, regenerate it
once and review the diff:

    uv lock --cache-dir .uv-cache
    git diff -- pyproject.toml uv.lock

Do not edit `uv.lock` by hand.

## Input exits 2

Validate before planning:

    uv run classcarry validate path/to/week.json --format json

The error contains a JSON path. Fix that field first. Common causes are an unknown key, an item ID
that was never declared, a non-integer gram value, or a location other than `home`, `locker`,
or `bag`.

## Plan exits 1

This is a proven conflict in the supplied model:

- `required_set_over_limit`: reduce the required set or raise the user-selected ceiling;
- `item_stranded`: add a real locker-access opportunity or change the item's earlier location;
- `blocked_requirement`: inspect the named event and listed items for an access-order conflict;
- `empty_bag_over_limit`: the empty bag itself exceeds the supplied ceiling.

ClassCarry intentionally writes no report for an infeasible input.

## Plan exits 3

`search_limit` means the active state-cost label frontier crossed the configured budget and no
conclusion was reached. Retry with a larger explicit frontier only if memory permits:

    uv run classcarry plan week.json --output-dir out --max-states 250000

Alternatively remove items never referenced by a class or homework event, or split an unrelated
week. Do not describe exit 3 as proof of impossibility.

## Output exits 2

ClassCarry refuses to overwrite an existing path. Choose a new directory:

    uv run classcarry plan week.json --output-dir out-2

If the message says it cannot write, confirm the parent is a directory and that the current user
can create files there.

## Tests, formatting, or typing fail

Run the exact failing gate directly:

    uv run ruff format --check .
    uv run ruff check .
    uv run mypy src
    uv run pytest -q --cov=classcarry --cov-report=term-missing

For a format-only failure:

    uv run ruff format .

Review the diff, rerun the failed gate, then rerun:

    uv run python scripts/check.py

Do not lower the coverage threshold or silence a type/lint rule to hide a behavior defect.

## Build or fresh installation fails

Recreate the locked environment, then build:

    uv sync --locked
    uv build --out-dir dist

Install the generated wheel into a clean uv tool environment:

    uv tool install --force dist/classcarry-0.1.0-py3-none-any.whl
    classcarry --version
    classcarry validate examples/feasible-week.json

If source tests pass but this fails, inspect wheel contents and the
`classcarry = classcarry.cli:main` entry point before changing application code.

## GitHub CI or Release fails

Open the first failed job and rerun its displayed command locally. The workflows use the same
`scripts/check.py` gate as local acceptance. A Release also requires an existing pushed tag and
write permission for the workflow token. Maintainers can inspect:

    gh run list --repo KanadeK/classcarry
    gh release view v0.1.0 --repo KanadeK/classcarry

Authenticate only through the official GitHub CLI login flow. Never paste tokens or one-time
device codes into an issue, commit, log, or chat.
