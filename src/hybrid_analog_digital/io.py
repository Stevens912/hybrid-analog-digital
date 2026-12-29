"""Small, text-friendly pattern I/O helpers."""

from __future__ import annotations

from pathlib import Path

import numpy as np


def validate_binary_pattern(pattern: np.ndarray) -> np.ndarray:
    array = np.asarray(pattern)
    if array.ndim != 2:
        raise ValueError("pattern must be two-dimensional")
    if not np.all(np.isin(array, (0, 1))):
        raise ValueError("pattern must contain only 0 and 1")
    return array.astype(np.uint8, copy=False)


def save_pattern_csv(pattern: np.ndarray, path: str | Path) -> None:
    array = validate_binary_pattern(pattern)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(destination, array, fmt="%d", delimiter=",")


def save_pattern_npy(pattern: np.ndarray, path: str | Path) -> None:
    array = validate_binary_pattern(pattern)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    np.save(destination, array)


def load_pattern(path: str | Path, array_key: str | None = None) -> np.ndarray:
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix in {".csv", ".txt"}:
        array = np.loadtxt(source, delimiter="," if suffix == ".csv" else None)
    elif suffix == ".npy":
        array = np.load(source, allow_pickle=False)
    elif suffix == ".npz":
        with np.load(source, allow_pickle=False) as archive:
            key = array_key or ("initial_DBS" if "initial_DBS" in archive.files else archive.files[0])
            if key not in archive.files:
                raise KeyError(f"{key!r} not found in {source}")
            array = archive[key]
    else:
        raise ValueError(f"unsupported pattern file type: {source.suffix}")
    array = np.asarray(array)
    if array.ndim == 1:
        side = round(float(np.sqrt(array.size)))
        if side * side != array.size:
            raise ValueError("one-dimensional pattern length is not a perfect square")
        array = array.reshape(side, side)
    return validate_binary_pattern(array)

