# Contributing

Contributions should preserve the separation between simulator-independent code and full-wave adapters.

## Before opening a pull request

1. Install the development extras with `python -m pip install -e ".[dev]"`.
2. Run `python -m ruff check --no-cache src tests examples integrations scripts`.
3. Run `python scripts/validate_release.py`.
4. Run `python examples/minimal_custom_objective.py` when changing the public API.
5. Keep new tests independent of Lumerical so that CI can run them.
6. Document the simulator, mesh, material indices, wavelength grid, and random seed when adding a full-wave result.
7. State whether a result is a calculation, a surrogate smoke test, a native FDTD run, or an experiment.

Large FSP files, raw oscilloscope captures, and generated optimization histories belong in an external data release with a stable identifier. They should not be committed to the source repository by default.

