# Team 8C - Virtual Solar Irradiance and PV Temperature Monitoring System

Team: Samarth B N (1RV25EC174, leader), Samarth S Sastry (1RV25EC176),
Samrudh S Malali (1RV25EC178), and Sathvik Sanjeevakumar Kubakaddi
(1RV25EC185). Faculty mentor: Dr. Veena Divya K.

## Project status

The Streamlit dashboard, offline simulator, Arduino Uno/Nano firmware, PV
estimate, and software diagrams are available. The physical build, sensor
calibration, one-day data log, and measured validation are still pending. No
physical measurements, panel output, or set-up photos/videos are claimed.

This is not yet a complete Classroom submission. The IEEE report still needs
verified experimental results and 30-plus references; final poster/slides,
tools spreadsheet, contribution declarations, and geotagged evidence also
need completion.

The required temperature sensor is a **10 kOhm NTC at 25 C**. The pictured
component marked `10D-9` appears to be a roughly 10 Ohm inrush-current limiter,
not a 10 kOhm temperature probe; verify its datasheet, and do not use it as
the measurement sensor. The 3950 K beta value in `config.json` is provisional
until the correct sensor is identified and calibrated.

## What the software does

- Reads the NTC on A0 and LDR on A1 using the Uno/Nano's 10-bit ADC and 5 V
  reference. Firmware sends newline-delimited JSON at 9600 baud.
- Converts the NTC using the beta equation and maps the LDR to an
  **uncalibrated light-level proxy**.
- Estimates cell temperature and PV power from the NOCT model and configured
  panel values; it does not measure electrical power. Efficiency is relative
  to STC, not absolute module efficiency.
- Shows readings, estimates, illustrative curves, residual anomaly, and a
  provisional over-temperature alert in Streamlit.
- Accepts packets from the offline simulator or Arduino serial.

The over-temperature rule is provisional: measured module temperature at or
above 60 C for 3 consecutive samples triggers an alert; at or below 55 C for
3 samples clears it. Confirm these values against the panel datasheet before
treating them as a safety limit. A separate residual alert trips at an
absolute measured-minus-modelled temperature difference of at least 12 C for
3 samples and clears at 7 C or less for 3.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run best_topic8c\dashboard.py
```

In the sidebar, choose **Offline simulator** for software-generated samples,
or **Serial (Arduino Uno/Nano)** after uploading the firmware and wiring the
sensors.

### Arduino Uno/Nano wiring and firmware

Unplug USB before wiring. Connect both sensor dividers to the board's 5V and
GND rails:

```text
5V -- 10 kOhm fixed --+-- A0 -- 10 kOhm NTC -- GND
                      +-- 100 nF -- GND
5V -- 10 kOhm fixed --+-- A1 -- LDR -- GND
```

Use the sketch
`hardware/firmware/arduino_uno_topic8c/arduino_uno_topic8c.ino`. In Arduino
IDE select **Arduino Uno** or **Arduino Nano (ATmega328P)**; for a classic
Nano with an old bootloader, select **ATmega328P (Old Bootloader)** if normal
upload fails. The sketch emits one JSON line per second at 9600 baud.

In the dashboard, select **Serial (Arduino Uno/Nano)**. The serial-port field
starts at COM7 based on the team's current Uno setup; change it to the port
shown under Arduino IDE **Tools > Port** or Windows Device Manager if needed.
Enable **Auto-read every 5 seconds** for continuous updates, or use **Read
serial sample** to take one reading manually. Auto-read keeps the serial
connection open and records one fresh packet every five seconds; the Arduino
continues emitting packets once per second, so packets between dashboard
refreshes are discarded. Use `record_serial.py` instead when you need every
one-second raw packet; only one program can read the Arduino COM port at a time.
Close Arduino Serial Monitor before reading from the dashboard. If it reports
no serial data, check the selected port, 9600 baud, uploaded sketch, USB data
cable, and that no other program has opened the port.

See [hardware/circuit_wiring.md](hardware/circuit_wiring.md) and
[hardware/validation.md](hardware/validation.md) before building.

### ESP32 backup

ESP32 is **not** the project hardware target. Its archived sketch and settings
are kept in `hardware/firmware/esp32_backup/` and `config_esp32_backup.json`.
The Wokwi project is an ESP32-only historical software simulation; it is not
an Arduino test or evidence of hardware accuracy. Its sources are also stored
under `hardware/firmware/esp32_backup/wokwi/`.

## Capture untouched serial data

Keep the Arduino connected, close Serial Monitor, and run from the project
directory:

```powershell
py record_serial.py --port COM7 --raw raw\8C_PBL_Raw.jsonl --timestamps raw\8C_PBL_Receipt_Timestamps.csv --duration-hours 24
```

Change COM7 to the port shown by Arduino IDE if necessary. The JSONL file
preserves each received line byte-for-byte; the separate CSV records PC UTC
receipt times and byte counts. These are not sensor-side clock measurements.
Keep raw files unchanged and store processed data separately.

## Software checks

```powershell
py -m unittest discover -s tests -v
py -m compileall -q best_topic8c tests
py report\make_offline_csv.py
py report\make_figures.py
```

If `arduino-cli` is not on PATH, compile with the Arduino IDE's bundled CLI:

```powershell
& "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" compile --fqbn arduino:avr:uno hardware\firmware\arduino_uno_topic8c
```

`results/offline_simulation.csv` is synthetic data, not raw experimental
data. ESP32/Wokwi files are retained only as backup/reference. Do not present
them as an Arduino hardware test.

## Work still required

Identify and obtain the correct 10 kOhm NTC, calibrate it against a
thermometer, compare/calibrate the LDR, collect timestamped hardware readings
for at least one day, and verify panel datasheet values. Record actual
instrument/component make, model, and cost. Create geotagged setup photos and
video only after the physical build. Finalize the report, poster, slides,
contribution statement, and declaration from verified results and team input.
Upload assignment files directly to Classroom; GitHub is not a substitute for
the required upload.
