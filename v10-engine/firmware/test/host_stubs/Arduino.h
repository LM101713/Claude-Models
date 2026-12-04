// Host stubs: only for a syntax / type check of main.cpp (g++ -fsyntax-only).
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <string>
#include <algorithm>
using std::min; using std::max;
#define PI 3.14159265358979f
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define CHANGE 3
#define RISING 1
#define FALLING 2
#define IRAM_ATTR
#define SERIAL_8N1 0
#define ADC_11db 3
#define PROGMEM
#define ESP_ARDUINO_VERSION_MAJOR 2
struct String {
  std::string s;
  String() {} String(const char* c) : s(c) {} String(char c) : s(1, c) {}
  unsigned length() const { return s.size(); }
  int indexOf(char c) const { auto p = s.find(c); return p == std::string::npos ? -1 : (int)p; }
  String substring(int a) const { return String(s.substr(a).c_str()); }
  String substring(int a, int b) const { return String(s.substr(a, b - a).c_str()); }
  void toLowerCase() {} void trim() {}
  float toFloat() const { return (float)atof(s.c_str()); }
  long toInt() const { return atol(s.c_str()); }
  bool operator==(const char* c) const { return s == c; }
  bool operator!=(const char* c) const { return s != c; }
  String& operator+=(char c) { s += c; return *this; }
  const char* c_str() const { return s.c_str(); }
};
struct HardwareSerial {
  void begin(unsigned long, int = 0, int = -1, int = -1) {}
  int available() { return 0; } int read() { return -1; }
  template <class... A> void printf(const char*, A...) {}
  template <class T> void println(T) {} void println() {}
  template <class T> void print(T) {}
};
extern HardwareSerial Serial, Serial2;
struct EspClass { void restart() {} uint32_t getMinFreeHeap() { return 0; } uint32_t getFreeHeap() { return 0; } };
extern EspClass ESP;
unsigned long millis(); unsigned long micros(); void delay(unsigned long);
void pinMode(uint8_t, uint8_t); int digitalRead(uint8_t); void digitalWrite(uint8_t, uint8_t);
uint32_t analogReadMilliVolts(uint8_t); void analogSetPinAttenuation(uint8_t, int);
int digitalPinToInterrupt(uint8_t); void attachInterrupt(int, void (*)(), int);
void ledcSetup(uint8_t, uint32_t, uint8_t); void ledcAttachPin(uint8_t, uint8_t); void ledcWrite(uint8_t, uint32_t);
#define ARDUINO_ISR_ATTR
