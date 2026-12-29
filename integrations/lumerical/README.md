# Lumerical integration

This directory provides the full-wave entry points for the paper's dual-band device example. The simulator-independent package under `src/hybrid_analog_digital` remains the source of truth for ATD, DBS, objective callbacks, and validation tests.

## Requirements

- Lumerical FDTD with a working Python API
- A compatible `lumopt` installation
- Two local FSP templates for the 1550 nm and 2000 nm bands
- Enough memory and licensed solver capacity for repeated 3-D simulations

Install the repository package before running either entry point.

```bash
python -m pip install -e ".[dev]"
python integrations/lumerical/topology_optimize.py --help
python integrations/lumerical/run_atd_dbs.py --help
```

Set the API path before starting a run.

```powershell
$env:LUMERICAL_API_PATH = 'C:\Program Files\Lumerical\v202\api\python'
```

The exact path depends on the local Lumerical installation. `lumopt` may be shipped with the installation rather than installed from PyPI.

## Topological optimization

```bash
python integrations/lumerical/topology_optimize.py \
  --output-dir runs/to \
  --seed 7 \
  --filter-radius-nm 100 \
  --max-iter 400
```

The script loads the relative `base_device.lsf` in this directory, uses 21 points from 1500 to 1600 nm and 1950 to 2050 nm, and writes the `lumopt` history to the requested directory.

## ATD and DBS

The ATD and DBS runner expects an analog `.npz` or `.npy` array and two templates that contain the waveguides, sources, monitors named `fom1` and `fom2`, and a valid 3-D FDTD region. The analog array is imported as a continuous permittivity background. During ATD, only blocks marked as converted are overlaid by binary 120 nm rectangles. DBS then enables all binary rectangles.

```bash
python integrations/lumerical/run_atd_dbs.py \
  --analog /path/to/parameters_99.npz \
  --array-key eps \
  --template-1550 /path/to/template_1550.fsp \
  --template-2000 /path/to/template_2000.fsp \
  --output-dir runs/atd_dbs \
  --max-sweeps 400 \
  --relative-threshold 0.005
```

Some legacy topology files contain a 151 x 151 endpoint-extended array for a nominal 150 x 150, 20 nm region. The runner crops a single endpoint row or column and records the input path in `run_metadata.json`. It raises an error for any other shape so that a silent reshape cannot change the design.

## Interpretation of the result

The Lumerical adapter reports a scalar FOM2 for the paper example. Recompute the spectra from the monitor arrays before quoting insertion loss, crosstalk, bandwidth, or fabrication robustness. Check the sign convention of the monitor transmission on the installed Lumerical version. The adapter converts a consistently negative monitor array to positive power, then applies the equations in `hybrid_analog_digital.metrics`.

The FSP templates are deliberately external to this release. Keep a checksum and the Lumerical version with every full-wave run.

The binary-state convention in the reference runner is `0` for silicon and `1` for silica. Keep that convention consistent with the material definitions in both FSP templates.

