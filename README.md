# Hybrid Analog-Digital Inverse Design

[![CI](https://github.com/Stevens912/hybrid-analog-digital/actions/workflows/tests.yml/badge.svg)](https://github.com/Stevens912/hybrid-analog-digital/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Paper DOI](https://img.shields.io/badge/DOI-10.1109%2FJLT.2024.3386668-blue.svg)](https://doi.org/10.1109/JLT.2024.3386668)

![Hybrid Analog-Digital workflow](docs/algorithm_overview.svg)

Simulator-agnostic Python components for photonic topology optimization. The framework converts a continuous analog layout into manufacturable binary pixels with analog-to-digital conversion (ATD), then refines the pattern with direct binary search (DBS). A simulator-defined objective keeps the same core usable for wavelength filters, splitters, mode converters, polarization devices, and other binary photonic structures. The supplied paper case is a compact silicon wavelength (de)multiplexer for the 1.55 and 2 um bands.

The reusable core is independent of any one device or full-wave solver. Lumerical is provided as one adapter, while another solver can be connected through the same objective callback.

The simulator-independent package supports Python 3.10 and newer. NumPy is the only runtime dependency.

The release has two execution levels.

1. The simulator-independent ATD, DBS, objective, and metric code runs with Python and NumPy.
2. The full-wave adapter connects the same algorithm to Lumerical FDTD and `lumopt` when those tools are available.

The software-only path is a deterministic smoke test. Its surrogate objective checks the implementation and the data flow. It does not establish an electromagnetic result.

## Quick start

Install the latest repository version directly from GitHub.

```bash
python -m pip install "git+https://github.com/Stevens912/hybrid-analog-digital.git"
hybrid-analog-digital-demo
```

The installed demo is a deterministic software-only smoke test. It writes a final binary pattern and `metrics.json` under `outputs/offline_demo`.
If Windows reports that the command is not found, run `python -m hybrid_analog_digital.demo` or add the Python `Scripts` directory to `PATH`.

For development from a clone, use an editable install.

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# Linux or macOS
# source .venv/bin/activate

python -m pip install -e ".[dev]"
python examples/offline_demo.py
python -m pytest
```

The source-checkout demo is also available as `python examples/offline_demo.py`.

## Use a custom objective

The reusable API only needs three inputs. Provide a continuous analog array, a block size that maps it to binary pixels, and an objective callback. The callback receives a two-dimensional binary array and returns a finite scalar where lower is better.

```python
import numpy as np
from hybrid_analog_digital import run_hybrid

target = np.array([[0, 1], [1, 0]], dtype=np.uint8)
analog = np.repeat(np.repeat(target, 2, axis=0), 2, axis=1).astype(float)

def objective(pattern):
    return float(np.mean((pattern - target) ** 2))

result = run_hybrid(
    analog=analog,
    evaluate=objective,
    block_shape=(2, 2),
    dbs_max_sweeps=4,
    seed=0,
)
binary_pattern = result.dbs.solution
```

The same example is available as [`examples/minimal_custom_objective.py`](examples/minimal_custom_objective.py).

`result.atd.pattern` is the binary pattern after analog-to-digital conversion. `result.dbs.solution` is the final DBS pattern. `result.dbs.sweeps` contains per-sweep costs, accepted flips, and convergence information.

## API map

| Need | Import |
| --- | --- |
| Hybrid ATD plus DBS | `from hybrid_analog_digital import run_hybrid` |
| Standalone ATD | `from hybrid_analog_digital import analog_to_digital` |
| Standalone DBS | `from hybrid_analog_digital import direct_binary_search` |
| Paper FOM1 and FOM2 | `from hybrid_analog_digital import fom1, fom2` |
| Pattern loading and saving | `from hybrid_analog_digital import load_pattern, save_pattern_csv, save_pattern_npy` |
| Offline smoke-test objective | `from hybrid_analog_digital import SurrogateDeviceObjective` |

## Algorithm

The workflow follows the three stages described in the supplied manuscript.

1. Topological optimization uses a continuous 20 nm grid and an adjoint gradient supplied by a full-wave solver.
2. Analog-to-digital conversion visits each 120 nm block and compares the two material states with the current objective. The reference configuration uses row-major scanning.
3. Direct binary search flips one binary pixel at a time when the objective decreases. Column-major scanning and a 0.5% relative convergence threshold are the reference settings.

The paper defines the two objective functions with linear power ratios,

```text
FOM1 = (1 - mean(T1550)) + (1 - mean(T2000))
FOM2 = FOM1 + 3 * (mean(CT1550) + mean(CT2000))
```

The `hybrid_analog_digital.metrics` module implements these paper-specific equations and converts measured dB values before evaluation. The ATD, DBS, and pipeline modules are objective-agnostic.

## Reference configuration

The manuscript describes a 220 nm SOI device with a 3 x 3 um2 design region, 120 nm digital pixels, 100 nm filter radius, and 21 wavelength samples per band. The complete parameter record is in [`configs/reference_3x3.json`](configs/reference_3x3.json).

Two 25 x 25 patterns are included as text data. They were extracted from the 3 x 3 um archive branch so that a reader can inspect the material-state convention without opening a proprietary file.

## Full-wave Lumerical route

See [`integrations/lumerical/README.md`](integrations/lumerical/README.md). The route requires a licensed Lumerical FDTD installation, its Python API, a compatible `lumopt`, and two local FSP templates. The release contains a relative-path topology script and a callback-based ATD plus DBS runner. The FSP templates are kept out of this repository because they are large binary project files and may contain local or licensed assets.

```bash
python integrations/lumerical/topology_optimize.py --output-dir runs/to
python integrations/lumerical/run_atd_dbs.py \
  --analog /path/to/parameters_99.npz \
  --template-1550 /path/to/template_1550.fsp \
  --template-2000 /path/to/template_2000.fsp \
  --output-dir runs/atd_dbs
```

The adapter accepts a simulator callback at the objective boundary. This makes it possible to replace Lumerical with another full-wave solver while keeping the ATD and DBS implementations unchanged.

## Validation status

The continuous integration workflow validates the objective equations, scan-order determinism, ATD decisions, DBS convergence, and the end-to-end software pipeline. Native FDTD runs and measured spectra require the external tools and data described in [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

The repository keeps those evidence levels separate.

| Layer | Current status |
| --- | --- |
| Objective equations and unit conversions | Automated tests |
| ATD and DBS algorithm logic | Automated tests and offline demo |
| 3-D topology optimization | Lumerical adapter, external run required |
| Simulated transmission spectrum | External FDTD run required |
| Fabricated spectrum and BER curves | Manuscript evidence, raw measurement chain required for re-analysis |

## Source and reproducibility notes

The original archive contains exploratory runs, duplicate scripts, absolute Windows paths, and several grid variants. [`ARCHIVE_MAP.md`](ARCHIVE_MAP.md) records which files were used as the reference for this release. [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) records known discrepancies between the manuscript and the legacy scripts, along with a validation plan.

## Citation

Please cite this software and the associated paper. A machine-readable citation is provided in [`CITATION.cff`](CITATION.cff). The paper is X. Deng et al., “Inverse Design of a Wavelength (De)Multiplexer for 1.55- and 2-μm Wavebands by Using a Hybrid Analog-Digital Method,” *Journal of Lightwave Technology*, vol. 42, no. 15, pp. 5231–5240, 2024, doi: [10.1109/JLT.2024.3386668](https://doi.org/10.1109/JLT.2024.3386668).

## License

This repository is released under the MIT License. See [`LICENSE`](LICENSE) for the complete terms. The license covers the source files in this repository. Lumerical projects, proprietary simulator assets, raw measurements, and other third-party materials are excluded unless their own rights permit redistribution.

