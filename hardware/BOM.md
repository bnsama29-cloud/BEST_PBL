# Bill of materials (planned sensors-only build)

Verify every part and record the actual make/model and cost after assembly.
Only the 10 kOhm thermistor has been confirmed by the team; other entries are
design requirements, not a claim that the parts have been purchased.

| Qty | Item | Notes |
|---:|---|---|
| 1 | ESP32 DevKit V1 (ESP32-WROOM-32) + micro-USB **data** cable | GPIO34/35 are ADC1 pins |
| 1 | NTC thermistor, nominal 10 kOhm at 25 C | Confirm beta value, tolerance, encapsulation, and part number |
| 1 | GL5539 LDR (5 mm photoresistor) | Light-level trend proxy only (buy a spare) |
| 1 | 10 kOhm 1/4 W resistor | Fixed leg of the NTC divider |
| 1 | 10 kΩ ¼ W resistor | Fixed leg of the LDR divider |
| 1 | 100 nF ceramic capacitor (104) | GPIO34 to GND; helps stabilize the ADC input |
| 1 | Breadboard and ~6 male-male jumpers | |
| 1 | PC with Arduino IDE/ESP32 core and Python | Firmware upload and dashboard; record installed versions |
| opt. | Digital multimeter, reference thermometer | Record make/model and use for calibration |

With a nominal 10 kOhm NTC and 10 kOhm fixed resistor, the ideal divider is
at mid-scale near 25 C. The beta and R25 values in `config.json` are
provisional until verified against the actual part and calibration data.
Record actual purchase prices and source; no costs or instrument models are
invented here.
