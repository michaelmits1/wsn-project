"""
SHT11 raw-count → physical-unit conversion.

Coefficients from the Sensirion SHT1x datasheet, configured for the TelosB:
  - 14-bit temperature
  - 12-bit humidity
  - 3 V supply rail
"""

# Temperature (linear): T_C = D1 + D2 * raw
_D1 = -39.7
_D2 = 0.01

# Humidity (quadratic + temperature correction)
_C1 = -2.0468
_C2 = 0.0367
_C3 = -1.5955e-6
_T1 = 0.01
_T2 = 0.00008


def temperature_c(raw: int) -> float:
    """Convert 14-bit SHT11 temperature count to degrees Celsius."""
    return _D1 + _D2 * raw


def humidity_pct(raw: int, temp_c: float) -> float:
    """Convert 12-bit SHT11 humidity count to true RH%, given the current temperature."""
    rh_linear = _C1 + _C2 * raw + _C3 * raw * raw
    rh_true = (temp_c - 25.0) * (_T1 + _T2 * raw) + rh_linear
    return max(0.0, min(100.0, rh_true))
