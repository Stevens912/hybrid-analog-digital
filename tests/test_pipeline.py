import numpy as np

from hybrid_analog_digital.pipeline import run_hybrid


def test_pipeline_connects_atd_to_dbs() -> None:
    target = np.array([[0, 1], [1, 0]], dtype=np.uint8)

    def objective(pattern: np.ndarray) -> float:
        return float(np.sum(pattern != target))

    result = run_hybrid(
        analog=np.zeros((4, 4)),
        evaluate=objective,
        block_shape=(2, 2),
        dbs_max_sweeps=4,
        seed=0,
    )
    assert np.array_equal(result.atd.pattern, target)
    assert np.array_equal(result.dbs.solution, target)

