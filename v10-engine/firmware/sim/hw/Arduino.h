#pragma once
// Stand-in for the Arduino core. Every call that costs time on the real chip lets the simulated
// clock run on by about as much, so millis() can change between two lines of loop(), as it does
// on the ESP32. (Until 1.3.0 the clock stood still inside loop() and hid a real bug: "turning
// the knob sends the engine to sleep".) The times are estimates, not measured on a chip.
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <ctype.h>
#include <string>
#include <algorithm>
#include "sim_world.h"
#include "esp32_parts.h"
using std::min; using std::max;
#define PI 3.14159265358979f
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define CHANGE 3
#define IRAM_ATTR
#define ARDUINO_ISR_ATTR
#define SERIAL_8N1 0
#define ADC_11db 3
#define PROGMEM
#define ESP_ARDUINO_VERSION_MAJOR 2
#include "config_pins.h"

struct String {
  std::string s;
  String() {} String(const char* c) : s(c) {} String(char c) : s(1, c) {}
  unsigned length() const { return (unsigned)s.size(); }
  int indexOf(char c) const { auto p = s.find(c); return p == std::string::npos ? -1 : (int)p; }
  String substring(int a) const { return String(s.substr(a).c_str()); }
  String substring(int a, int b) const { return String(s.substr(a, b - a).c_str()); }
  void toLowerCase() { for (auto& c : s) c = (char)tolower(c); }
  void trim() { while (!s.empty() && isspace((unsigned char)s.back())) s.pop_back(); size_t i = 0; while (i < s.size() && isspace((unsigned char)s[i])) i++; s.erase(0, i); }
  float toFloat() const { return (float)atof(s.c_str()); }
  long toInt() const { return atol(s.c_str()); }
  bool operator==(const char* c) const { return s == c; }
  bool operator!=(const char* c) const { return s != c; }
  String& operator+=(char c) { s += c; return *this; }
  String& operator=(const char* c) { s = c; return *this; }
  const char* c_str() const { return s.c_str(); }
};
struct HardwareSerial {
  bool console = false;
  uint64_t txDoneNs = 0;
  void sent(size_t n) {                // 115200 baud with room for 128 characters: a longer text makes the firmware wait
    const uint64_t CH = 86806, now = sim::W.us * 1000ULL + sim::W.ns;
    txDoneNs = max(txDoneNs, now) + n * CH;
    sim::spend(txDoneNs > now + 128 * CH ? txDoneNs - now - 128 * CH : 3000);
  }
  void begin(unsigned long, int = 0, int = -1, int = -1) {}
  int available() { sim::spend(1900); return console ? (int)sim::W.serialIn.size() : 0; }
  int read() { sim::spend(1500); if (!console || sim::W.serialIn.empty()) return -1; char c = sim::W.serialIn[0]; sim::W.serialIn.erase(0, 1); return (unsigned char)c; }
  void out(const char* t) { if (console) { sim::W.serialOut += t; sent(strlen(t)); } }
  void printf(const char* f, ...) __attribute__((format(printf, 2, 3))) {
    char b[400]; va_list ap; va_start(ap, f); vsnprintf(b, sizeof b, f, ap); va_end(ap); out(b); }
  void println(const char* t) { out(t); out("\n"); }
  void println() { out("\n"); }
};
extern HardwareSerial Serial, Serial2;
struct EspClass { void restart() { throw sim::ChipReset{"restarted by the firmware"}; } uint32_t getMinFreeHeap() { return 200000; } };
extern EspClass ESP;
inline uint32_t millis() {             // 32 bits, as on the ESP32: starts again at 0 after 49.7 days
  sim::spend(300);
  uint32_t ms = (uint32_t)((sim::W.us * 1000ULL + sim::W.ns) / 1000000ULL) + sim::W.msBase;
  sim::spend(300);
  return ms;
}
inline uint32_t micros() { sim::spend(300); return (uint32_t)(sim::W.us + sim::W.ns / 1000ULL); }
inline void delay(unsigned long ms) { sim::advanceUs((uint64_t)ms * 1000ULL); }
inline void delayMicroseconds(uint32_t us) { sim::advanceUs(us); }
inline void pinMode(uint8_t, uint8_t) {}
inline void digitalWrite(uint8_t pin, uint8_t v) { simPin(pin, v); }
int digitalRead(uint8_t pin);
uint32_t analogReadMilliVolts(uint8_t pin);
inline void analogSetPinAttenuation(uint8_t, int) {}
inline int digitalPinToInterrupt(uint8_t p) { return p; }
inline void attachInterrupt(int, void (*f)(), int) { sim::W.hallIsr = f; }
inline void noInterrupts() {}
inline void interrupts() {}
inline void ledcSetup(uint8_t, uint32_t, uint8_t) {}
inline void ledcAttachPin(uint8_t, uint8_t) {}
inline void ledcWrite(uint8_t, uint32_t duty) { sim::spend(2500); sim::W.ring = sqrt(duty / 1023.0); }   // back to the 0..1 level
