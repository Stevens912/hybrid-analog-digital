"""Reusable pieces of the hybrid analog-digital photonic inverse-design workflow.

The package deliberately keeps the simulator-independent algorithmic layer small.
Full-wave evaluation is supplied through a callback, so the same ATD and DBS
implementations can be tested offline and connected to Lumerical FDTD later.
"""

from .atd import (
    ATDDecision,
    ATDResult,
    Objective,
    ObjectiveWithMask,
    ScanOrder,
    analog_to_digital,
)
from .dbs import DBSResult, DBSSweep, direct_binary_search
from .io import (
    load_pattern,
    save_pattern_csv,
    save_pattern_npy,
    validate_binary_pattern,
)
from .metrics import (
    BandSpectrum,
    db_to_power,
    fom1,
    fom2,
    insertion_loss_db,
    power_to_db,
)
from .pipeline import HybridResult, run_hybrid
from .surrogate import SurrogateDeviceObjective

__version__ = "0.2.0"

__all__ = [
    "ATDDecision",
    "ATDResult",
    "BandSpectrum",
    "DBSResult",
    "DBSSweep",
    "HybridResult",
    "Objective",
    "ObjectiveWithMask",
    "ScanOrder",
    "SurrogateDeviceObjective",
    "__version__",
    "analog_to_digital",
    "db_to_power",
    "direct_binary_search",
    "fom1",
    "fom2",
    "insertion_loss_db",
    "load_pattern",
    "power_to_db",
    "run_hybrid",
    "save_pattern_csv",
    "save_pattern_npy",
    "validate_binary_pattern",
]

