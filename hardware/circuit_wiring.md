# ESP32 sensor wiring (sensors-only version)

Two voltage dividers, both on ADC1 pins (ADC2 conflicts with Wi-Fi). Six wires in total.

```text
ESP32 3V3 ── 10 kΩ ──┬── GPIO34            ESP32 3V3 ── 10 kΩ ──┬── GPIO35
                     ├── NTC 10k ── GND                          └── LDR GL5539 ── GND
                      └── 100 nF ── GND
```

| From | To |
|---|---|
| 3V3 | one end of both 10 kΩ fixed resistors |
| GPIO34 | junction of 10 kΩ fixed resistor, NTC and 100 nF |
| GPIO35 | junction of 10 kΩ and LDR |
| GND | other ends of the NTC, the 100 nF and the LDR |

- **NTC (GPIO34).** The NTC is the lower leg, so R_NTC = 10 kΩ × N / (4095 − N). With R25 = 10 kΩ and the provisional beta of 3950 K, the ideal codes are 2048 at 25 °C, 1614 at 35 °C, 940 at 55 °C and 815 at 60 °C. These are calculated/simulated expectations, not measured readings. Codes at either end are flagged as saturated. Enter the calibrated R25 and beta in `config.json`.
- **100 nF capacitor.** At 25 C the divider's Thevenin resistance is about 5 kΩ; the capacitor helps stabilize the ADC input while it samples.
- **LDR (GPIO35).** Brighter light lowers the code. The software maps it to a bounded irradiance **proxy**; it is not a calibrated W/m² value. Record the dark and bright codes and enter them as `ldr_dark_adc` and `ldr_bright_adc`.
- Both nodes stay between 0 and 3.3 V by construction, so no protection parts are needed.
- USB: JSON lines `{"ts_ms":1234,"ntc_adc":2048,"ldr_adc":2400}` at 115200 baud, once per second.

## Optional Arduino Uno/Nano wiring

The Uno/Nano firmware is a separate alternative; do not upload the ESP32
sketch to an Uno/Nano. Use the board's **5V** and GND rails for both dividers:

```text
5V ── 10 kΩ fixed ──┬── A0 ── 10 kΩ NTC ── GND
                    └── 100 nF ── GND
5V ── 10 kΩ fixed ──┬── A1 ── LDR ── GND
```

In the diagram, the A0/A1 labels indicate the divider junctions; the sensor
remains the lower leg to GND. Use A0 for the NTC and A1 for the LDR, with a
shared board ground. This AVR board uses a 10-bit ADC (0–1023), not the
ESP32's 12-bit ADC. The matching profile is `config_arduino_uno.json`, and
the matching sketch is `hardware/firmware/arduino_uno_topic8c/arduino_uno_topic8c.ino`.
Serial output is 9600 baud.
