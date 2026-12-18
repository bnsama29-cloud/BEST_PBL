import json
import math
from pathlib import Path
import unittest

import pandas as pd
import plotly.express as px

from best_topic8c.anomaly import HysteresisResidualDetector, OverheatDetector
from best_topic8c.ingestion import parse_serial_line, process_packet
from best_topic8c.pv_model import estimate_pv, iv_pv_curves
from best_topic8c.plotting import prepare_signal_history
from best_topic8c.sensors import (
    ldr_adc_to_irradiance_proxy,
    ntc_adc_to_reading,
    ntc_celsius_to_adc,
)
from best_topic8c.simulator import OfflineSimulator


ROOT = Path(__file__).resolve().parents[1]


class SensorConversionTests(unittest.TestCase):
    def test_ntc_round_trip_near_25c_for_lower_leg_wiring(self):
        raw = ntc_celsius_to_adc(25.0)
        reading = ntc_adc_to_reading(raw)
        self.assertAlmostEqual(reading.temperature_c, 25.0, delta=0.5)
        self.assertAlmostEqual(reading.resistance_ohm, 10_000, delta=100)
        self.assertFalse(reading.saturated)

    def test_esp32_backup_10k_ntc_matches_wokwi_10k_module(self):
        config = json.loads(
            (ROOT / "config_esp32_backup.json").read_text(encoding="utf-8")
        )
        cfg = config["sensors"]
        kw = dict(
            bits=config["adc"]["bits"],
            vcc_v=config["adc"]["vcc_v"],
            fixed_resistor_ohm=cfg["ntc_fixed_resistor_ohm"],
            r25_ohm=cfg["ntc_r25_ohm"],
            beta_k=cfg["ntc_beta_k"],
        )
        self.assertEqual(cfg["ntc_r25_ohm"], 10_000)
        self.assertEqual(cfg["ntc_fixed_resistor_ohm"], 10_000)
        for temp_c, wokwi_code in ((0, 3156), (25, 2048), (35, 1614), (55, 940), (60, 815), (80, 462)):
            self.assertAlmostEqual(ntc_celsius_to_adc(temp_c, **kw), wokwi_code, delta=1)
            self.assertAlmostEqual(ntc_adc_to_reading(wokwi_code, **kw).temperature_c, temp_c, delta=0.15)
        self.assertAlmostEqual(ntc_adc_to_reading(2048, **kw).resistance_ohm, 10_000, delta=100)

    def test_default_profile_uses_arduino_uno_10_bit_adc_and_9600_baud(self):
        config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["board"]["label"], "Arduino Uno/Nano")
        self.assertEqual(config["adc"]["bits"], 10)
        self.assertEqual(config["serial"]["baud"], 9600)
        self.assertEqual(config["adc"]["vcc_v"], 5.0)
        raw = ntc_celsius_to_adc(
            25.0,
            bits=config["adc"]["bits"],
            fixed_resistor_ohm=config["sensors"]["ntc_fixed_resistor_ohm"],
            r25_ohm=config["sensors"]["ntc_r25_ohm"],
            beta_k=config["sensors"]["ntc_beta_k"],
        )
        reading = ntc_adc_to_reading(
            raw,
            bits=config["adc"]["bits"],
            fixed_resistor_ohm=config["sensors"]["ntc_fixed_resistor_ohm"],
            r25_ohm=config["sensors"]["ntc_r25_ohm"],
            beta_k=config["sensors"]["ntc_beta_k"],
        )
        self.assertAlmostEqual(reading.temperature_c, 25.0, delta=0.5)

    def test_ntc_saturation_is_not_reported_as_temperature(self):
        self.assertTrue(ntc_adc_to_reading(0).saturated)
        self.assertIsNone(ntc_adc_to_reading(1023).temperature_c)

    def test_ldr_is_clamped_and_endpoints_flag_saturation(self):
        proxy, saturated = ldr_adc_to_irradiance_proxy(125)
        self.assertEqual(proxy, 1100)
        self.assertFalse(saturated)
        proxy, saturated = ldr_adc_to_irradiance_proxy(1023)
        self.assertEqual(proxy, 0)
        self.assertTrue(saturated)


class PVModelTests(unittest.TestCase):
    def test_noct_and_power_at_stc_conditions(self):
        estimate = estimate_pv(800, 20, p_stc_w=100, noct_c=45)
        self.assertAlmostEqual(estimate.cell_temp_est_c, 45.0)
        self.assertAlmostEqual(estimate.p_est_w, 73.6)

    def test_relative_efficiency_uses_power_temperature_coefficient(self):
        at_stc_temp = estimate_pv(1000, 25, noct_c=20)
        at_50c = estimate_pv(1000, 50, noct_c=20)
        self.assertAlmostEqual(at_stc_temp.relative_efficiency_pct, 100.0)
        self.assertAlmostEqual(at_50c.relative_efficiency_pct, 90.0)

    def test_curve_peak_matches_estimated_power(self):
        estimate = estimate_pv(800, 20)
        voltage, current, power = iv_pv_curves(estimate)
        self.assertEqual(len(voltage), 101)
        self.assertTrue(all(value >= 0 for value in current))
        self.assertAlmostEqual(max(power), estimate.p_est_w, places=8)

    def test_dark_curve_is_zero(self):
        _, current, power = iv_pv_curves(estimate_pv(0, 25))
        self.assertEqual(float(max(current)), 0.0)
        self.assertEqual(float(max(power)), 0.0)


class PlotPreparationTests(unittest.TestCase):
    def test_signal_history_handles_missing_temperature_values(self):
        samples = pd.DataFrame(
            {
                "timestamp": ["t1", "t2"],
                "irradiance_proxy_w_m2": [100.0, 200.0],
                "cell_temp_est_c": [30.0, 31.0],
                "module_temp_c": [None, 29.0],
            }
        )

        result = prepare_signal_history(samples)

        self.assertEqual(len(result), 5)
        self.assertEqual(
            result["Signal"].value_counts().to_dict(),
            {
                "irradiance_proxy_w_m2": 2,
                "cell_temp_est_c": 2,
                "module_temp_c": 1,
            },
        )
        self.assertTrue(pd.api.types.is_numeric_dtype(result["Value"]))
        figure = px.line(
            result, x="timestamp", y="Value", color="Signal"
        )
        self.assertEqual(len(figure.data), 3)


class IngestionAndDetectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "config.json").open(encoding="utf-8") as file:
            cls.config = json.load(file)

    def test_serial_reader_opens_urls_and_skips_malformed_lines(self):
        # Wokwi exposes the ESP32 serial port as rfc2217://localhost:4000; the
        # reader must open it (and plain COM ports) through serial_for_url.
        from unittest import mock

        from best_topic8c.ingestion import SerialJsonReader

        conn = mock.MagicMock()
        conn.__enter__.return_value = conn
        conn.readline.side_effect = [b"", b"{bad", b'{"ldr_adc":900,"ntc_adc":1614}\n']
        with mock.patch("serial.serial_for_url", return_value=conn) as opener:
            reader = SerialJsonReader("rfc2217://localhost:4000", baud=115200, timeout_s=0.5)
            packet = reader.read_packet()
        opener.assert_called_once_with("rfc2217://localhost:4000", baudrate=115200, timeout=0.5)
        self.assertEqual(packet, {"ldr_adc": 900, "ntc_adc": 1614})
        self.assertEqual(reader.received_lines, 2)
        self.assertEqual(reader.malformed_lines, 1)

    def test_serial_reader_distinguishes_no_data_from_malformed_lines(self):
        from unittest import mock

        from best_topic8c.ingestion import SerialJsonReader

        conn = mock.MagicMock()
        conn.__enter__.return_value = conn
        conn.readline.return_value = b""
        with mock.patch("serial.serial_for_url", return_value=conn) as opener:
            reader = SerialJsonReader("COM7", timeout_s=0.1)
            self.assertIsNone(reader.read_packet(attempts=2))
        opener.assert_called_once_with("COM7", baudrate=9600, timeout=0.1)
        self.assertEqual(reader.received_lines, 0)
        self.assertEqual(reader.malformed_lines, 0)

    def test_persistent_serial_reader_reuses_connection_until_closed(self):
        from unittest import mock

        from best_topic8c.ingestion import SerialJsonReader

        connection = mock.MagicMock()
        connection.is_open = True
        connection.reset_input_buffer = mock.MagicMock()
        connection.readline.side_effect = [
            b'{"ldr_adc":300,"ntc_adc":500}\n',
            b'{"ldr_adc":320,"ntc_adc":510}\n',
        ]
        with mock.patch("serial.serial_for_url", return_value=connection) as opener:
            reader = SerialJsonReader("COM7", keep_open=True)
            self.assertEqual(
                reader.read_packet(discard_pending=True),
                {"ldr_adc": 300, "ntc_adc": 500},
            )
            self.assertEqual(
                reader.read_packet(discard_pending=True),
                {"ldr_adc": 320, "ntc_adc": 510},
            )
            opener.assert_called_once_with("COM7", baudrate=9600, timeout=0.5)
            reader.close()

        self.assertEqual(connection.reset_input_buffer.call_count, 2)
        connection.close.assert_called_once_with()

    def test_raw_recorder_preserves_bytes_and_records_receipt_metadata(self):
        import csv
        import tempfile
        from unittest import mock

        from record_serial import record_serial

        connection = mock.MagicMock()
        connection.__enter__.return_value = connection
        connection.readline.side_effect = [b'{"ts_ms":10,"ntc_adc":2048}\r\n']
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "raw.jsonl"
            timestamp_path = Path(directory) / "timestamps.csv"
            clock = iter((0.0, 0.0, 3600.0))
            with (
                mock.patch("serial.serial_for_url", return_value=connection),
                mock.patch("record_serial.time.monotonic", side_effect=lambda: next(clock)),
            ):
                count = record_serial(
                    "COM3", raw_path, timestamp_path, duration_hours=1
                )

            self.assertEqual(count, 1)
            self.assertEqual(raw_path.read_bytes(), b'{"ts_ms":10,"ntc_adc":2048}\r\n')
            with timestamp_path.open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["sequence"], "1")
            self.assertEqual(
                rows[0]["raw_byte_count"], str(len(raw_path.read_bytes()))
            )

    def test_serial_parser_rejects_malformed_and_non_object(self):
        self.assertIsNone(parse_serial_line(b"{bad json"))
        self.assertIsNone(parse_serial_line(b"[1, 2]"))
        self.assertEqual(parse_serial_line(b'{"ldr_adc":1000}'), {"ldr_adc": 1000})

    def test_process_packet_saturation_suppresses_residual(self):
        detector = HysteresisResidualDetector()
        overheat = OverheatDetector(**self.config["overheat"])
        row = process_packet(
            {"ldr_adc": 1000, "ntc_adc": 1023},
            self.config,
            detector,
            overheat,
        )
        self.assertTrue(row["ntc_saturated"])
        self.assertIsNone(row["module_temp_c"])
        self.assertIsNone(row["temp_residual_c"])

    def test_packet_without_panel_fields_has_no_measured_power(self):
        # Sensors-only design: the result carries model power but no measured panel V/I/P.
        row = process_packet(
            {"ldr_adc": 1000, "ntc_adc": 512},
            self.config,
            HysteresisResidualDetector(),
            OverheatDetector(**self.config["overheat"]),
        )
        self.assertAlmostEqual(row["module_temp_c"], 25.0, delta=0.2)
        self.assertNotIn("panel_voltage_v", row)
        self.assertNotIn("panel_measured_power_w", row)
        self.assertFalse(row["overheat_alert"])
        self.assertIn("relative_efficiency_pct", row)

    def test_packet_processing_latches_overheat_and_keeps_it_during_saturation(self):
        overheat = OverheatDetector(**self.config["overheat"])
        detector = HysteresisResidualDetector()
        hot_packet = {"ldr_adc": 1000, "ntc_adc": ntc_celsius_to_adc(65)}
        rows = [
            process_packet(hot_packet, self.config, detector, overheat)
            for _ in range(3)
        ]
        self.assertEqual([row["overheat_alert"] for row in rows], [False, False, True])

        saturated = process_packet(
            {"ldr_adc": 1000, "ntc_adc": 1023},
            self.config,
            detector,
            overheat,
        )
        self.assertTrue(saturated["overheat_alert"])

    def test_simulator_midday_packet_has_only_sensor_fields(self):
        simulator = OfflineSimulator(self.config)
        for _ in range(180):  # advance to midday
            packet = simulator.next_packet()
        self.assertEqual(set(packet), {"timestamp", "ldr_adc", "ntc_adc", "ambient_temp_c"})
        row = process_packet(
            packet,
            self.config,
            HysteresisResidualDetector(),
            OverheatDetector(**self.config["overheat"]),
        )
        self.assertGreater(row["p_est_w"], 0)
        self.assertFalse(row["anomaly"])

    def test_hysteresis_trip_and_clear(self):
        detector = HysteresisResidualDetector(
            trip_threshold_c=12, clear_threshold_c=7, trip_samples=2, clear_samples=2
        )
        self.assertFalse(detector.update(13).anomalous)
        self.assertTrue(detector.update(13).anomalous)
        self.assertTrue(detector.update(5).anomalous)
        self.assertFalse(detector.update(5).anomalous)

    def test_simulator_produces_valid_deterministic_packets(self):
        simulator = OfflineSimulator(self.config)
        first = simulator.next_packet()
        self.assertEqual(first["timestamp"], "2026-01-01T00:00:00+00:00")
        self.assertIn("ldr_adc", first)
        self.assertTrue(math.isfinite(float(first["ambient_temp_c"])))
        row = process_packet(
            first,
            self.config,
            HysteresisResidualDetector(),
            OverheatDetector(**self.config["overheat"]),
        )
        self.assertGreaterEqual(row["p_est_w"], 0)


class OverheatDetectorTests(unittest.TestCase):
    def test_requires_persistent_high_temperature_and_clears_with_hysteresis(self):
        detector = OverheatDetector(
            trip_threshold_c=60, clear_threshold_c=55, trip_samples=3, clear_samples=2
        )
        self.assertFalse(detector.update(60))
        self.assertFalse(detector.update(61))
        self.assertTrue(detector.update(60))
        self.assertTrue(detector.update(58))
        self.assertTrue(detector.update(55))
        self.assertFalse(detector.update(55))


if __name__ == "__main__":
    unittest.main()
