# Arduino Uno sensor wiring (sensors-only version)

Use the Arduino board's **5V** and GND rails for both dividers. Unplug USB
before wiring or changing connections.

```text
5V ── 10 kΩ fixed ──┬── A0 ── 10 kΩ NTC ── GND
                    └── 100 nF ── GND
5V ── 10 kΩ fixed ──┬── A1 ── LDR GL5539 ── GND
```

| From | To |
|---|---|
| 5V | One end of both 10 kΩ fixed resistors |
| A0 | Junction of the NTC fixed resistor, NTC, and 100 nF capacitor |
| A1 | Junction of the LDR fixed resistor and LDR |
| GND | Other ends of the NTC, LDR, and 100 nF capacitor |

- **Required sensor:** nominal 10 kΩ NTC at 25 C, with beta confirmed from
  its datasheet or calibration. The pictured part marked `10D-9` appears to
  be a roughly 10 Ω inrush limiter; verify its datasheet and do not use it as
  a temperature sensor.
- **NTC (A0):** The NTC is the lower divider leg, so
  `R_NTC = R_fixed × N / (1023 − N)`. With R25 = R_fixed = 10 kΩ and
  provisional beta 3950 K, the expected ideal codes are near 512 at 25 C,
  403 at 35 C, and 204 at 60 C. These are calculated values, not measured
  readings. ADC endpoints are treated as saturated. Update R25 and beta in
  `config.json` only after identifying/calibrating the sensor.
- **100 nF capacitor:** connect between A0 and GND to help stabilize the
  analog input.
- **LDR (A1):** brighter light generally lowers the ADC code. The software
  maps it to a bounded light proxy, not calibrated W/m². Record dark and
  bright codes and update `ldr_dark_adc` and `ldr_bright_adc`.
- The Uno ADC is 10-bit (0–1023), and its analog input must stay within
  GND and 5V. Do not connect panel voltage to the analog pins.
- Firmware JSON lines are sent at 9600 baud, once per second.

The local Arduino Uno Wokwi project in
`hardware/firmware/arduino_uno_topic8c/wokwi/` models the analog sensor modules
and primary firmware, but it does not verify physical wiring or sensor
accuracy.
