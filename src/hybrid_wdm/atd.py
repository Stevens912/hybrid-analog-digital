"""Simulator-independent analog-to-digital conversion."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal

import numpy as np

ScanOrder = Literal["row-major", "column-major", "random"]
Objective = Callable[[np.ndarray], float]


@dataclass(frozen=True)
class ATDDecision:
    """The two candidate scores and chosen material state for one block."""

    row: int
    column: int
    score_zero: float
    score_one: float
    selected: int


@dataclass(frozen=True)
class ATDResult:
    """Result of the sequential block-wise ATD conversion."""

    pattern: np.ndarray
    decisions: tuple[ATDDecision, ...]


def scan_indices(shape: tuple[int, int], scan_order: ScanOrder, rng: np.random.Generator | None = None) -> list[tuple[int, int]]:
    """Return block coordinates in a deterministic or randomized scan order."""

    rows, columns = shape
    if rows <= 0 or columns <= 0:
        raise ValueError("shape must contain positive dimensions")
    if scan_order not in {"row-major", "column-major", "random"}:
        raise ValueError(f"unknown scan order: {scan_order}")
    if scan_order == "row-major":
        return [(row, column) for row in range(rows) for column in range(columns)]
    if scan_order == "column-major":
        return [(row, column) for column in range(columns) for row in range(rows)]
    generator = rng if rng is not None else np.random.default_rng()
    order = generator.permutation(rows * columns)
    return [(int(index // columns), int(index % columns)) for index in order]


def _validate_initial(initial: np.ndarray | None, shape: tuple[int, int]) -> np.ndarray:
    if initial is None:
        return np.zeros(shape, dtype=np.uint8)
    array = np.asarray(initial)
    if array.shape != shape:
        raise ValueError(f"initial pattern has shape {array.shape}, expected {shape}")
    if not np.all(np.isin(array, (0, 1))):
        raise ValueError("initial pattern must contain only 0 and 1")
    return array.astype(np.uint8, copy=True)


def analog_to_digital(
    analog: np.ndarray,
    evaluate: Objective,
    block_shape: tuple[int, int],
    scan_order: ScanOrder = "row-major",
    initial: np.ndarray | None = None,
    rng: np.random.Generator | None = None,
) -> ATDResult:
    """Convert a fine analog grid into coarse binary blocks.

    The callback receives the full current coarse pattern and must return a
    scalar cost where lower is better.  For each block, the two material states
    are evaluated against the current state of all previously converted blocks.
    This mirrors the sequential ATD procedure in the paper.

    The analog array determines the fine-grid dimensions and block count.  The
    simulator callback remains responsible for mapping the coarse pattern into
    an electromagnetic model, which keeps this function independent of a
    particular FDTD package.
    """

    analog_array = np.asarray(analog, dtype=float)
    if analog_array.ndim != 2:
        raise ValueError("analog must be a two-dimensional array")
    if not np.all(np.isfinite(analog_array)):
        raise ValueError("analog contains non-finite values")
    block_rows, block_columns = block_shape
    if block_rows <= 0 or block_columns <= 0:
        raise ValueError("block_shape must contain positive dimensions")
    fine_rows, fine_columns = analog_array.shape
    if fine_rows % block_rows or fine_columns % block_columns:
        raise ValueError(
            f"analog shape {analog_array.shape} is not divisible by block_shape {block_shape}"
        )
    coarse_shape = (fine_rows // block_rows, fine_columns // block_columns)
    pattern = _validate_initial(initial, coarse_shape)
    decisions: list[ATDDecision] = []

    for row, column in scan_indices(coarse_shape, scan_order, rng=rng):
        candidate_zero = pattern.copy()
        candidate_zero[row, column] = 0
        candidate_one = pattern.copy()
        candidate_one[row, column] = 1
        score_zero = float(evaluate(candidate_zero))
        score_one = float(evaluate(candidate_one))
        if not np.isfinite(score_zero) or not np.isfinite(score_one):
            raise ValueError("evaluate returned a non-finite ATD score")
        selected = 0 if score_zero <= score_one else 1
        pattern[row, column] = selected
        decisions.append(
            ATDDecision(
                row=row,
                column=column,
                score_zero=score_zero,
                score_one=score_one,
                selected=selected,
            )
        )
    return ATDResult(pattern=pattern, decisions=tuple(decisions))

