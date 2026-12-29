import numpy as np

from hybrid_analog_digital import SurrogateDeviceObjective


def test_surrogate_is_deterministic_for_a_fixed_seed() -> None:
    objective = SurrogateDeviceObjective(coarse_shape=(3, 3))
    first = objective.analog_seed(block_shape=(2, 2), seed=5)
    second = objective.analog_seed(block_shape=(2, 2), seed=5)

    assert np.array_equal(first, second)
    assert first.shape == (6, 6)


def test_surrogate_returns_two_well_formed_bands() -> None:
    objective = SurrogateDeviceObjective(coarse_shape=(3, 3))
    band1550, band2000 = objective.spectra(np.zeros((3, 3), dtype=np.uint8))

    assert band1550.wavelengths_nm.size == 21
    assert band2000.wavelengths_nm.size == 21
    assert np.all(band1550.transmission >= 0)
    assert np.all(band2000.crosstalk >= 0)
