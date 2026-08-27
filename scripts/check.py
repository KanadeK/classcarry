"""Run ClassCarry's complete local and release acceptance gate."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Sequence
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]
EXAMPLES: Final = ROOT / "examples"
VERSION: Final = "0.1.0"


def run(
    command: Sequence[str | Path],
    *,
    environment: dict[str, str],
    expected: int = 0,
) -> subprocess.CompletedProcess[str]:
    printable = " ".join(str(part) for part in command)
    print(f"+ {printable}", flush=True)
    result = subprocess.run(
        [str(part) for part in command],
        cwd=ROOT,
        env=environment,
        text=True,
        check=False,
    )
    if result.returncode != expected:
        raise SystemExit(
            f"CHECK FAILED: expected exit {expected}, got {result.returncode}: {printable}"
        )
    return result


def check_markdown_links() -> None:
    link_pattern = re.compile(r"(?<!!)\[[^]]+\]\(([^)]+)\)")
    failures: list[str] = []
    for document in sorted(ROOT.rglob("*.md")):
        relative_document = document.relative_to(ROOT)
        if any(part.startswith(".") for part in relative_document.parts):
            continue
        for target in link_pattern.findall(document.read_text(encoding="utf-8")):
            clean_target = target.split("#", maxsplit=1)[0]
            if not clean_target or "://" in clean_target or clean_target.startswith("mailto:"):
                continue
            resolved = (document.parent / clean_target).resolve()
            if not resolved.exists():
                failures.append(f"{relative_document} -> {target}")
    if failures:
        raise SystemExit("CHECK FAILED: broken local Markdown links:\n" + "\n".join(failures))
    print("PASS: local Markdown links", flush=True)


def check_examples(python: Path, temporary: Path, environment: dict[str, str]) -> None:
    for name in ("feasible-week", "over-limit", "stranded-homework"):
        run(
            [python, "-m", "classcarry", "validate", EXAMPLES / f"{name}.json"],
            environment=environment,
        )
    run(
        [python, "-m", "classcarry", "validate", EXAMPLES / "invalid-unknown-item.json"],
        environment=environment,
        expected=2,
    )

    feasible = temporary / "feasible"
    over_limit = temporary / "over-limit"
    stranded = temporary / "stranded"
    incomplete = temporary / "incomplete"
    run(
        [
            python,
            "-m",
            "classcarry",
            "plan",
            EXAMPLES / "feasible-week.json",
            "--output-dir",
            feasible,
        ],
        environment=environment,
    )
    run(
        [
            python,
            "-m",
            "classcarry",
            "plan",
            EXAMPLES / "over-limit.json",
            "--output-dir",
            over_limit,
        ],
        environment=environment,
        expected=1,
    )
    run(
        [
            python,
            "-m",
            "classcarry",
            "plan",
            EXAMPLES / "stranded-homework.json",
            "--output-dir",
            stranded,
        ],
        environment=environment,
        expected=1,
    )
    run(
        [
            python,
            "-m",
            "classcarry",
            "plan",
            EXAMPLES / "feasible-week.json",
            "--output-dir",
            incomplete,
            "--max-states",
            "1",
        ],
        environment=environment,
        expected=3,
    )

    if {path.name for path in feasible.iterdir()} != {
        "plan.json",
        "transfers.csv",
        "report.html",
    }:
        raise SystemExit("CHECK FAILED: feasible output contract changed")
    if any(path.exists() for path in (over_limit, stranded, incomplete)):
        raise SystemExit("CHECK FAILED: an unsuccessful plan wrote an output directory")

    payload = json.loads((feasible / "plan.json").read_text(encoding="utf-8"))
    objective = payload["objective"]
    if (
        payload["verdict"] != "feasible"
        or objective["peak_total_weight_g"] != 2000
        or objective["transfers"] != 38
    ):
        raise SystemExit("CHECK FAILED: feasible example optimum changed")
    for step in payload["steps"]:
        if step["kind"] == "class" and not set(step["required_items"]) <= set(step["bag_items"]):
            raise SystemExit("CHECK FAILED: class step omitted a required item")
    print("PASS: committed examples and output contract", flush=True)


def check_archives(wheel: Path, source: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        required_suffixes = {
            "classcarry/__init__.py",
            "classcarry/__main__.py",
            "classcarry/cli.py",
            "classcarry/model.py",
            "classcarry/report.py",
            "classcarry/solver.py",
            "classcarry/py.typed",
        }
        if not required_suffixes <= names:
            raise SystemExit(f"CHECK FAILED: wheel is missing {sorted(required_suffixes - names)}")
        if any(name.startswith("tests/") for name in names):
            raise SystemExit("CHECK FAILED: wheel unexpectedly contains tests")
        metadata_name = next(name for name in names if name.endswith(".dist-info/METADATA"))
        entries_name = next(name for name in names if name.endswith(".dist-info/entry_points.txt"))
        metadata = archive.read(metadata_name).decode("utf-8")
        entries = archive.read(entries_name).decode("utf-8")
        if f"Version: {VERSION}" not in metadata or "Content-Type: text/markdown" not in metadata:
            raise SystemExit("CHECK FAILED: wheel version/readme metadata is missing")
        if "Requires-Dist:" in metadata:
            raise SystemExit("CHECK FAILED: wheel unexpectedly has a runtime dependency")
        if "classcarry = classcarry.cli:main" not in entries:
            raise SystemExit("CHECK FAILED: wheel console entry point is missing")
        if not any(name.endswith(".dist-info/licenses/LICENSE") for name in names):
            raise SystemExit("CHECK FAILED: wheel license is missing")

    with tarfile.open(source, "r:gz") as archive:
        names = set(archive.getnames())
        prefix = f"classcarry-{VERSION}/"
        required = {
            f"{prefix}LICENSE",
            f"{prefix}README.md",
            f"{prefix}pyproject.toml",
            f"{prefix}src/classcarry/solver.py",
        }
        if not required <= names:
            raise SystemExit(f"CHECK FAILED: sdist is missing {sorted(required - names)}")
    print("PASS: wheel and sdist contents", flush=True)


def check_demo(archive_path: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
    prefix = f"classcarry-demo-{VERSION}/"
    expected = {
        f"{prefix}README.md",
        f"{prefix}README.zh-CN.md",
        f"{prefix}examples/README.md",
        f"{prefix}examples/feasible-week.json",
        f"{prefix}examples/over-limit.json",
        f"{prefix}examples/stranded-homework.json",
        f"{prefix}examples/invalid-unknown-item.json",
    }
    if names != expected:
        raise SystemExit(f"CHECK FAILED: demo archive contract changed: {sorted(names ^ expected)}")
    print("PASS: demo archive contents", flush=True)


def venv_python(virtual_environment: Path) -> Path:
    if os.name == "nt":
        return virtual_environment / "Scripts" / "python.exe"
    return virtual_environment / "bin" / "python"


def console_script(virtual_environment: Path) -> Path:
    if os.name == "nt":
        return virtual_environment / "Scripts" / "classcarry.exe"
    return virtual_environment / "bin" / "classcarry"


def main() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("CHECK FAILED: uv is not installed")

    environment = os.environ.copy()
    environment.setdefault("UV_CACHE_DIR", str(ROOT / ".uv-cache"))

    run([uv, "lock", "--check"], environment=environment)
    run([sys.executable, "-m", "ruff", "format", "--check", "."], environment=environment)
    run([sys.executable, "-m", "ruff", "check", "."], environment=environment)
    run([sys.executable, "-m", "mypy", "src"], environment=environment)
    with tempfile.TemporaryDirectory(prefix="classcarry-pytest-") as pytest_temporary:
        run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--basetemp",
                pytest_temporary,
                "--cov=classcarry",
                "--cov-report=term-missing",
                "--cov-fail-under=90",
            ],
            environment=environment,
        )
    check_markdown_links()
    run([uv, "audit", "--locked"], environment=environment)

    with tempfile.TemporaryDirectory(prefix="classcarry-check-") as temporary_name:
        temporary = Path(temporary_name)
        check_examples(Path(sys.executable), temporary, environment)

        distribution = temporary / "dist"
        run(
            [
                sys.executable,
                "-m",
                "build",
                "--no-isolation",
                "--outdir",
                distribution,
                ".",
            ],
            environment=environment,
        )
        wheels = list(distribution.glob("*.whl"))
        sources = list(distribution.glob("*.tar.gz"))
        if len(wheels) != 1 or len(sources) != 1:
            raise SystemExit("CHECK FAILED: build did not produce one wheel and one sdist")
        check_archives(wheels[0], sources[0])

        demo = distribution / f"classcarry-demo-v{VERSION}.zip"
        run(
            [
                sys.executable,
                ROOT / "scripts" / "package_demo.py",
                "--output",
                demo,
            ],
            environment=environment,
        )
        check_demo(demo)

        virtual_environment = temporary / "installed"
        run([uv, "venv", "--python", sys.executable, virtual_environment], environment=environment)
        installed_python = venv_python(virtual_environment)
        run(
            [uv, "pip", "install", "--python", installed_python, wheels[0]],
            environment=environment,
        )
        installed_cli = console_script(virtual_environment)
        run([installed_cli, "--version"], environment=environment)
        run(
            [installed_cli, "validate", EXAMPLES / "feasible-week.json"],
            environment=environment,
        )
        installed_output = temporary / "installed-output"
        run(
            [
                installed_cli,
                "plan",
                EXAMPLES / "feasible-week.json",
                "--output-dir",
                installed_output,
            ],
            environment=environment,
        )
        installed_payload = json.loads((installed_output / "plan.json").read_text(encoding="utf-8"))
        if installed_payload["objective"]["peak_total_weight_g"] != 2000:
            raise SystemExit("CHECK FAILED: installed wheel changed the sample optimum")

    print("CHECK: PASS", flush=True)


if __name__ == "__main__":
    main()
