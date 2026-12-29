import numpy as np

from hybrid_analog_digital import load_pattern, save_pattern_csv, save_pattern_npy


def test_pattern_io_round_trip_for_csv_and_npy(tmp_path) -> None:
    pattern = np.array([[0, 1], [1, 0]], dtype=np.uint8)
    csv_path = tmp_path / "pattern.csv"
    npy_path = tmp_path / "pattern.npy"

    save_pattern_csv(pattern, csv_path)
    save_pattern_npy(pattern, npy_path)

    assert np.array_equal(load_pattern(csv_path), pattern)
    assert np.array_equal(load_pattern(npy_path), pattern)


def test_pattern_io_reconstructs_a_square_vector(tmp_path) -> None:
    path = tmp_path / "flat.npy"
    np.save(path, np.array([0, 1, 1, 0], dtype=np.uint8))

    assert np.array_equal(load_pattern(path), np.array([[0, 1], [1, 0]], dtype=np.uint8))
