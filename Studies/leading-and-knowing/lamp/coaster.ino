/* The coaster itself: an HX711 with a 1 kg load cell, a ring of warm white LEDs behind a diffuser on one PWM pin, a DS3231 clock, a tilt switch, a
   battery on an analogue pin. No radio. Any small Arduino will do (tested as a sketch only: the thinking part, lamp.h, is tested in
   test_lamp.cpp; this file has not yet run on a built device). Libraries: HX711 (bogde), RTClib (Adafruit). */
#include <HX711.h>
#include <RTClib.h>
#include "lamp.h"

const int DOUT = 2, SCK_ = 3, TILT = 4, LIGHT = 9, BATTERY = A0;
const float GRAMS_PER_COUNT = 1 / 420.0;      /* set with a known weight */
const uint8_t MOST_LIGHT = 90;                /* of 255: what the LEDs give at most; chosen to be seen across a table, not across a room */

HX711 scale; RTC_DS3231 clock_; Lamp lamp;

void setup() {
  pinMode(TILT, INPUT_PULLUP); pinMode(LIGHT, OUTPUT); analogWrite(LIGHT, 0); Serial.begin(9600);
  scale.begin(DOUT, SCK_); clock_.begin(); if (clock_.lostPower()) clock_.adjust(DateTime(F(__DATE__), F(__TIME__)));
  delay(500); scale.tare(15);                 /* switched on with nothing on it */
}

void loop() {
  static uint32_t next = 0; if ((int32_t)(millis() - next) < 0) return; next = millis() + 250;
  bool answers = scale.wait_ready_timeout(200), charged = analogRead(BATTERY) > 600;
  float g = answers ? scale.get_value(1) * GRAMS_PER_COUNT : 0; DateTime t = clock_.now();
  uint8_t light = lamp.step(millis(), t.hour() * 60 + t.minute(), g, answers && charged, digitalRead(TILT) == LOW);
  analogWrite(LIGHT, (uint16_t)light * MOST_LIGHT / 255);
  if (Serial.read() == '?') { Serial.print(F("today ")); Serial.println(lamp.today()); for (uint8_t d = 0; d < 7; d++) { Serial.print(d + 1); Serial.print(F(" days ago ")); Serial.println(lamp.day_ago(d)); } }
}
