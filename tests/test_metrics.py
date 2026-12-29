import numpy as np

from hybrid_analog_digital.metrics import (
    BandSpectrum,
    db_to_power,
    fom1,
    fom2,
    insertion_loss_db,
)


def test_fom_formulas_use_linear_power_means() -> None:
    t1550 = np.array([0.8, 0.9])
    t2000 = np.array([0.7, 0.9])
    ct1550 = db_to_power([-20.0, -20.0])
    ct2000 = db_to_power([-30.0, -30.0])
    assert np.isclose(fom1(t1550, t2000), 0.35)
    expected = 0.35 + 3.0 * (db_to_power(-20.0) + db_to_power(-30.0))
    assert np.isclose(fom2(t1550, t2000, ct1550, ct2000), expected)


def test_band_summary_reports_limits() -> None:
    band = BandSpectrum(
        wavelengths_nm=np.array([1500.0, 1550.0, 1600.0]),
        transmission=np.array([0.9, 0.8, 0.9]),
        crosstalk=db_to_power([-20.0, -19.0, -20.0]),
    )
    summary = band.summary(il_limit_db=1.2, ct_limit_db=-17.7)
    assert summary["insertion_loss_pass"] is True
    assert summary["crosstalk_pass"] is True
    assert np.isclose(insertion_loss_db([0.8])[0], -10.0 * np.log10(0.8))

