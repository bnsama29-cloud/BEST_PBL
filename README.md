# Team 8C - Virtual Solar Irradiance and PV Temperature Monitoring System to Evaluate Solar Panel Performance

Team: Samarth B N (1RV25EC174, leader), Samarth S Sastry (1RV25EC176),
Samrudh S Malali (1RV25EC178), and Sathvik Sanjeevakumar Kubakaddi
(1RV25EC185). Faculty mentor: Dr. Veena Divya K.

## Project status

The Streamlit dashboard, offline simulator, ESP32 serial ingestion, PV
estimate, and Wokwi project are software artifacts. The physical build,
sensor calibration, one-day hardware log, and measured validation are still
pending. No physical measurement, panel output, or set-up photo/video is
claimed in this repository.

This is a development repository, not a complete Classroom submission. The
technical report still needs the required IEEE 6-8 page format, measured
results, and 30-plus verified references; final poster/slides, tools
spreadsheet, contribution declarations, and geotagged evidence also need
verification or team input.

| Assignment item | Current state |
|---|---|
| Code | `8C_PBL_Code.zip` prepared; software and Wokwi files included |
| Raw data/calibration | Pending physical readings; see `Data_README.txt` |
| Diagrams/photos | Block, circuit, and flow diagrams generated with 300 dpi PNGs; geotagged setup photos pending |
| Tools/BOM | Planned parts listed; actual models, instruments, and costs need team verification |
| Report/references | Draft only; IEEE format, measured results, and 30+ verified references pending |
| Poster/slides/demo | Final versions pending measured results and geotagged video |
| Contributions/declaration | Each member must provide and sign their actual contribution; not pre-filled |

The confirmed thermistor is **10 kOhm nominal**, not 100 kOhm. The code uses a
10 kOhm fixed resistor in the lower-leg NTC divider. The configured beta value
of 3950 K is only a provisional simulation default; replace it with a value
derived from the thermistor datasheet or calibration. The Wokwi model is not
evidence of the physical sensor's beta or accuracy.

## What the software does

- Samples the NTC and LDR ADC channels using ESP32 ADC1 pins GPIO34 and GPIO35.
- Converts the NTC reading using the beta equation and maps the LDR reading to
  an **uncalibrated light-level proxy**.
- Estimates cell temperature and PV power from the NOCT model and configured
  reference-panel values; it does not measure electrical power. It also
  reports temperature-derated efficiency relative to STC, not absolute
  efficiency (panel area and verified datasheet values are not yet available).
- Shows the measurements, estimates, illustrative curves, residual anomaly,
  and a provisional over-temperature alert in Streamlit.
- Accepts newline-delimited JSON from the offline simulator or ESP32 serial.

The over-temperature rule is provisional: measured module temperature at or
above 60 C for 3 consecutive samples triggers an alert; at or below 55 C for
3 samples clears it. Confirm or change those values using the actual panel
datasheet and supervision before treating them as a safety limit. A separate
residual alert trips at an absolute measured-minus-modelled temperature
difference of at least 12 C for 3 samples and clears at 7 C or less for 3.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run best_topic8c\dashboard.py
```

In the sidebar, choose **Offline simulator** and generate samples, or choose
**Serial (ESP32)** after wiring and flashing the firmware.

### Optional Arduino Uno/Nano instead of ESP32

An Uno/Nano with the ATmega328P can read both sensors on A0/A1, but it needs
its own sketch and 10-bit ADC configuration. Unplug USB before rewiring:

```text
5V -- 10 kΩ fixed --+-- A0 -- 10 kΩ NTC -- GND
                    +-- 100 nF -- GND
5V -- 10 kΩ fixed --+-- A1 -- LDR -- GND
```

Follow the separate [Uno/Nano wiring notes](hardware/circuit_wiring.md).
In Arduino IDE select **Arduino Uno** or **Arduino Nano (ATmega328P)** and
upload `hardware/firmware/arduino_uno_topic8c/arduino_uno_topic8c.ino`.
For a classic Nano with an old bootloader, choose **ATmega328P (Old Bootloader)**
if a normal upload fails. This sketch uses 9600 baud.

Start the dashboard in the same Command Prompt with the matching 10-bit/5 V
profile:

```cmd
set BEST_CONFIG_PATH=config_arduino_uno.json && py -m streamlit run best_topic8c\dashboard.py
```

Select **Serial (Arduino Uno/Nano)** in the dashboard and enter its COM port.
Close Arduino Serial Monitor first. Do not select the Uno profile when using
the ESP32; the ESP32 continues to use `config.json` and 115200 baud.

## Capture untouched serial data

Keep the ESP32 connected to the PC, close Serial Monitor, and run from the
project directory:

```powershell
py record_serial.py --port COM3 --raw raw\8C_PBL_Raw.jsonl --timestamps raw\8C_PBL_Receipt_Timestamps.csv --duration-hours 24
```

The JSONL file preserves every non-empty received serial line byte-for-byte;
the separate CSV records UTC receipt times and byte counts. These are PC
receipt times, not sensor-side clock measurements (the firmware has no RTC).
Keep raw files unchanged and store any processing separately. Interrupting
the logger early ends the capture but retains the lines already recorded.

## Sensor wiring

```text
3V3 -- 10 kOhm fixed resistor --+-- GPIO34 -- 10 kOhm NTC -- GND
                                +-- 100 nF -- GND
3V3 -- 10 kOhm fixed resistor --+-- GPIO35 -- LDR -- GND
```

Read [hardware/circuit_wiring.md](hardware/circuit_wiring.md) and
[hardware/validation.md](hardware/validation.md) before building. Confirm the
fixed resistor and thermistor values on the bench; do not connect or change
wiring while USB power is attached.

## Software checks

```powershell
py -m unittest discover -s tests -v
py -m compileall -q best_topic8c tests
py report\make_offline_csv.py
```

To compile the ESP32 sketch, use `arduino-cli` with the ESP32 core installed:

```powershell
arduino-cli compile --fqbn esp32:esp32:esp32 --build-path build\esp32 hardware\firmware\esp32_best_topic8c
```

Validated software environment: Python 3.14, Streamlit 1.66.1, pandas 3.0.3,
Plotly 6.8.0, pyserial 3.5, Matplotlib 3.10.9, python-docx 1.2.0, Arduino CLI
1.5.1, and ESP32 Arduino core 3.3.12. Record the versions actually used by
the team in the final tools spreadsheet.

See [wokwi/README.md](wokwi/README.md) for running the same firmware in Wokwi.
Simulation output must remain labelled as simulated and must not be submitted
as raw hardware data.

## Submission items still requiring real work

Before calling the assignment submission complete, collect and document the
actual thermistor calibration, LDR comparison/calibration, timestamped
hardware readings for at least one day, panel datasheet values, measured
versus simulated error, and instrument/component make-model/cost details.
Create the required geotagged set-up photos and demonstration video only after
the physical build. The report, poster, slides, contribution statement, and
declaration must be reviewed and finalized against those real results and
signed/contributed to by the team. Upload files directly to the assignment;
the GitHub repository is for version control, not a substitute for the
assignment upload.
