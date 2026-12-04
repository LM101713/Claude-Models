#pragma once
#include <Arduino.h>
struct Preferences {
  bool begin(const char*, bool = false) { return true; } void end() {}
  bool getBool(const char*, bool d) { return d; } int16_t getShort(const char*, int16_t d) { return d; }
  uint16_t getUShort(const char*, uint16_t d) { return d; } uint32_t getULong(const char*, uint32_t d) { return d; }
  size_t getString(const char*, char*, size_t) { return 0; } void putString(const char*, const char*) {}
  void putBool(const char*, bool) {} void putShort(const char*, int16_t) {} void putUShort(const char*, uint16_t) {} void putULong(const char*, uint32_t) {}
};
