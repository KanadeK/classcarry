"""Build the deterministic ClassCarry example archive."""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]
VERSION: Final = "0.1.0"
FILES: Final = (
    Path("README.md"),
    Path("README.zh-CN.md"),
    Path("examples/README.md"),
    Path("examples/feasible-week.json"),
    Path("examples/over-limit.json"),
    Path("examples/stranded-homework.json"),
    Path("examples/invalid-unknown-item.json"),
)


def build_demo(output: Path) -> None:
    if output.exists():
        raise SystemExit(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    prefix = f"classcarry-demo-{VERSION}"
    with zipfile.ZipFile(output, "w") as archive:
        for relative in FILES:
            info = zipfile.ZipInfo(
                f"{prefix}/{relative.as_posix()}",
                date_time=(2026, 8, 27, 0, 0, 0),
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, (ROOT / relative).read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args()
    build_demo(arguments.output)
    print(f"Wrote {arguments.output}")


if __name__ == "__main__":
    main()
