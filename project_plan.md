# Team 8C PBL project

## Objective

Build an offline-first photovoltaic monitoring dashboard using an Arduino
Uno, a nominal 10 kOhm NTC thermistor, and an LDR. Use 10 kOhm fixed
resistors for both sensor dividers. Estimate PV output with a deterministic
NOCT model and relative efficiency versus temperature, visualize illustrative
I-V/P-V curves, and show persistent temperature-model residual and
over-temperature alerts.

## Scope and limits

- The Arduino Uno with ATmega328P is the only hardware target:
  A0/A1, 10-bit ADC, 5 V, 9600-baud serial.
- The offline simulator supports software development without hardware.
- The LDR output is an uncalibrated light-level proxy, not a pyranometer.
- Model power and curves are estimates; the current design does not measure
  panel voltage, current, or electrical power.
- The NTC beta value (3950 K) in `config.json` is provisional. The required
  sensor is 10 kOhm at 25 C; the pictured `10D-9` component appears to be a
  roughly 10 Ohm inrush limiter and is not suitable for temperature sensing.
- The 60 C trip / 55 C clear thresholds are provisional and must be checked
  against the selected panel datasheet.
- Hardware results, calibration data, and setup evidence are pending.
- An Arduino Uno Wokwi project exercises the primary firmware with simulated
  inputs; it is software-only and does not replace physical validation.

## Acceptance criteria

1. `python -m unittest discover -s tests -v` passes without attached hardware.
2. Python modules compile with `python -m compileall -q best_topic8c tests`.
3. Dashboard starts from this directory and runs in simulator mode.
4. Arduino Uno firmware compiles for `arduino:avr:uno`.
5. Serial JSON lines with valid ADC fields process; malformed lines and ADC
   saturation are handled safely.
6. Documentation includes Arduino wiring, BOM, validation procedure, and the
   limitations of simulated versus measured data.

## Work breakdown

1. Implement deterministic NOCT/PV model and illustrative curves.
2. Implement NTC/LDR conversion and saturation handling.
3. Add residual and over-temperature hysteresis detectors, serial ingestion,
   and offline simulator.
4. Build the Streamlit dashboard with explicit estimated-versus-measured
   labeling.
5. Validate code and the primary Arduino Uno firmware in software.
6. Build hardware, identify and calibrate the NTC, collect one-day raw data,
   and compare measured readings with the model.
7. Finalize the IEEE report, figures, tools/BOM, poster, slides, video,
   references, and signed contribution/declaration from verified evidence.

## Suggested report sections

1. Introduction and related work
2. Methodology and system design
3. Hardware, firmware, and software implementation
4. Experimental setup, calibration, procedure, and safety
5. Results, error analysis, limitations, and discussion
6. Conclusion, future work, and IEEE references
