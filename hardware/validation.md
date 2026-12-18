# Hardware validation procedure (sensors-only version)

This procedure is pending. No physical hardware has been tested or calibrated
yet, and no measurement results should be inferred from the expected values
below.

1. Verify the thermistor is nominally 10 kΩ and identify its beta value from the actual datasheet or calibration. With USB unplugged, check the wiring against `circuit_wiring.md` and measure both fixed resistors on the DMM.
2. Flash the sketch. At 115200 baud expect one JSON line per second with `ntc_adc` and `ldr_adc`.
3. If the nominal resistance is 10 kΩ at 25 C and the measured fixed resistor is also 10 kΩ, the ideal code is near 2048 at 25 C. Hold the probe tip between your fingers: the code should fall and the dashboard temperature should rise.
4. Calibrate the NTC against a reference thermometer at three or more stable temperatures (cold, room, and warm; keep a non-waterproof probe sealed and keep the ESP32 dry). Record raw ADC counts, measured resistance, thermometer reading, date/time, and conditions. Fit R25 and beta, update `config.json`, and validate against an independent temperature point.
5. Note the LDR code covered (dark) and in direct sun (bright); enter them as `ldr_dark_adc` and `ldr_bright_adc`. Confirm the light proxy follows the trend.
6. Collect timestamped light and panel-temperature logs for at least one full day. Preserve the raw capture unchanged; store processed data separately. Log ambient temperature and test conditions as well.
7. Record the panel datasheet values used for the estimate. The 60 C / 55 C over-temperature thresholds currently in `config.json` are provisional; confirm them against the panel datasheet before use.
8. Send a malformed serial line (or unplug mid-line) and confirm the dashboard skips it.

Record actual instrument make/model, measured resistor values, calibration
table, sampling interval, date/time, and conditions. Compare model and measured
values only after collecting the real data; calculate simulation-to-measurement
error from paired readings rather than from Wokwi output.
