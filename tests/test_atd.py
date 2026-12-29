import numpy as np

from hybrid_wdm.atd import analog_to_digital


def test_atd_selects_the_lower_cost_state_in_scan_order() -> None:
    target = np.array([[0, 1], [1, 0]], dtype=np.uint8)

    def objective(pattern: np.ndarray) -> float:
        return float(np.sum(pattern != target))

    result = analog_to_digital(
        analog=np.zeros((4, 4)),
        evaluate=objective,
        block_shape=(2, 2),
        scan_order="row-major",
    )
    assert np.array_equal(result.pattern, target)
    assert len(result.decisions) == 4


def test_random_scan_is_reproducible_with_a_seed() -> None:
    target = np.array([[0, 1], [1, 0]], dtype=np.uint8)
    objective = lambda pattern: float(np.sum(pattern != target))
    one = analog_to_digital(np.zeros((4, 4)), objective, (2, 2), "random", rng=np.random.default_rng(3))
    two = analog_to_digital(np.zeros((4, 4)), objective, (2, 2), "random", rng=np.random.default_rng(3))
    assert np.array_equal(one.pattern, two.pattern)
    assert one.decisions == two.decisions

