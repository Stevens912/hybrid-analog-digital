"""Run the 3-D TO stage with Lumerical lumopt.

The script only imports Lumerical packages after the command is invoked. This
keeps the rest of the repository importable on machines without the software.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np


def _load_lumerical_packages():
    api_path = os.environ.get("LUMERICAL_API_PATH")
    if api_path and api_path not in sys.path:
        sys.path.insert(0, api_path)
    try:
        from lumopt.figures_of_merit.modematch import ModeMatch
        from lumopt.geometries.topology import TopologyOptimization3DLayered
        from lumopt.optimization import Optimization
        from lumopt.optimizers.generic_optimizers import ScipyOptimizers
        from lumopt.utilities.load_lumerical_scripts import load_from_lsf
        from lumopt.utilities.wavelengths import Wavelengths
    except ImportError as exc:
        raise RuntimeError(
            "Lumerical lumopt could not be imported. Set LUMERICAL_API_PATH to "
            "the Lumerical Python API directory and use a compatible lumopt installation."
        ) from exc
    return (
        TopologyOptimization3DLayered,
        load_from_lsf,
        ModeMatch,
        Optimization,
        ScipyOptimizers,
        Wavelengths,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("runs") / "to")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-iter", type=int, default=400)
    parser.add_argument("--continuation-max-iter", type=int, default=40)
    parser.add_argument("--filter-radius-nm", type=float, default=100.0)
    parser.add_argument("--grid-nm", type=float, default=20.0)
    return parser


def run(args: argparse.Namespace) -> Path:
    (
        TopologyOptimization3DLayered,
        load_from_lsf,
        ModeMatch,
        Optimization,
        ScipyOptimizers,
        Wavelengths,
    ) = _load_lumerical_packages()
    np.random.seed(args.seed)
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    base_script_path = Path(__file__).with_name("base_device.lsf")

    size_x_nm = 3000.0
    size_y_nm = 3000.0
    size_z_nm = 220.0
    x_points = int(size_x_nm / args.grid_nm) + 1
    y_points = int(size_y_nm / args.grid_nm) + 1
    z_points = int(size_z_nm / args.grid_nm) + 1
    x_pos = np.linspace(-size_x_nm / 2e9, size_x_nm / 2e9, x_points)
    y_pos = np.linspace(-size_y_nm / 2e9, size_y_nm / 2e9, y_points)
    z_pos = np.linspace(-size_z_nm / 2e9, size_z_nm / 2e9, z_points)
    initial = np.random.default_rng(args.seed).uniform(0.3, 0.6, size=(x_points, y_points))

    eps_wg = 3.46**2
    eps_bg = 1.441**2
    geometry = TopologyOptimization3DLayered(
        params=[initial],
        eps_min=eps_bg,
        eps_max=eps_wg,
        x=x_pos,
        y=y_pos,
        z=z_pos,
        filter_R=args.filter_radius_nm * 1e-9,
        min_feature_size=0,
        beta=1.0,
    )
    pass_1550 = ModeMatch(
        monitor_name="fom1",
        mode_number="Fundamental TE mode",
        direction="Forward",
        target_T_fwd=lambda wl: np.ones(wl.size),
        norm_p=2,
        target_fom=1,
    )
    pass_2000 = ModeMatch(
        monitor_name="fom2",
        mode_number="Fundamental TE mode",
        direction="Forward",
        target_T_fwd=lambda wl: np.ones(wl.size),
        norm_p=2,
        target_fom=1,
    )
    optimizer = ScipyOptimizers(
        max_iter=args.max_iter,
        method="L-BFGS-B",
        scaling_factor=1,
        pgtol=1e-6,
        ftol=1e-4,
        scale_initial_gradient_to=0.25,
    )
    base_script = load_from_lsf(str(base_script_path))
    opt_1550 = Optimization(
        base_script=base_script,
        wavelengths=Wavelengths(start=1500e-9, stop=1600e-9, points=21),
        fom=pass_1550,
        label="T_1550",
        source_name="Source_TE0_1550",
        geometry=geometry,
        optimizer=optimizer,
        use_deps=False,
        hide_fdtd_cad=False,
        plot_history=False,
        store_all_simulations=False,
        save_global_index=True,
        fields_on_cad_only=False,
    )
    opt_2000 = Optimization(
        base_script=base_script,
        wavelengths=Wavelengths(start=1950e-9, stop=2050e-9, points=21),
        fom=pass_2000,
        label="T_2000",
        source_name="Source_TE0_2000",
        geometry=geometry,
        optimizer=optimizer,
        use_deps=False,
        hide_fdtd_cad=False,
        plot_history=False,
        store_all_simulations=False,
        save_global_index=True,
        fields_on_cad_only=False,
    )
    optimization = opt_1550 + opt_2000
    optimization.continuation_max_iter = args.continuation_max_iter
    optimization.run(working_dir=str(output_dir))

    config = vars(args).copy()
    config["output_dir"] = str(output_dir)
    config["base_script"] = str(base_script_path)
    with (output_dir / "run_config.json").open("w", encoding="utf-8") as stream:
        json.dump(config, stream, indent=2, default=str)
    return output_dir


def main() -> None:
    args = build_parser().parse_args()
    output = run(args)
    print(f"TO results written to {output}")


if __name__ == "__main__":
    main()

