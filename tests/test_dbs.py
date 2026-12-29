import numpy as np

from hybrid_analog_digital.dbs import direct_binary_search


def test_dbs_reduces_a_binary_hamming_objective() -> None:
    target = np.array([[0, 1], [1, 0]], dtype=np.uint8)

    def objective(pattern: np.ndarray) -> float:
        return float(np.sum(pattern != target))

    result = direct_binary_search(
        initial=np.zeros_like(target),
        evaluate=objective,
        scan_order="column-major",
        max_sweeps=10,
        relative_threshold=0.0,
    )
    assert result.final_cost < result.initial_cost
    assert np.array_equal(result.solution, target)
    assert result.evaluations > 1


def test_dbs_stops_when_a_sweep_makes_no_progress() -> None:
    objective = lambda pattern: 1.0
    result = direct_binary_search(np.zeros((2, 2), dtype=np.uint8), objective, max_sweeps=8)
    assert result.converged is True
    assert len(result.sweeps) == 1
    assert result.sweeps[0].accepted_flips == 0

