"""ADC conversions for the Arduino Uno/Nano divider circuits."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class NTCReading:
    temperature_c: float | None
    resistance_ohm: float | None
    saturated: bool


def adc_max_for_bits(bits: int) -> int:
    if not isinstance(bits, int) or bits < 2 or bits > 16:
        raise ValueError("ADC resolution must be an integer from 2 to 16 bits")
    return (1 << bits) - 1


def ntc_adc_to_reading(
    raw: int | float,
    *,
    bits: int = 10,
    vcc_v: float = 5.0,
    fixed_resistor_ohm: float = 10_000.0,
    r25_ohm: float = 10_000.0,
    beta_k: float = 3950.0,
    t25_c: float = 25.0,
) -> NTCReading:
    """Convert the divider reading for: VCC--Rfixed--ADC--NTC--GND.

    The NTC is the lower leg, so R_NTC = R_fixed * V_ADC / (VCC - V_ADC).
    Endpoint ADC codes are treated as saturation rather than finite temperatures.
    """
    adc_max = adc_max_for_bits(bits)
    if not math.isfinite(float(raw)) or float(raw) != int(raw):
        raise ValueError("ADC value must be a finite integer")
    code = int(raw)
    if code < 0 or code > adc_max:
        raise ValueError(f"ADC value must be between 0 and {adc_max}")
    if vcc_v <= 0 or fixed_resistor_ohm <= 0 or r25_ohm <= 0 or beta_k <= 0:
        raise ValueError("Divider and thermistor parameters must be positive")
    if code == 0 or code == adc_max:
        return NTCReading(None, None, True)

    v_adc = code / adc_max * vcc_v
    resistance = fixed_resistor_ohm * v_adc / (vcc_v - v_adc)
    t25_k = t25_c + 273.15
    temperature_k = 1.0 / (1.0 / t25_k + math.log(resistance / r25_ohm) / beta_k)
    return NTCReading(temperature_k - 273.15, resistance, False)


def ntc_adc_to_celsius(raw: int | float, **kwargs: float | int) -> float | None:
    """Return NTC temperature in Celsius, or None when the ADC is saturated."""
    return ntc_adc_to_reading(raw, **kwargs).temperature_c


def ntc_celsius_to_adc(
    temperature_c: float,
    *,
    bits: int = 10,
    vcc_v: float = 5.0,
    fixed_resistor_ohm: float = 10_000.0,
    r25_ohm: float = 10_000.0,
    beta_k: float = 3950.0,
    t25_c: float = 25.0,
) -> int:
    """Inverse of ntc_adc_to_reading, useful for simulation and calibration tests."""
    if not math.isfinite(temperature_c) or temperature_c <= -273.15:
        raise ValueError("Temperature must be finite and above absolute zero")
    t25_k = t25_c + 273.15
    temperature_k = temperature_c + 273.15
    resistance = r25_ohm * math.exp(beta_k * (1.0 / temperature_k - 1.0 / t25_k))
    fraction = resistance / (fixed_resistor_ohm + resistance)
    adc_max = adc_max_for_bits(bits)
    return max(0, min(adc_max, round(fraction * adc_max)))


def ldr_adc_to_irradiance_proxy(
    raw: int | float,
    *,
    bits: int = 10,
    dark_adc: int = 975,
    bright_adc: int = 125,
    maximum_w_m2: float = 1100.0,
) -> tuple[float, bool]:
    """Map the specified LDR divider to a rough, uncalibrated irradiance proxy.

    Wiring: VCC--fixed resistor--ADC--LDR--GND. Bright light generally lowers
    the LDR resistance and therefore lowers this ADC code. This mapping is not
    a substitute for a calibrated pyranometer or reference irradiance sensor.
    """
    adc_max = adc_max_for_bits(bits)
    if not math.isfinite(float(raw)) or float(raw) != int(raw):
        raise ValueError("ADC value must be a finite integer")
    code = int(raw)
    if code < 0 or code > adc_max:
        raise ValueError(f"ADC value must be between 0 and {adc_max}")
    if not 0 <= bright_adc < dark_adc <= adc_max or maximum_w_m2 <= 0:
        raise ValueError("Invalid LDR mapping endpoints or irradiance proxy maximum")
    saturated = code in (0, adc_max)
    fraction = (dark_adc - code) / (dark_adc - bright_adc)
    return max(0.0, min(maximum_w_m2, fraction * maximum_w_m2)), saturated
