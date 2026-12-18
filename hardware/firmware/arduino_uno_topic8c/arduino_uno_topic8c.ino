#include <Arduino.h>

// Arduino Uno/Nano (ATmega328P): 5 V dividers, A0 = NTC, A1 = LDR.
// Each output is the average of eight 10-bit ADC readings, once per second.
static const uint8_t NTC_PIN = A0;
static const uint8_t LDR_PIN = A1;
static const uint8_t SAMPLES = 8;
static const unsigned long SAMPLE_INTERVAL_MS = 1000;
static unsigned long lastSampleMs = 0;

static int readAveraged(uint8_t pin) {
  unsigned long sum = 0;
  for (uint8_t i = 0; i < SAMPLES; ++i) {
    sum += analogRead(pin);
  }
  return static_cast<int>(sum / SAMPLES);
}

void setup() {
  Serial.begin(9600);
}

void loop() {
  const unsigned long now = millis();
  if (now - lastSampleMs < SAMPLE_INTERVAL_MS) {
    return;
  }
  lastSampleMs = now;

  Serial.print("{\"ts_ms\":");
  Serial.print(now);
  Serial.print(",\"ntc_adc\":");
  Serial.print(readAveraged(NTC_PIN));
  Serial.print(",\"ldr_adc\":");
  Serial.print(readAveraged(LDR_PIN));
  Serial.println("}");
}
