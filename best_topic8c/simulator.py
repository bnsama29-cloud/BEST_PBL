"""Deterministic, hardware-free source for dashboard demonstrations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math

from .sensors import ntc_celsius_to_adc


class OfflineSimulator:
    def __init__(self, config: dict, *, sample_period_s: int = 10) -> None:
        self.config = config
        self.sample_period_s = sample_period_s
        self.index = 0

    def next_packet(self) -> dict[str, float | int | str]:
        """Return one deterministic daylight cycle sample and advance logical time."""
        phase = (self.index % 360) / 360.0
        daylight = max(0.0, math.sin(math.pi * phase))
        irradiance_target = 900.0 * daylight
        sensor_cfg = self.config["sensors"]
        adc_max = (1 << int(self.config["adc"]["bits"])) - 1
        ldr = round(
            int(sensor_cfg["ldr_dark_adc"])
            - irradiance_target
            / float(sensor_cfg["irradiance_proxy_max_w_m2"])
            * (int(sensor_cfg["ldr_dark_adc"]) - int(sensor_cfg["ldr_bright_adc"]))
        )
        ldr = max(0, min(adc_max, ldr))
        ambient = 24.0 + 3.0 * math.sin(2.0 * math.pi * phase)
        proxy = max(
            0.0,
            min(
                float(sensor_cfg["irradiance_proxy_max_w_m2"]),
                (int(sensor_cfg["ldr_dark_adc"]) - ldr)
                / (int(sensor_cfg["ldr_dark_adc"]) - int(sensor_cfg["ldr_bright_adc"]))
                * float(sensor_cfg["irradiance_proxy_max_w_m2"]),
            ),
        )
        noct = float(self.config["pv_module"]["noct_c"])
        cell_temp = ambient + (noct - 20.0) * proxy / 800.0
        # A backsheet sensor normally lags/is cooler than the cell estimate.
        module_temp = cell_temp - 3.0 + 0.6 * math.sin(phase * 4.0 * math.pi)
        ntc = ntc_celsius_to_adc(
            module_temp,
            bits=int(self.config["adc"]["bits"]),
            vcc_v=float(self.config["adc"]["vcc_v"]),
            fixed_resistor_ohm=float(sensor_cfg["ntc_fixed_resistor_ohm"]),
            r25_ohm=float(sensor_cfg["ntc_r25_ohm"]),
            beta_k=float(sensor_cfg["ntc_beta_k"]),
            t25_c=float(sensor_cfg["ntc_t25_c"]),
        )
        timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(
            seconds=self.index * self.sample_period_s
        )
        pv_cfg = self.config["pv_module"]
        packet = {
            "timestamp": timestamp.isoformat(),
            "ldr_adc": ldr,
            "ntc_adc": ntc,
            "ambient_temp_c": round(ambient, 2),
        }
        self.index += 1
        return packet
