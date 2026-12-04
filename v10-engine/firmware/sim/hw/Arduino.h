#pragma once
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
  void begin(unsigned long, int = 0, int = -1, int = -1) {}
  int available() { return console ? (int)sim::W.serialIn.size() : 0; }
  int read() { if (!console || sim::W.serialIn.empty()) return -1; char c = sim::W.serialIn[0]; sim::W.serialIn.erase(0, 1); return (unsigned char)c; }
  void printf(const char* f, ...) __attribute__((format(printf, 2, 3))) {
    char b[400]; va_list ap; va_start(ap, f); vsnprintf(b, sizeof b, f, ap); va_end(ap); if (console) sim::W.serialOut += b; }
  void println(const char* t) { if (console) { sim::W.serialOut += t; sim::W.serialOut += "\n"; } }
  void println() { if (console) sim::W.serialOut += "\n"; }
};
extern HardwareSerial Serial, Serial2;
struct EspClass { void restart() { sim::W.restarts++; } uint32_t getMinFreeHeap() { return 200000; } };
extern EspClass ESP;
inline unsigned long millis() { return (unsigned long)(sim::W.us / 1000ULL); }
inline void delay(unsigned long ms) { sim::advanceUs((uint64_t)ms * 1000ULL); }
inline void pinMode(uint8_t, uint8_t) {}
int digitalRead(uint8_t pin);
uint32_t analogReadMilliVolts(uint8_t pin);
inline void analogSetPinAttenuation(uint8_t, int) {}
inline int digitalPinToInterrupt(uint8_t p) { return p; }
inline void attachInterrupt(int, void (*f)(), int) { sim::W.hallIsr = f; }
inline void ledcSetup(uint8_t, uint32_t, uint8_t) {}
inline void ledcAttachPin(uint8_t, uint8_t) {}
inline void ledcWrite(uint8_t, uint32_t duty) { sim::W.ring = sqrt(duty / 1023.0); }   // back to the 0..1 level
