#pragma once
#include <Arduino.h>
struct Preferences {
  bool begin(const char*, bool = false) { return true; } void end() {}
  long get(const char* k, long d) { auto it = sim::W.nvs.find(k); return it == sim::W.nvs.end() ? d : it->second; }
  bool getBool(const char* k, bool d) { return get(k, d) != 0; } int16_t getShort(const char* k, int16_t d) { return (int16_t)get(k, d); }
  uint16_t getUShort(const char* k, uint16_t d) { return (uint16_t)get(k, d); } uint32_t getULong(const char* k, uint32_t d) { return (uint32_t)get(k, d); }
  void putBool(const char* k, bool v) { sim::W.nvs[k] = v; } void putShort(const char* k, int16_t v) { sim::W.nvs[k] = v; }
  void putUShort(const char* k, uint16_t v) { sim::W.nvs[k] = v; } void putULong(const char* k, uint32_t v) { sim::W.nvs[k] = (long)v; }
  size_t getString(const char* k, char* buf, size_t n) {
    auto it = sim::W.nvsStr.find(k); if (it == sim::W.nvsStr.end() || n == 0) return 0;
    strncpy(buf, it->second.c_str(), n - 1); buf[n - 1] = 0; return strlen(buf);
  }
  void putString(const char* k, const char* v) { sim::W.nvsStr[k] = v; }
};
