# Arduino Uno hardware validation procedure

This procedure is pending. No physical hardware has yet been confirmed or
calibrated; expected values below are calculations, not measured results.

1. Identify the NTC by its datasheet/part number. It must be nominally
   10 kΩ at 25 C. The pictured `10D-9` component appears to be an
   approximately 10 Ω inrush-current limiter, not a sensing thermistor; do
   not install it as the temperature probe. With USB unplugged, verify the
   fixed resistors on a multimeter.
2. Wire the Uno as in `circuit_wiring.md`, flash
   `hardware/firmware/arduino_uno_topic8c/arduino_uno_topic8c.ino`, and use
   9600 baud. Expect one JSON line per second with `ntc_adc` and `ldr_adc`.
3. If R25 and the fixed resistor are both 10 kΩ, the ideal NTC code is near
   512 at 25 C. Carefully warm the probe with your fingers: NTC resistance
   and ADC code should fall, while the dashboard temperature rises.
4. Calibrate the NTC against a reference thermometer at three or more stable
   temperatures (cold, room, and warm). Record raw ADC counts, measured
   resistance, thermometer reading, date/time, and conditions. Fit R25 and
   beta, update `config.json`, and validate against an independent point.
   Keep a non-waterproof probe sealed and keep the Arduino/breadboard dry.
5. Record the LDR code in darkness and in bright light; update the dark and
   bright mapping endpoints in `config.json`. Confirm only the trend until
   calibrated against a reference instrument.
6. Collect timestamped light and panel-temperature logs for at least one
   full day. Preserve raw capture unchanged; store processed data separately.
   Record ambient temperature and test conditions too.
7. Record the panel datasheet values used for estimates. The 60 C / 55 C
   over-temperature thresholds in `config.json` are provisional; confirm
   before treating them as limits.
8. For dashboard serial testing, close Arduino Serial Monitor, select the
   port shown under Arduino IDE **Tools > Port**, and use 9600 baud. If no
   bytes arrive, verify the cable, COM port, firmware, and that no other
   program holds the port.

Record actual instrument make/model, measured resistor values, calibration
table, sampling interval, date/time, and conditions. Compare model and
measured values only after collecting real data. The Arduino Uno Wokwi project
can exercise the firmware with simulated sensor inputs, but it is not hardware
validation.
