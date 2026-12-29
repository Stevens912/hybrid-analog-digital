"""Connect the reusable ATD and DBS code to two Lumerical FDTD templates."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hybrid_analog_digital.io import load_pattern, save_pattern_csv, save_pattern_npy
from hybrid_analog_digital.metrics import fom2
from hybrid_analog_digital.pipeline import run_hybrid


def _import_lumapi():
    api_path = os.environ.get("LUMERICAL_API_PATH")
    if api_path and api_path not in sys.path:
        sys.path.insert(0, api_path)
    try:
        import lumapi
    except ImportError as exc:
        raise RuntimeError(
            "lumapi could not be imported. Set LUMERICAL_API_PATH to the Lumerical API directory."
        ) from exc
    return lumapi


def _positive_power(raw: object) -> np.ndarray:
    values = np.real(np.asarray(raw)).astype(float).reshape(-1)
    if values.size == 0 or not np.all(np.isfinite(values)):
        raise ValueError("Lumerical returned an empty or non-finite transmission array")
    if np.median(values) < 0:
        values = -values
    return np.maximum(values, 0.0)


class LumericalDualBandObjective:
    """Two-template FOM2 evaluator for a 25 x 25 material-state pattern."""

    def __init__(
        self,
        template_1550: Path,
        template_2000: Path,
        analog: np.ndarray | None = None,
        pixel_size_nm: float = 120.0,
        n_si: float = 3.46,
        n_sio2: float = 1.441,
    ) -> None:
        lumapi = _import_lumapi()
        self.sims = [
            lumapi.FDTD(filename=str(template_1550)),
            lumapi.FDTD(filename=str(template_2000)),
        ]
        self.pixel_size = pixel_size_nm * 1e-9
        self.n_si = n_si
        self.n_sio2 = n_sio2
        self.analog = None if analog is None else np.asarray(analog, dtype=float)
        if self.analog is not None and self.analog.shape != (150, 150):
            raise ValueError("analog background must have shape 150 x 150 after endpoint cropping")
        if self.analog is not None:
            self._import_analog()
        self._create_pixels()

    def _import_analog(self) -> None:
        """Import the continuous TO permittivity as a background object."""

        assert self.analog is not None
        x = np.linspace(-1.5e-6, 1.5e-6, self.analog.shape[1])
        y = np.linspace(-1.5e-6, 1.5e-6, self.analog.shape[0])
        z = np.linspace(-150e-9, 150e-9, 16)
        epsilon = np.repeat(self.analog[:, :, None], z.size, axis=2)
        for sim in self.sims:
            sim.switchtolayout()
            sim.putv("hybrid_x", x)
            sim.putv("hybrid_y", y)
            sim.putv("hybrid_z", z)
            sim.putv("hybrid_eps", epsilon)
            sim.eval(
                'addimport; set("name","hybrid_analog"); '
                'importnk2(sqrt(hybrid_eps),hybrid_x,hybrid_y,hybrid_z);'
            )

    def _create_pixels(self) -> None:
        size = 25 * self.pixel_size
        for sim in self.sims:
            sim.switchtolayout()
            for row in range(25):
                for column in range(25):
                    name = f"hybrid_pixel_{row:02d}_{column:02d}"
                    sim.addrect()
                    sim.set("name", name)
                    sim.set("x", -size / 2 + (column + 0.5) * self.pixel_size)
                    sim.set("y", size / 2 - (row + 0.5) * self.pixel_size)
                    sim.set("x span", self.pixel_size)
                    sim.set("y span", self.pixel_size)
                    sim.set("z min", -110e-9)
                    sim.set("z max", 110e-9)
                    sim.set("material", "<Object defined dielectric>")
                    sim.set("index", self.n_si)
                    sim.set("override mesh order from material database", True)
                    sim.set("mesh order", 1)
                    if self.analog is not None:
                        sim.set("enabled", False)

    def _set_pattern(self, sim: object, pattern: np.ndarray, converted_mask: np.ndarray | None = None) -> None:
        sim.switchtolayout()
        for (row, column), state in np.ndenumerate(pattern):
            name = f"hybrid_pixel_{row:02d}_{column:02d}"
            enabled = converted_mask is None or bool(converted_mask[row, column])
            sim.setnamed(name, "enabled", enabled)
            if enabled:
                sim.setnamed(name, "material", "<Object defined dielectric>")
                sim.setnamed(name, "index", self.n_si if int(state) == 0 else self.n_sio2)

    @staticmethod
    def _monitor_power(sim: object, monitor_name: str) -> np.ndarray:
        result = sim.getresult(monitor_name, "T")
        return _positive_power(result["T"])

    def __call__(self, pattern: np.ndarray) -> float:
        array = np.asarray(pattern, dtype=np.uint8)
        if array.shape != (25, 25) or not np.all(np.isin(array, (0, 1))):
            raise ValueError("LumericalDualBandObjective expects a 25 x 25 binary pattern")
        self._set_pattern(self.sims[0], array)
        self._set_pattern(self.sims[1], array)
        for sim in self.sims:
            sim.run()
        t1550 = self._monitor_power(self.sims[0], "fom1")
        ct1550 = self._monitor_power(self.sims[0], "fom2")
        t2000 = self._monitor_power(self.sims[1], "fom2")
        ct2000 = self._monitor_power(self.sims[1], "fom1")
        return fom2(t1550, t2000, ct1550, ct2000)

    def evaluate_atd(self, pattern: np.ndarray, converted_mask: np.ndarray) -> float:
        """Evaluate a sequential ATD candidate over the analog background."""

        array = np.asarray(pattern, dtype=np.uint8)
        mask = np.asarray(converted_mask, dtype=bool)
        if array.shape != (25, 25) or mask.shape != array.shape:
            raise ValueError("ATD candidates and masks must both have shape 25 x 25")
        self._set_pattern(self.sims[0], array, mask)
        self._set_pattern(self.sims[1], array, mask)
        for sim in self.sims:
            sim.run()
        t1550 = self._monitor_power(self.sims[0], "fom1")
        ct1550 = self._monitor_power(self.sims[0], "fom2")
        t2000 = self._monitor_power(self.sims[1], "fom2")
        ct2000 = self._monitor_power(self.sims[1], "fom1")
        return fom2(t1550, t2000, ct1550, ct2000)

    def close(self) -> None:
        for sim in self.sims:
            close = getattr(sim, "close", None)
            if close is not None:
                close()


def _load_analog(path: Path, key: str) -> np.ndarray:
    if path.suffix.lower() == ".npz":
        with np.load(path, allow_pickle=False) as archive:
            if key not in archive.files:
                raise KeyError(f"{key!r} not found in {path}. Available keys: {archive.files}")
            analog = archive[key]
    else:
        analog = np.load(path, allow_pickle=False)
    analog = np.asarray(analog, dtype=float)
    if analog.ndim != 2:
        raise ValueError("analog input must be two-dimensional")
    return analog


def _crop_endpoint(analog: np.ndarray, expected: tuple[int, int]) -> np.ndarray:
    rows, columns = expected
    if analog.shape == expected:
        return analog
    if analog.shape[0] in {rows, rows + 1} and analog.shape[1] in {columns, columns + 1}:
        return analog[:rows, :columns]
    raise ValueError(
        f"analog shape {analog.shape} does not match the expected 150 x 150 grid or a one-point endpoint extension"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analog", type=Path, required=True, help="TO .npz or .npy file")
    parser.add_argument("--array-key", default="eps", help="Array key for a .npz analog file")
    parser.add_argument("--initial", type=Path, help="Optional 25 x 25 binary seed")
    parser.add_argument("--template-1550", type=Path, required=True)
    parser.add_argument("--template-2000", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("runs") / "atd_dbs")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-sweeps", type=int, default=400)
    parser.add_argument("--relative-threshold", type=float, default=0.005)
    return parser


def run(args: argparse.Namespace) -> Path:
    analog = _crop_endpoint(_load_analog(args.analog, args.array_key), (150, 150))
    initial = load_pattern(args.initial) if args.initial else None
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    objective = LumericalDualBandObjective(
        args.template_1550.resolve(),
        args.template_2000.resolve(),
        analog=analog,
    )
    try:
        result = run_hybrid(
            analog=analog,
            evaluate=objective,
            block_shape=(6, 6),
            atd_scan_order="row-major",
            dbs_scan_order="column-major",
            dbs_max_sweeps=args.max_sweeps,
            dbs_relative_threshold=args.relative_threshold,
            initial_binary=initial,
            seed=args.seed,
            evaluate_atd=objective.evaluate_atd,
        )
    finally:
        objective.close()
    save_pattern_csv(result.dbs.solution, output_dir / "final_pattern.csv")
    save_pattern_npy(result.dbs.solution, output_dir / "final_pattern.npy")
    metadata = {
        "analog": str(args.analog.resolve()),
        "template_1550": str(args.template_1550.resolve()),
        "template_2000": str(args.template_2000.resolve()),
        "seed": args.seed,
        "atd_scan_order": "row-major",
        "dbs_scan_order": "column-major",
        "max_sweeps": args.max_sweeps,
        "relative_threshold": args.relative_threshold,
        "initial_cost": result.dbs.initial_cost,
        "final_cost": result.dbs.final_cost,
        "evaluations": result.dbs.evaluations,
        "converged": result.dbs.converged,
    }
    with (output_dir / "run_metadata.json").open("w", encoding="utf-8") as stream:
        json.dump(metadata, stream, indent=2)
    return output_dir


def main() -> None:
    output = run(build_parser().parse_args())
    print(f"ATD and DBS results written to {output}")


if __name__ == "__main__":
    main()

