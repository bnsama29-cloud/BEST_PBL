# Bill of materials (planned Arduino Uno/Nano sensors-only build)

Verify every part and record the actual make/model and cost after assembly.
The team's pictured component marked `10D-9` appears to be an approximately
10 Ohm inrush-current limiter, not the required 10 kOhm temperature sensor.
Confirm its datasheet and obtain a nominal 10 kOhm NTC for measurement.

| Qty | Item | Notes |
|---:|---|---|
| 1 | Arduino Uno or Nano (ATmega328P) + USB data cable | A0/A1 analog inputs |
| 1 | NTC thermistor, nominal 10 kOhm at 25 C | Confirm beta, tolerance, encapsulation, and part number |
| 1 | GL5539 LDR (5 mm photoresistor) | Light-level trend proxy only |
| 2 | 10 kOhm 1/4 W resistors | Fixed legs of the NTC and LDR dividers |
| 1 | 100 nF ceramic capacitor (104) | A0 node to GND; helps stabilize ADC input |
| 1 | Breadboard and about 6 male-male jumpers | |
| 1 | PC with Arduino IDE/AVR core and Python | Record installed versions |
| Optional | Digital multimeter and reference thermometer | Record make/model; use for calibration |

With a nominal 10 kOhm NTC and 10 kOhm fixed resistor, the ideal NTC divider
is at mid-scale near 25 C. The beta and R25 values in `config.json` are
provisional until verified against the actual sensor and calibration data.
Record actual purchase prices and source; no costs or instrument models are
invented here.
