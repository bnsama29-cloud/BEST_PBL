"""Deterministic NOCT-based PV estimate and illustrative I-V/P-V curves."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class PVEstimate:
    irradiance_proxy_w_m2: float
    ambient_temp_c: float
    cell_temp_est_c: float
    p_est_w: float
    voc_est_v: float
    isc_est_a: float
    relative_efficiency_pct: float


def estimate_pv(
    irradiance_proxy_w_m2: float,
    ambient_temp_c: float,
    *,
    p_stc_w: float = 100.0,
    voc_stc_v: float = 22.0,
    isc_stc_a: float = 5.8,
    noct_c: float = 45.0,
    pmax_temp_coeff_per_c: float = -0.004,
    isc_temp_coeff_per_c: float = 0.0005,
    voc_temp_coeff_per_c: float = -0.003,
) -> PVEstimate:
    """Apply the common NOCT approximation and linear module power derating.

    Irradiance is an input proxy when derived from an LDR; resulting power is
    inferred, not a direct electrical measurement.
    """
    values = (
        irradiance_proxy_w_m2,
        ambient_temp_c,
        p_stc_w,
        voc_stc_v,
        isc_stc_a,
        noct_c,
        pmax_temp_coeff_per_c,
        isc_temp_coeff_per_c,
        voc_temp_coeff_per_c,
    )
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("PV model inputs must be finite")
    if p_stc_w < 0 or voc_stc_v < 0 or isc_stc_a < 0:
        raise ValueError("PV nameplate ratings cannot be negative")
    if noct_c < 0:
        raise ValueError("NOCT must be non-negative")

    irradiance = max(0.0, min(1400.0, irradiance_proxy_w_m2))
    cell_temp = ambient_temp_c + (noct_c - 20.0) * irradiance / 800.0
    p_derate = max(0.0, 1.0 + pmax_temp_coeff_per_c * (cell_temp - 25.0))
    p_est = p_stc_w * irradiance / 1000.0 * p_derate

    if irradiance <= 0:
        voc = 0.0
        isc = 0.0
    else:
        voc_temp_factor = max(0.0, 1.0 + voc_temp_coeff_per_c * (cell_temp - 25.0))
        low_light_factor = max(0.0, 1.0 + 0.025 * math.log(max(irradiance / 1000.0, 1e-6)))
        voc = voc_stc_v * voc_temp_factor * low_light_factor
        isc = isc_stc_a * irradiance / 1000.0 * max(
            0.0, 1.0 + isc_temp_coeff_per_c * (cell_temp - 25.0)
        )
    return PVEstimate(
        irradiance,
        ambient_temp_c,
        cell_temp,
        p_est,
        voc,
        isc,
        100.0 * p_derate,
    )


def iv_pv_curves(
    estimate: PVEstimate,
    *,
    points: int = 101,
    shape_exponent: float = 12.0,
) -> tuple[list[float], list[float], list[float]]:
    """Return voltage, current and power arrays for an illustrative curve.

    The smooth curve shape is an educational approximation, not a measured
    single-diode fit. Its current scale is normalized so the curve peak matches
    the NOCT-derived estimated power.
    """
    if points < 3 or shape_exponent <= 0:
        raise ValueError("At least 3 curve points and a positive shape exponent are required")
    if estimate.voc_est_v <= 0 or estimate.p_est_w <= 0 or estimate.isc_est_a <= 0:
        zeros = [0.0] * points
        return zeros.copy(), zeros.copy(), zeros.copy()
    voltage = [estimate.voc_est_v * index / (points - 1) for index in range(points)]
    current_shape = [
        max(0.0, 1.0 - (value / estimate.voc_est_v) ** shape_exponent)
        for value in voltage
    ]
    unscaled_power = [voltage[index] * current_shape[index] for index in range(points)]
    peak = max(unscaled_power)
    if peak <= 0:
        zeros = [0.0] * points
        return voltage, zeros.copy(), zeros.copy()
    current = [value * estimate.p_est_w / peak for value in current_shape]
    power = [voltage[index] * current[index] for index in range(points)]
    return voltage, current, power
