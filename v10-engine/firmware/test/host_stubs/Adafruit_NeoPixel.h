#pragma once
#include <Arduino.h>
#define NEO_GRB 0
#define NEO_KHZ800 0
struct Adafruit_NeoPixel {
  Adafruit_NeoPixel(uint16_t, int16_t, int) {}
  void begin() {} void show() {} void clear() {} void setPixelColor(uint16_t, uint8_t, uint8_t, uint8_t) {} void setBrightness(uint8_t) {}
};
