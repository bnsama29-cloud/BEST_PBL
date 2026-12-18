Team 8C - data status

Status: NOT READY FOR SUBMISSION. No physical sensor readings or calibration
records have been collected in this repository yet.

Do not treat results/offline_simulation.csv as raw measurement data. It is
deterministic software-generated sample data for exercising the dashboard.
It does not represent a measured day, a physical thermistor, a calibrated LDR,
or measured panel power.

After the hardware build, preserve the original logger output unchanged and
include a separate entry below for every raw file. For each file record:
- what was measured and the sensor/instrument used;
- units, sampling interval, and number of samples;
- local date/time and timezone;
- test location/conditions and panel orientation;
- calibration status and any instrument make/model/serial details.

Raw data files and calibration records: pending hardware work.
Processed datasets and analysis: keep separate from the untouched raw files.
The supplied `record_serial.py` logger writes raw JSONL lines unchanged and
records PC UTC receipt timestamps in a separate CSV sidecar. The sidecar is
not a sensor clock; firmware timestamps are elapsed milliseconds since boot.
Data owner/contact: Team 8C; update this record before making the data archive.

Primary data-acquisition target: Arduino Uno/Nano, A0 NTC and A1 LDR, JSON
serial at 9600 baud. The NTC must be nominally 10 kOhm at 25 C; the pictured
10D-9 part appears to be a 10 Ohm inrush limiter and has not been accepted as
a temperature sensor. Verify the actual part before collecting calibration
or temperature data.
