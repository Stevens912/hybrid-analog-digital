"""Smallest complete example of connecting a custom device objective."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hybrid_analog_digital import run_hybrid


def main() -> None:
    """Optimize a toy binary target with the reusable ATD and DBS stages."""

    target = np.array(
        [
            [0, 1, 1, 0],
            [1, 1, 0, 0],
            [1, 0, 0, 1],
            [0, 0, 1, 1],
        ],
        dtype=np.uint8,
    )
    analog = np.repeat(np.repeat(target, 2, axis=0), 2, axis=1).astype(float)
    analog += np.random.default_rng(0).normal(0.0, 0.08, size=analog.shape)
    analog = np.clip(analog, 0.0, 1.0)

    def objective(pattern: np.ndarray) -> float:
        """Return a scalar cost. Lower values are better."""

        return float(np.mean((pattern - target) ** 2))

    result = run_hybrid(
        analog=analog,
        evaluate=objective,
        block_shape=(2, 2),
        dbs_max_sweeps=4,
        seed=0,
    )
    print("ATD pattern:")
    print(result.atd.pattern)
    print("DBS solution:")
    print(result.dbs.solution)
    print(f"final cost: {result.dbs.final_cost:.3f}")


if __name__ == "__main__":
    main()
