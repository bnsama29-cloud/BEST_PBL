"""Packet validation, sample processing, and optional serial line reading."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any

from .anomaly import HysteresisResidualDetector, OverheatDetector
from .pv_model import estimate_pv
from .sensors import ldr_adc_to_irradiance_proxy, ntc_adc_to_reading


def parse_serial_line(line: str | bytes) -> dict[str, Any] | None:
    """Parse one JSON object line; return None for malformed/non-object records."""
    try:
        text = line.decode("utf-8", errors="strict") if isinstance(line, bytes) else line
        packet = json.loads(text.strip())
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        return None
    return packet if isinstance(packet, dict) else None


def _finite_number(packet: dict[str, Any], key: str, default: float | None = None) -> float:
    value = packet.get(key, default)
    if value is None or isinstance(value, bool):
        raise ValueError(f"Missing or invalid field: {key}")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric field: {key}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Invalid numeric field: {key}")
    return number


def process_packet(
    packet: dict[str, Any],
    config: dict[str, Any],
    detector: HysteresisResidualDetector,
    overheat_detector: OverheatDetector,
    *,
    source: str = "serial",
    ambient_temp_c: float = 25.0,
) -> dict[str, Any]:
    """Validate sensor data and produce model estimates and residual status."""
    if not isinstance(packet, dict):
        raise ValueError("Packet must be a JSON object")
    adc_cfg = config["adc"]
    sensor_cfg = config["sensors"]
    pv_cfg = config["pv_module"]
    bits = int(adc_cfg["bits"])
    ldr_raw = int(_finite_number(packet, "ldr_adc"))
    ntc_raw = int(_finite_number(packet, "ntc_adc"))
    ambient = _finite_number(packet, "ambient_temp_c", ambient_temp_c)
    irradiance, ldr_saturated = ldr_adc_to_irradiance_proxy(
        ldr_raw,
        bits=bits,
        dark_adc=int(sensor_cfg["ldr_dark_adc"]),
        bright_adc=int(sensor_cfg["ldr_bright_adc"]),
        maximum_w_m2=float(sensor_cfg["irradiance_proxy_max_w_m2"]),
    )
    ntc = ntc_adc_to_reading(
        ntc_raw,
        bits=bits,
        vcc_v=float(adc_cfg["vcc_v"]),
        fixed_resistor_ohm=float(sensor_cfg["ntc_fixed_resistor_ohm"]),
        r25_ohm=float(sensor_cfg["ntc_r25_ohm"]),
        beta_k=float(sensor_cfg["ntc_beta_k"]),
        t25_c=float(sensor_cfg["ntc_t25_c"]),
    )
    estimate = estimate_pv(
        irradiance,
        ambient,
        p_stc_w=float(pv_cfg["p_stc_w"]),
        voc_stc_v=float(pv_cfg["voc_stc_v"]),
        isc_stc_a=float(pv_cfg["isc_stc_a"]),
        noct_c=float(pv_cfg["noct_c"]),
        pmax_temp_coeff_per_c=float(pv_cfg["pmax_temp_coeff_per_c"]),
        isc_temp_coeff_per_c=float(pv_cfg["isc_temp_coeff_per_c"]),
        voc_temp_coeff_per_c=float(pv_cfg["voc_temp_coeff_per_c"]),
    )

    timestamp = packet.get("timestamp")
    if not isinstance(timestamp, str) or not timestamp.strip():
        timestamp = datetime.now(timezone.utc).isoformat()
    residual = None
    detector_state = None
    if ntc.temperature_c is not None:
        residual = ntc.temperature_c - estimate.cell_temp_est_c
        detector_state = detector.update(residual)
        overheat_detector.update(ntc.temperature_c)

    return {
        "timestamp": timestamp,
        "source": source,
        "ldr_adc": ldr_raw,
        "ldr_saturated": ldr_saturated,
        "irradiance_proxy_w_m2": irradiance,
        "ambient_temp_c": ambient,
        "ntc_adc": ntc_raw,
        "ntc_saturated": ntc.saturated,
        "ntc_resistance_ohm": ntc.resistance_ohm,
        "module_temp_c": ntc.temperature_c,
        "cell_temp_est_c": estimate.cell_temp_est_c,
        "temp_residual_c": residual,
        "residual_score_c": detector_state.score_c if detector_state else None,
        "anomaly": detector_state.anomalous if detector_state else False,
        "overheat_alert": overheat_detector.overheating,
        "p_est_w": estimate.p_est_w,
        "relative_efficiency_pct": estimate.relative_efficiency_pct,
        "voc_est_v": estimate.voc_est_v,
        "isc_est_a": estimate.isc_est_a,
    }


class SerialJsonReader:
    """Small optional pyserial adapter; malformed lines are skipped safely.

    `port` is a COM port ("COM3") or any pyserial URL, e.g.
    "rfc2217://localhost:4000" for the Wokwi simulator's virtual serial port.
    """

    def __init__(
        self,
        port: str,
        baud: int = 9600,
        timeout_s: float = 0.5,
        *,
        keep_open: bool = False,
    ) -> None:
        self.port = port
        self.baud = baud
        self.timeout_s = timeout_s
        self.keep_open = keep_open
        self._connection: Any = None
        self.malformed_lines = 0
        self.received_lines = 0

    def close(self) -> None:
        """Close a retained serial connection, if one is open."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def read_packet(
        self, attempts: int = 5, *, discard_pending: bool = False
    ) -> dict[str, Any] | None:
        try:
            import serial  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("Serial input requires pyserial; install requirements.txt") from exc

        if self.keep_open:
            if self._connection is None or not getattr(self._connection, "is_open", True):
                self._connection = serial.serial_for_url(
                    self.port, baudrate=self.baud, timeout=self.timeout_s
                )
            if discard_pending:
                self._connection.reset_input_buffer()
            return self._read_from_connection(self._connection, attempts)

        with serial.serial_for_url(
            self.port, baudrate=self.baud, timeout=self.timeout_s
        ) as connection:
            return self._read_from_connection(connection, attempts)

    def _read_from_connection(
        self, connection: Any, attempts: int
    ) -> dict[str, Any] | None:
        for _ in range(attempts):
            line = connection.readline()
            if not line:
                continue
            self.received_lines += 1
            packet = parse_serial_line(line)
            if packet is not None:
                return packet
            self.malformed_lines += 1
        return None
