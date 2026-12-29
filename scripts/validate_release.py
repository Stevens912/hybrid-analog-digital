"""Run the simulator-independent release checks in one command."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-output", action="store_true", help="Keep the offline demo output directory")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    environment = os.environ.copy()
    source_path = str(ROOT / "src")
    environment["PYTHONPATH"] = source_path + os.pathsep + environment.get("PYTHONPATH", "")
    subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"],
        cwd=ROOT,
        check=True,
        env=environment,
    )
    output_dir = Path(tempfile.mkdtemp(prefix="hybrid_analog_digital_validation_"))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "hybrid_analog_digital.demo",
            "--output-dir",
            str(output_dir),
            "--max-sweeps",
            "8",
        ],
        cwd=ROOT,
        check=True,
        env=environment,
    )
    subprocess.run(
        [sys.executable, "examples/minimal_custom_objective.py"],
        cwd=ROOT,
        check=True,
        env=environment,
    )
    pattern = output_dir / "final_pattern.csv"
    metrics = output_dir / "metrics.json"
    if not pattern.exists() or not metrics.exists():
        raise RuntimeError("offline demo did not create the expected artifacts")
    with metrics.open("r", encoding="utf-8") as stream:
        summary = json.load(stream)
    if summary.get("objective") != "software_surrogate_only":
        raise RuntimeError("offline demo did not report the software surrogate objective")
    if summary["atd_decisions"] != 625:
        raise RuntimeError("offline demo did not visit all 25 x 25 ATD blocks")
    if not summary["band_1550"]["band_pass"] or not summary["band_2000"]["band_pass"]:
        raise RuntimeError("offline demo did not satisfy its configured smoke-test limits")
    if args.keep_output:
        print(f"Validation passed. Offline artifacts are in {output_dir}")
    else:
        for file in output_dir.iterdir():
            file.unlink()
        output_dir.rmdir()
        print("Validation passed. Temporary offline artifacts were cleaned up.")


if __name__ == "__main__":
    main()

