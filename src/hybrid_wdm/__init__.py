"""Reusable pieces of the hybrid analog-digital photonic inverse-design workflow.

The package deliberately keeps the simulator-independent algorithmic layer small.
Full-wave evaluation is supplied through a callback, so the same ATD and DBS
implementations can be tested offline and connected to Lumerical FDTD later.
"""

from .atd import ATDDecision, ATDResult, analog_to_digital
from .dbs import DBSResult, DBSSweep, direct_binary_search
from .metrics import (
    BandSpectrum,
    fom1,
    fom2,
    insertion_loss_db,
    power_to_db,
    db_to_power,
)
from .pipeline import HybridResult, run_hybrid

__version__ = "0.1.0"

__all__ = [
    "ATDDecision",
    "ATDResult",
    "BandSpectrum",
    "DBSResult",
    "DBSSweep",
    "HybridResult",
    "analog_to_digital",
    "db_to_power",
    "direct_binary_search",
    "fom1",
    "fom2",
    "insertion_loss_db",
    "power_to_db",
    "run_hybrid",
    "__version__",
]

