# Reproducibility and validation plan

This document records what can be checked from the cleaned source, what requires a native simulator, and which legacy details need an explicit decision before a numerical reproduction is claimed.

## Evidence levels

### Observation from the supplied manuscript

The manuscript describes a hybrid analog-digital workflow with three stages.

- Topological optimization uses a 20 nm analog grid and a 100 nm filter radius.
- Analog-to-digital conversion produces 120 nm binary pixels from the continuous design while the unvisited region retains the analog pattern.
- The reported reference scan is row-by-row for ATD. DBS experiments compare random, row-by-row, and column-by-column orders, with column-by-column presented as the best example.
- The reported DBS convergence threshold is 0.5%.
- FOM1 contains the two pass-port transmissions. FOM2 adds three times the two crosstalk terms.
- The device footprint is 3 x 3 um2 on a 220 nm SOI platform.

The same manuscript reports measured insertion-loss and crosstalk ranges below.

| Band | Reported measured insertion loss | Reported measured crosstalk | Reported data-rate experiment |
| --- | --- | --- | --- |
| 1.55 um | 0.8 to 1.2 dB over 1500 to 1600 nm | below -17.7 dB | 138 Gbps at 1550 nm |
| 2 um | 0.67 to 0.9 dB over 1950 to 2050 nm | below -16.4 dB | 84 Gbps at 2004 nm |

These are manuscript claims. They become computationally reproduced only after the supplied spectra, templates, mesh settings, and measurement data are re-run or independently re-analyzed.

## What this release validates locally

The CI tests exercise the following.

1. FOM1, FOM2, dB conversion, and insertion-loss conversion.
2. Row-major, column-major, and seeded random scan orders.
3. Sequential ATD decisions with a callback-defined cost.
4. Greedy DBS flips, relative convergence, and evaluation accounting.
5. The end-to-end ATD to DBS pipeline.
6. A deterministic software-only surrogate demo.

The surrogate is useful for software regression. It carries no claim about Maxwell-equation accuracy or fabrication performance.

## Native FDTD validation ladder

Run these checks on a machine with Lumerical FDTD, its Python API, a compatible `lumopt`, and the local FSP templates.

### 1. Geometry and grid

- Confirm the design region is 3 x 3 um2.
- Confirm the SOI thickness is 220 nm.
- Confirm the analog grid is 20 nm and the digital grid is 120 nm.
- Confirm the two output waveguides are separated by 1.2 um center-to-center.
- Save the effective material-state pattern and its SHA-256 hash.

### 2. Objective and port mapping

- Verify that `fom1` is the 1.55 um pass port and `fom2` is the 2 um pass port for the relevant source.
- Record the sign convention returned by the Lumerical transmission monitor. Convert to positive linear power before applying FOM1 or FOM2.
- Recompute both FOMs from the 21 sampled values and compare them with the optimizer log.

### 3. Algorithm stages

- Run TO with a fixed seed and record the continuous parameter array.
- Run ATD with row-major scanning and record the two candidate scores for every block.
- Run DBS with column-major scanning, a 0.005 relative threshold, and the same starting pattern.
- Check that every accepted flip lowers the scalar objective and that the final sweep meets the stopping rule.
- Repeat with random and row-major DBS scans if a scan-order comparison is being reported.

### 4. Spectrum and fabrication checks

- Evaluate the final GDS or pixel pattern on the 1500 to 1600 nm and 1950 to 2050 nm grids.
- Report the maximum insertion loss and worst crosstalk across the complete 100 nm intervals.
- Sweep a stated corner-rounding radius and etch bias. Record the geometry transformation and mesh for each point.
- Compare the simulated pattern, the exported GDS, and the SEM image at the same orientation.

### 5. Experimental checks

- Re-analyze the measured spectra with the same wavelength axes and port normalization.
- Recompute the BER curves from the raw waveform or preserve the original DSP settings and threshold definition.
- Keep optical insertion loss, crosstalk, extinction ratio, BER threshold, and data rate as separate metrics.

## Legacy discrepancies that affect a direct reproduction

The archive is a working directory rather than a single frozen release. The following points need to stay visible.

1. The root `Topological_Optimization/WDM.py` uses a 3.6 x 3.0 um region. The 3 x 3 reference is under `3x3-new-not-orginal_only_for_T`.
2. Several legacy scripts label the second band `1980` and use 1930 to 2030 nm, while the manuscript describes a 2 um band over 1950 to 2050 nm and reports an experiment at 2004 nm. The cleaned reference configuration follows the stated 2000 nm band. A reproduction should record which convention was used.
3. The legacy LSF source declarations contain a `3550e-9` center-wavelength literal. The release LSF uses explicit 1550 nm and 2000 nm source centers. The result should be checked with the actual `lumopt` source override behavior before comparing numbers.
4. The legacy topology arrays include an extra endpoint in some `parameters_*.npz` files, producing 151 x 151 arrays for a nominal 150 x 150, 20 nm grid. The Lumerical runner therefore documents endpoint cropping instead of silently reshaping.
5. The manuscript PDF supplied in the archive contains a placeholder manuscript-ID line. A final public citation should use the accepted bibliographic record and DOI when available.

## Acceptance criteria for a public numerical reproduction

A release should only advertise a full numerical reproduction after all of the following are archived.

- The exact Lumerical version, `lumopt` commit, and Python environment.
- The two FSP templates or a stable external data identifier.
- The initial seed, random seed, wavelength arrays, mesh settings, and material indices.
- The TO, ATD, and DBS logs, including every accepted flip and objective value.
- The final binary pattern or GDS file with a hash.
- The recomputed simulated spectrum and the measured spectrum with their axes and normalization.
- The boundary between simulated evidence and experimental evidence in the README.

