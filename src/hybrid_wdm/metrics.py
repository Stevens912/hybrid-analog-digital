"""Objective functions and spectrum summaries used by the paper workflow.

All transmission and crosstalk arguments are linear power ratios.  Convert dB
measurements with :func:`db_to_power` before evaluating a figure of merit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


def _as_vector(values: Any, name: str) -> np.ndarray:
    array = np.asarray(values, dtype=float).reshape(-1)
    if array.size == 0:
        raise ValueError(f"{name} must contain at least one value")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} contains non-finite values")
    return array


def _as_power(values: Any, name: str) -> np.ndarray:
    array = _as_vector(values, name)
    if np.any(array < 0):
        raise ValueError(f"{name} must be non-negative linear power")
    return array


def db_to_power(db: Any) -> np.ndarray:
    """Convert dB values to linear power ratios."""

    return np.power(10.0, np.asarray(db, dtype=float) / 10.0)


def power_to_db(power: Any, floor: float = 1e-30) -> np.ndarray:
    """Convert linear power ratios to dB, applying a numerical floor."""

    if floor <= 0:
        raise ValueError("floor must be positive")
    array = _as_power(power, "power")
    return 10.0 * np.log10(np.maximum(array, floor))


def insertion_loss_db(transmission: Any, floor: float = 1e-30) -> np.ndarray:
    """Return insertion loss in dB from a linear transmission spectrum."""

    return -power_to_db(transmission, floor=floor)


def fom1(transmission_1550: Any, transmission_2000: Any) -> float:
    """Paper FOM1, averaged over the sampled pass-band transmission.

    ``FOM1 = (1 - mean(T_1550)) + (1 - mean(T_2000))``.
    """

    t1550 = _as_power(transmission_1550, "transmission_1550")
    t2000 = _as_power(transmission_2000, "transmission_2000")
    return float((1.0 - np.mean(t1550)) + (1.0 - np.mean(t2000)))


def fom2(
    transmission_1550: Any,
    transmission_2000: Any,
    crosstalk_1550: Any,
    crosstalk_2000: Any,
    crosstalk_weight: float = 3.0,
) -> float:
    """Paper FOM2 with an explicit crosstalk weight.

    The implementation follows the manuscript and assumes crosstalk is a
    positive linear power ratio.  A measured value of -20 dB therefore enters
    as ``db_to_power(-20)``.
    """

    if crosstalk_weight < 0:
        raise ValueError("crosstalk_weight must be non-negative")
    t1550 = _as_power(transmission_1550, "transmission_1550")
    t2000 = _as_power(transmission_2000, "transmission_2000")
    ct1550 = _as_power(crosstalk_1550, "crosstalk_1550")
    ct2000 = _as_power(crosstalk_2000, "crosstalk_2000")
    return float(
        (1.0 - np.mean(t1550))
        + (1.0 - np.mean(t2000))
        + crosstalk_weight * (np.mean(ct1550) + np.mean(ct2000))
    )


@dataclass(frozen=True)
class BandSpectrum:
    """One pass-band spectrum and its unwanted-port spectrum."""

    wavelengths_nm: np.ndarray
    transmission: np.ndarray
    crosstalk: np.ndarray

    def __post_init__(self) -> None:
        wavelengths = _as_vector(self.wavelengths_nm, "wavelengths_nm")
        transmission = _as_power(self.transmission, "transmission")
        crosstalk = _as_power(self.crosstalk, "crosstalk")
        if not (wavelengths.size == transmission.size == crosstalk.size):
            raise ValueError("wavelengths_nm, transmission, and crosstalk must have equal length")
        if wavelengths.size > 1 and np.any(np.diff(wavelengths) <= 0):
            raise ValueError("wavelengths_nm must be strictly increasing")
        object.__setattr__(self, "wavelengths_nm", wavelengths)
        object.__setattr__(self, "transmission", transmission)
        object.__setattr__(self, "crosstalk", crosstalk)

    @property
    def insertion_loss_db(self) -> np.ndarray:
        return insertion_loss_db(self.transmission)

    @property
    def crosstalk_db(self) -> np.ndarray:
        return power_to_db(self.crosstalk)

    def summary(self, il_limit_db: float | None = None, ct_limit_db: float | None = None) -> dict[str, float | bool]:
        """Summarize the measured range and optional pass/fail limits."""

        il = self.insertion_loss_db
        ct = self.crosstalk_db
        result: dict[str, float | bool] = {
            "wavelength_start_nm": float(self.wavelengths_nm[0]),
            "wavelength_stop_nm": float(self.wavelengths_nm[-1]),
            "sample_count": int(self.wavelengths_nm.size),
            "mean_transmission": float(np.mean(self.transmission)),
            "max_insertion_loss_db": float(np.max(il)),
            "min_crosstalk_db": float(np.min(ct)),
            "max_crosstalk_db": float(np.max(ct)),
        }
        if il_limit_db is not None:
            result["insertion_loss_pass"] = bool(np.all(il <= il_limit_db))
        if ct_limit_db is not None:
            result["crosstalk_pass"] = bool(np.all(ct <= ct_limit_db))
        if il_limit_db is not None and ct_limit_db is not None:
            result["band_pass"] = bool(result["insertion_loss_pass"] and result["crosstalk_pass"])
        return result

