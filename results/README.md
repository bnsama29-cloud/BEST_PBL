# BEST software and firmware verification artifacts

Software verification outputs only. No physical build, calibration, or
measurement has been performed.

- `python_unit_tests.txt`: unit tests covering sensors, PV model, packet
  validation, anomaly detection, serial reader and the offline simulator.
- `python_syntax_check.txt`: Python compile check.
- `data_flow_check.txt`: simulator and sensor packet-processing check.
- `offline_simulation.csv`: 360-sample deterministic, software-only daylight
  cycle (`report/make_offline_csv.py`); model peak 0.80 W, no anomaly.
- `record_serial.py`: byte-preserving ESP32 serial capture with a separate
  UTC receipt-time sidecar for future physical logs.
- `report/figs/`: current generated software diagrams and model plots. The
  block, circuit, and flow diagrams have 300 dpi PNG exports.
- `arduino_firmware_compile.txt`: ESP32 Dev Module firmware compile summary.
- Optional Uno/Nano build: `arduino:avr:uno`, separate sketch and 10-bit
  configuration profile.

All verification here is software-only. No ESP32, thermistor, LDR or reference
instrument was physically tested. The firmware was run in Wokwi
(`wokwi/README.md`). The CSV is simulated data, not raw experimental data.

From `E:\PBL\BEST`, repeat:

```powershell
py -3.14 -m unittest discover -s tests -v
py -3.14 -m compileall -q best_topic8c tests
arduino-cli compile --fqbn esp32:esp32:esp32 --build-path build\esp32 hardware\firmware\esp32_best_topic8c
arduino-cli compile --fqbn arduino:avr:uno hardware\firmware\arduino_uno_topic8c
```

To run the offline dashboard:

```powershell
py -3.14 -m streamlit run best_topic8c\dashboard.py
```
