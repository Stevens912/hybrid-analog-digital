"""A deterministic offline objective for software-only smoke tests.

This is intentionally a surrogate.  It checks the ATD/DBS implementation and
the repository workflow without pretending to replace a 3-D electromagnetic
solver.  Full-wave claims must be generated with the Lumerical integration.
"""

from __future__ import annotations

import numpy as np

from .metrics import BandSpectrum, fom2


class SurrogateDeviceObjective:
    """A smooth, deterministic two-band objective with a hidden target pattern."""

    def __init__(self, coarse_shape: tuple[int, int] = (25, 25)) -> None:
        if len(coarse_shape) != 2 or min(coarse_shape) <= 0:
            raise ValueError("coarse_shape must contain two positive dimensions")
        self.coarse_shape = tuple(int(value) for value in coarse_shape)
        rows, columns = np.indices(self.coarse_shape)
        phase = 0.41 * rows + 0.29 * columns + 0.17 * rows * columns
        self.target = ((np.sin(phase) + 0.35 * np.cos(0.23 * rows - 0.37 * columns)) > 0).astype(
            np.uint8
        )

    def analog_seed(self, block_shape: tuple[int, int] = (6, 6), seed: int = 0) -> np.ndarray:
        """Create a continuous fine-grid seed for the offline demo."""

        block_rows, block_columns = block_shape
        if block_rows <= 0 or block_columns <= 0:
            raise ValueError("block_shape must contain positive dimensions")
        rng = np.random.default_rng(seed)
        fine = np.repeat(np.repeat(self.target, block_rows, axis=0), block_columns, axis=1).astype(float)
        noise = rng.normal(loc=0.0, scale=0.12, size=fine.shape)
        return np.clip(0.15 + 0.70 * fine + noise, 0.0, 1.0)

    def spectra(self, pattern: np.ndarray) -> tuple[BandSpectrum, BandSpectrum]:
        array = np.asarray(pattern, dtype=float)
        if array.shape != self.coarse_shape:
            raise ValueError(f"pattern has shape {array.shape}, expected {self.coarse_shape}")
        if not np.all(np.isin(array, (0, 1))):
            raise ValueError("pattern must contain only 0 and 1")
        mismatch = float(np.mean(np.abs(array - self.target)))
        similarity = 1.0 - mismatch
        roughness_terms = []
        if array.shape[0] > 1:
            roughness_terms.append(np.mean(np.abs(np.diff(array, axis=0))))
        if array.shape[1] > 1:
            roughness_terms.append(np.mean(np.abs(np.diff(array, axis=1))))
        roughness = float(np.mean(roughness_terms)) if roughness_terms else 0.0
        balance = abs(float(np.mean(array)) - float(np.mean(self.target)))
        coupling_terms = []
        if array.shape[0] > 1:
            coupling_terms.append(np.mean(array[:-1, :] * array[1:, :]))
        if array.shape[1] > 1:
            coupling_terms.append(np.mean(array[:, :-1] * array[:, 1:]))
        coupling = float(np.mean(coupling_terms)) if coupling_terms else 0.0
        quality = np.clip(similarity - 0.12 * roughness - 0.10 * coupling, 0.0, 1.0)

        wl1550 = np.linspace(1500.0, 1600.0, 21)
        wl2000 = np.linspace(1950.0, 2050.0, 21)
        ripple1550 = 0.008 * np.sin((wl1550 - 1500.0) / 100.0 * 2.0 * np.pi)
        ripple2000 = 0.008 * np.cos((wl2000 - 1950.0) / 100.0 * 2.0 * np.pi)
        t1550 = np.clip(0.54 + 0.41 * quality - 0.08 * balance + ripple1550, 0.0, 1.0)
        t2000 = np.clip(0.58 + 0.36 * quality - 0.06 * balance + ripple2000, 0.0, 1.0)
        ct1550 = np.clip(0.06 * (1.0 - quality) + 0.01 * roughness + 0.005 * np.abs(ripple1550), 0.0, 1.0)
        ct2000 = np.clip(0.05 * (1.0 - quality) + 0.008 * roughness + 0.005 * np.abs(ripple2000), 0.0, 1.0)
        return (
            BandSpectrum(wl1550, t1550, ct1550),
            BandSpectrum(wl2000, t2000, ct2000),
        )

    def __call__(self, pattern: np.ndarray) -> float:
        band1550, band2000 = self.spectra(pattern)
        return fom2(
            band1550.transmission,
            band2000.transmission,
            band1550.crosstalk,
            band2000.crosstalk,
        )

