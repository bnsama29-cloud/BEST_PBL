# BEST Topic 8C: Wokwi simulation (ESP32 + NTC + LDR, sensors-only)

This folder simulates the BEST hardware before it is built. The ESP32 runs **the same firmware** as the real board (`sketch.ino` is a copy of `hardware/firmware/esp32_best_topic8c/esp32_best_topic8c.ino`).

| Real circuit | Wokwi part | Pin |
|---|---|---|
| 3V3 – 10 kΩ – NTC – GND divider | NTC temperature sensor module (10 kΩ NTC, β 3950, with its own 10 kΩ to VCC) | GPIO34 (D34) |
| 3V3 – 10 kΩ – LDR – GND divider | Photoresistor module (LDR with its own 10 kΩ to VCC) | GPIO35 (D35) |

Both modules have the same divider orientation as the planned real wiring (fixed resistor to VCC, sensor to GND). The real build uses the team's confirmed nominal 10 kΩ thermistor with a 10 kΩ fixed resistor. Wokwi's 10 kΩ model is useful for software checks, but its beta value and ideal ADC do not validate the physical thermistor or ESP32.

## Option A: wokwi.com (browser, nothing to install)

1. Open https://wokwi.com/projects/new/esp32.
2. Replace `sketch.ino` with this folder's `sketch.ino`, and the `diagram.json` tab with this folder's `diagram.json`.
3. Press ▶. The Serial Monitor prints one JSON line per second, for example `{"ts_ms":1000,"ntc_adc":940,"ldr_adc":680}`.
4. Click a sensor while the simulation runs to change it (NTC temperature slider, LDR lux slider). The next JSON line follows.

## Option B: VS Code + dashboard (live link)

1. Install the **Wokwi Simulator** extension in VS Code (free licence on first use).
2. Open this `wokwi` folder (or F1 → "Wokwi: Select Config File" → `BEST/wokwi/wokwi.toml`).
3. F1 → "Wokwi: Start Simulator" and keep the simulator tab visible. It loads the firmware compiled in `../build/esp32/`.
4. From `E:\PBL\BEST`, run `py -m streamlit run best_topic8c\dashboard.py`.
5. In the sidebar choose **Serial (ESP32)**, set the port to `rfc2217://localhost:4000` and click **Read serial sample**.

## Option C: command line (Wokwi CLI)

1. Download `wokwi-cli-win-x64.exe` from https://github.com/wokwi/wokwi-cli/releases.
2. Get a CI token at https://wokwi.com/dashboard/ci and set it for the session only (never save it in a project file):
   `$env:WOKWI_CLI_TOKEN = "<your token>"`
3. From `E:\PBL\BEST\wokwi`: `wokwi-cli-win-x64.exe . --timeout 4000 --timeout-exit-code 0`

## Expected readings

Serial lines from real Wokwi runs (Wokwi CLI 0.29.1, firmware compiled on 2026-12-10), passed through `best_topic8c.ingestion.process_packet` with ambient 25 °C:

| Wokwi setting | JSON line | Dashboard shows |
|---|---|---|
| NTC 55 °C, LDR 1000 lux (default) | ntc 940, ldr 680 | module 55.0 °C; proxy ≈ 1042 W/m²; NOCT cell 57.6 °C; residual −2.6 °C → **normal**; P_est 0.906 W |
| NTC 35 °C, LDR 1000 lux | ntc 1614, ldr 680 | module 35.0 °C; residual −22.6 °C → alarm after 3 samples |
| NTC 25 °C, LDR 100 lux | ntc 2048, ldr 2045 | module 25.0 °C; proxy ≈ 600 W/m²; P_est 0.555 W |
| NTC 60 °C, LDR 10 000 lux | ntc 815, ldr 156 | module 60.0 °C; proxy 1100 W/m² (clamped); residual +0.6 °C → normal |
| NTC 0 °C, LDR 1 lux | ntc 3156, ldr 3938 | module 0.0 °C; proxy 0 (dark); P_est 0 W |
| NTC 80 °C, LDR 50 000 lux | ntc 462, ldr 52 | module 80.0 °C; residual +20.6 °C → **anomaly on the 3rd sample** |

The simulated NTC codes agree with the divider calculation (2048 at 25 °C, 1614 at 35 °C, 815 at 60 °C). These are simulated values only.

**Anomaly demo.** Start at the default 55 °C (normal). Raise the NTC to 80 °C: the residual alarm trips on the third sample. Lower it back to 55 °C: it clears after three samples. The detector uses the size of the residual, so a sensor far *cooler* than the model (35 °C at full light) also trips it; that usually means the NTC is not in contact with the panel.

## Limits of the simulation

- Wokwi's ADC is ideal; the real ESP32 ADC is less linear near its ends. The NTC and LDR codes stay mid-range in normal use.
- Label screenshots from here as **Wokwi simulation**, separate from bench measurements.

If the sketch changes, recompile it (`arduino-cli` is inside the Arduino IDE: `%LOCALAPPDATA%\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe`):
`arduino-cli compile --fqbn esp32:esp32:esp32 --build-path build\esp32 hardware\firmware\esp32_best_topic8c`, then copy the sketch to `wokwi/sketch.ino`.
