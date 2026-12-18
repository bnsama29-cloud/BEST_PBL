# Arduino Uno Wokwi simulation

This local Wokwi project models the primary Arduino Uno firmware and
sensor inputs. The NTC and photoresistor modules each include a 10 kΩ divider
resistor; their outputs connect to A0 and A1. Their default simulated values
are 25 °C and 1000 lux. Click either sensor while the simulation runs to
change its value.

This is simulation output, not measured hardware data. Wokwi's ideal sensors
do not validate the physical NTC, LDR calibration, wiring quality, or
temperature accuracy. Keep simulation records separate from bench readings.

## Run in VS Code

1. Compile the primary Uno sketch from the repository root:

   ```powershell
   & "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" compile --fqbn arduino:avr:uno --build-path build\arduino_uno hardware\firmware\arduino_uno_topic8c
   ```

2. Open this `wokwi` folder in VS Code. Install/sign in to the **Wokwi
   Simulator** extension if prompted, then run **Wokwi: Start Simulator**.
   The config file uses the just-compiled firmware and exposes serial at
   `rfc2217://localhost:4000`.
3. To view values in the dashboard, start it from the repository root:

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run best_topic8c\dashboard.py
   ```

4. Choose **Serial (Arduino Uno)**, enter
   `rfc2217://localhost:4000` as the serial port, and enable
   **Auto-read every 2 seconds** (enabled by default for serial). Keep the
   Wokwi simulator running. Changes to either simulated sensor should appear
   in the dashboard within about two seconds.

The dashboard's **Offline simulator** is separate from Wokwi and generates
synthetic samples every two seconds by default; those values do not come from
Wokwi or hardware.
Only one serial reader can use the Wokwi bridge at a time.

## Browser-only option

Create a new Arduino Uno project at <https://wokwi.com/projects/new/arduino-uno>,
then copy this folder's `sketch.ino` and `diagram.json` into the matching
editor tabs. Run the simulation and use its Serial Monitor. Browser-only
simulation does not provide the local RFC2217 bridge used by the dashboard.
