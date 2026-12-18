#include <Arduino.h>

// ESP32 backup only; the primary project board is Arduino Uno/Nano.
// Sensors-only build. Wiring is documented in hardware/circuit_wiring.md. Both inputs are ADC1
// pins (ADC2 is unusable while Wi-Fi is on), so no extra modules are needed.
// GPIO34: 3V3 -- 10k fixed -- ADC node -- 10k NTC -- GND, 100 nF node to GND
// GPIO35: 3V3 -- 10k fixed -- ADC node -- LDR (GL5539) -- GND
static const int NTC_PIN = 34;
static const int LDR_PIN = 35;
static const int SAMPLES = 8;                  // average out ADC noise
static const unsigned long SAMPLE_INTERVAL_MS = 1000;
static unsigned long lastSampleMs = 0;

static int readAveraged(int pin) {
  long sum = 0;
  for (int i = 0; i < SAMPLES; ++i) {
    sum += analogRead(pin);
  }
  return (int)(sum / SAMPLES);
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogSetPinAttenuation(NTC_PIN, ADC_11db);
  analogSetPinAttenuation(LDR_PIN, ADC_11db);
}

void loop() {
  const unsigned long now = millis();
  if (now - lastSampleMs < SAMPLE_INTERVAL_MS) {
    return;
  }
  lastSampleMs = now;

  // JSON-lines protocol: raw 12-bit codes, converted in Python.
  Serial.print("{\"ts_ms\":");
  Serial.print(now);
  Serial.print(",\"ntc_adc\":");
  Serial.print(readAveraged(NTC_PIN));
  Serial.print(",\"ldr_adc\":");
  Serial.print(readAveraged(LDR_PIN));
  Serial.println("}");
}
