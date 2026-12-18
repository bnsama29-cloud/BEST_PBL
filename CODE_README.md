# Team 8C software package

## What is included

- `best_topic8c/`: Streamlit dashboard, packet ingestion, sensors, PV estimate,
  relative-efficiency estimate, anomaly/over-temperature detectors, and
  offline simulator.
- `hardware/firmware/esp32_best_topic8c/`: ESP32 firmware (115200 baud,
  newline-delimited JSON, one sample per second).
- `hardware/firmware/arduino_uno_topic8c/`: optional Uno/Nano ATmega328P
  firmware (9600 baud, A0/A1, 10-bit ADC).
- `config_arduino_uno.json`: matching 10-bit, 5 V processing and serial
  profile for the Uno/Nano option.
- `record_serial.py`: preserves received serial lines byte-for-byte and writes
  PC receipt timestamps to a separate CSV sidecar.
- `wokwi/`: Wokwi diagram, firmware copy, project configuration, and simulator
  run instructions. No public Wokwi project URL has been published yet.
- `report/`: offline CSV, figure-generation, and draft report-generation
  scripts. `build_report.py` needs the faculty template placed in the project
  root; its output is not the final IEEE 6-8 page report.
- `tests/`: software unit tests.
- `config.json`: provisional sensor, model, and alert settings. The NTC beta,
  LDR endpoints, PV nameplate values, and over-temperature limits must be
  checked against actual parts/data before experimental use.

## Run the dashboard

From the project directory on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run best_topic8c\dashboard.py
```

Choose **Offline simulator** in the sidebar for software-generated samples.
For ESP32 hardware, install the ESP32 Arduino core, flash
`hardware/firmware/esp32_best_topic8c/esp32_best_topic8c.ino`, then select
**Serial (ESP32)** and choose the board's COM port. Close Arduino Serial
Monitor before opening the same COM port in the dashboard.

For an Uno/Nano, follow the alternate wiring and startup instructions in
`README.md`; set `BEST_CONFIG_PATH=config_arduino_uno.json` before starting
Streamlit and select the Uno/Nano serial source.

## Checks and data generation

```powershell
py -m unittest discover -s tests -v
py -m compileall -q best_topic8c tests
py report\make_offline_csv.py
py report\make_figures.py
```

For a one-day physical raw log, see the `record_serial.py` example in
`README.md`. Receipt timestamps use the PC's UTC clock.

`results/offline_simulation.csv` is synthetic simulator output, not raw sensor
data. Never present it as a measured day or as evidence of physical accuracy.

## Validated tool versions

The local software check used Python 3.14, Streamlit 1.66.1, pandas 3.0.3,
Plotly 6.8.0, pyserial 3.5, Matplotlib 3.10.9, python-docx 1.2.0, Arduino CLI
1.5.1, and ESP32 Arduino core 3.3.12. The team must record the versions
actually used in the final submission.
