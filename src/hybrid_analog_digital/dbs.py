"""Direct binary search for a callback-defined photonic objective."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import numpy as np

from .atd import scan_indices

ScanOrder = Literal["row-major", "column-major", "random"]
Objective = Callable[[np.ndarray], float]


@dataclass(frozen=True)
class DBSSweep:
    """Summary of one complete pixel sweep."""

    sweep: int
    cost_before: float
    cost_after: float
    relative_improvement: float
    accepted_flips: int


@dataclass(frozen=True)
class DBSResult:
    """Final pattern, convergence trace, and evaluation count."""

    solution: np.ndarray
    initial_cost: float
    final_cost: float
    sweeps: tuple[DBSSweep, ...]
    evaluations: int
    converged: bool


def direct_binary_search(
    initial: np.ndarray,
    evaluate: Objective,
    scan_order: ScanOrder = "column-major",
    max_sweeps: int = 400,
    relative_threshold: float = 0.005,
    rng: np.random.Generator | None = None,
    callback: Callable[[DBSSweep, np.ndarray], None] | None = None,
) -> DBSResult:
    """Greedily flip pixels that reduce the objective.

    A sweep visits every pixel once.  The algorithm stops when the relative
    improvement in a complete sweep is at most ``relative_threshold``.  The
    paper uses a 0.5% threshold, represented by the default ``0.005``.
    """

    pattern = np.asarray(initial)
    if pattern.ndim != 2:
        raise ValueError("initial must be a two-dimensional array")
    if not np.all(np.isin(pattern, (0, 1))):
        raise ValueError("initial must contain only 0 and 1")
    if max_sweeps < 1:
        raise ValueError("max_sweeps must be at least one")
    if relative_threshold < 0:
        raise ValueError("relative_threshold must be non-negative")
    pattern = pattern.astype(np.uint8, copy=True)
    current_cost = float(evaluate(pattern))
    if not np.isfinite(current_cost):
        raise ValueError("evaluate returned a non-finite initial cost")
    initial_cost = current_cost
    evaluations = 1
    history: list[DBSSweep] = []
    converged = False

    for sweep in range(1, max_sweeps + 1):
        cost_before = current_cost
        accepted = 0
        for row, column in scan_indices(pattern.shape, scan_order, rng=rng):
            candidate = pattern.copy()
            candidate[row, column] = 1 - candidate[row, column]
            candidate_cost = float(evaluate(candidate))
            evaluations += 1
            if not np.isfinite(candidate_cost):
                raise ValueError("evaluate returned a non-finite DBS cost")
            if candidate_cost < current_cost:
                pattern = candidate
                current_cost = candidate_cost
                accepted += 1
        denominator = max(abs(cost_before), np.finfo(float).eps)
        relative_improvement = max(0.0, (cost_before - current_cost) / denominator)
        record = DBSSweep(
            sweep=sweep,
            cost_before=cost_before,
            cost_after=current_cost,
            relative_improvement=relative_improvement,
            accepted_flips=accepted,
        )
        history.append(record)
        if callback is not None:
            callback(record, pattern.copy())
        if relative_improvement <= relative_threshold:
            converged = True
            break

    return DBSResult(
        solution=pattern,
        initial_cost=initial_cost,
        final_cost=current_cost,
        sweeps=tuple(history),
        evaluations=evaluations,
        converged=converged,
    )

