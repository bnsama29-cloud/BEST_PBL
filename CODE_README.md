# Team 8C software package

## What is included

- `best_topic8c/`: Streamlit dashboard, packet ingestion, sensor conversions,
  PV estimate, anomaly detectors, and offline simulator.
- `hardware/firmware/arduino_uno_topic8c/`: Arduino Uno firmware
  (9600 baud, A0/A1, 10-bit ADC).
- `config.json`: primary 10-bit, 5 V, 9600-baud Arduino profile. The NTC beta,
  LDR endpoints, PV nameplate values, and alert limits are provisional.
- `record_serial.py`: preserves received serial lines byte-for-byte and writes
  PC receipt timestamps to a separate CSV sidecar.
- `hardware/firmware/arduino_uno_topic8c/wokwi/`: local Arduino Uno Wokwi
  project using the primary firmware and simulated NTC/LDR modules. It can
  stream simulated serial to the dashboard but is not physical validation.
- `report/`: offline CSV, figure-generation, and draft report-generation
  scripts. The report builder needs the faculty template in the project root;
  its output still requires the final IEEE format and real results.
- `tests/`: software unit tests.

## Run the dashboard

From the project directory on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run best_topic8c\dashboard.py
```

Choose **Offline simulator** for synthetic samples; it generates one every
two seconds by default. For Arduino hardware, wire the sensors as described in
`hardware/circuit_wiring.md`,
upload `hardware/firmware/arduino_uno_topic8c/arduino_uno_topic8c.ino`, then
choose **Serial (Arduino Uno)**. Firmware and dashboard baud must both be
9600. The serial field defaults to COM7 for the team's current setup; select
the actual port shown by Arduino IDE if it differs. Close Serial Monitor
before the dashboard opens the port. **Auto-read every 2 seconds** is enabled
by default for continuous sensor updates; the dashboard holds the serial
connection open and adds one fresh sample per refresh, discarding packets
between refreshes. For Wokwi, use `rfc2217://localhost:4000` as the serial port;
changing a simulated
sensor is reflected on the next dashboard refresh. Use `record_serial.py` to
preserve every one-second packet; it cannot run at the
same time as the dashboard because the COM port is exclusive. Turn off
auto-update to read individual samples manually.

If the dashboard reports no serial data, check the COM port, 9600 baud,
firmware upload, USB data cable, and whether another program is holding the
port. A malformed-line warning means bytes arrived but were not valid JSON;
no-data means the selected port produced no bytes before timeout.

## Checks and data generation

```powershell
py -m unittest discover -s tests -v
py -m compileall -q best_topic8c tests
py report\make_offline_csv.py
py report\make_figures.py
```

If `arduino-cli` is not on PATH, invoke the Arduino IDE's bundled CLI:

```powershell
& "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" compile --fqbn arduino:avr:uno hardware\firmware\arduino_uno_topic8c
```

For a one-day physical raw log, see the `record_serial.py` example in
`README.md`. Receipt timestamps use the PC's UTC clock. The offline CSV is
synthetic, not raw sensor data.
