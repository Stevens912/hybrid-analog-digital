"""Composition of ATD and DBS into one reusable pipeline."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .atd import ATDResult, ObjectiveWithMask, ScanOrder, analog_to_digital
from .atd import Objective as ATDObjective
from .dbs import DBSResult, direct_binary_search


@dataclass(frozen=True)
class HybridResult:
    """ATD output followed by the DBS refinement result."""

    atd: ATDResult
    dbs: DBSResult


def run_hybrid(
    analog: np.ndarray,
    evaluate: ATDObjective,
    block_shape: tuple[int, int],
    atd_scan_order: ScanOrder = "row-major",
    dbs_scan_order: ScanOrder = "column-major",
    dbs_max_sweeps: int = 400,
    dbs_relative_threshold: float = 0.005,
    initial_binary: np.ndarray | None = None,
    seed: int | None = 0,
    evaluate_atd: ObjectiveWithMask | None = None,
) -> HybridResult:
    """Run sequential ATD and DBS against the same simulator callback.

    ``evaluate`` must return a finite scalar cost where lower is better. The
    analog array is partitioned into ``block_shape`` blocks, so both analog
    dimensions must be divisible by the corresponding block dimension. When a
    full-wave objective needs the unconverted analog background during ATD,
    pass a two-argument callback through ``evaluate_atd``.
    """

    rng = np.random.default_rng(seed)
    atd = analog_to_digital(
        analog=analog,
        evaluate=evaluate,
        block_shape=block_shape,
        scan_order=atd_scan_order,
        initial=initial_binary,
        rng=rng,
        evaluate_with_mask=evaluate_atd,
    )
    dbs = direct_binary_search(
        initial=atd.pattern,
        evaluate=evaluate,
        scan_order=dbs_scan_order,
        max_sweeps=dbs_max_sweeps,
        relative_threshold=dbs_relative_threshold,
        rng=rng,
    )
    return HybridResult(atd=atd, dbs=dbs)

