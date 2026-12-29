import numpy as np

from hybrid_analog_digital.atd import analog_to_digital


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


def test_atd_can_expose_the_converted_mask_to_a_full_wave_callback() -> None:
    target = np.array([[0, 1], [1, 0]], dtype=np.uint8)
    seen_masks = []

    def objective(pattern: np.ndarray, converted: np.ndarray) -> float:
        seen_masks.append(converted.copy())
        return float(np.sum(pattern != target))

    result = analog_to_digital(
        analog=np.zeros((4, 4)),
        evaluate=lambda pattern: float(np.sum(pattern != target)),
        evaluate_with_mask=objective,
        block_shape=(2, 2),
    )
    assert np.array_equal(result.pattern, target)
    assert len(seen_masks) == 8
    assert np.array_equal(seen_masks[0], np.zeros((2, 2), dtype=bool))
    assert int(np.sum(seen_masks[-1])) == 3

