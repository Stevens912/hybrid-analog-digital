"""Run a deterministic software-only smoke test of ATD followed by DBS."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .io import save_pattern_csv, save_pattern_npy
from .pipeline import run_hybrid
from .surrogate import SurrogateDeviceObjective


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for the offline demo."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs") / "offline_demo",
        help="Directory for the pattern and metrics artifacts.",
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--max-sweeps",
        type=int,
        default=8,
        help="DBS sweeps for the smoke test. Use 400 for the paper configuration.",
    )
    return parser


def main() -> None:
    """Run the demo and write a binary pattern plus a JSON summary."""

    args = build_parser().parse_args()
    objective = SurrogateDeviceObjective(coarse_shape=(25, 25))
    analog = objective.analog_seed(block_shape=(6, 6), seed=args.seed)
    result = run_hybrid(
        analog=analog,
        evaluate=objective,
        block_shape=(6, 6),
        atd_scan_order="row-major",
        dbs_scan_order="column-major",
        dbs_max_sweeps=args.max_sweeps,
        dbs_relative_threshold=0.005,
        seed=args.seed,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    save_pattern_csv(result.dbs.solution, args.output_dir / "final_pattern.csv")
    save_pattern_npy(result.dbs.solution, args.output_dir / "final_pattern.npy")
    band1550, band2000 = objective.spectra(result.dbs.solution)
    summary = {
        "objective": "software_surrogate_only",
        "seed": args.seed,
        "atd_scan_order": "row-major",
        "dbs_scan_order": "column-major",
        "atd_decisions": len(result.atd.decisions),
        "dbs_sweeps": len(result.dbs.sweeps),
        "dbs_evaluations": result.dbs.evaluations,
        "dbs_converged": result.dbs.converged,
        "initial_cost": result.dbs.initial_cost,
        "final_cost": result.dbs.final_cost,
        "band_1550": band1550.summary(il_limit_db=1.2, ct_limit_db=-17.7),
        "band_2000": band2000.summary(il_limit_db=0.9, ct_limit_db=-16.4),
    }
    with (args.output_dir / "metrics.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
