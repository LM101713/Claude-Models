#pragma once
// Simulator stand-in for the ESP32 Update library. A "good" firmware file starts with the
// ESP32 image magic byte 0xE9 and ends with the marker the scenario puts there (standing in
// for the check sum the real library verifies in end()).
#include <Arduino.h>
#define UPDATE_SIZE_UNKNOWN 0xFFFFFFFF
struct UpdateClass {
  std::string tail;
  bool begin(size_t) { sim::W.updRunning = true; sim::W.updErr = false; sim::W.updBytes = 0; sim::W.updGood = false; tail.clear(); return true; }
  size_t write(uint8_t* b, size_t n) {
    if (!sim::W.updRunning) return 0;
    if (sim::W.updBytes == 0 && n) { sim::W.updFirst = b[0]; if (b[0] != 0xE9) { sim::W.updErr = true; return 0; } }
    sim::W.updBytes += (uint32_t)n;
    tail.append((const char*)b, n); if (tail.size() > 8) tail.erase(0, tail.size() - 8);
    return n;
  }
  bool end(bool = false) {
    if (!sim::W.updRunning || sim::W.updErr) return false;
    sim::W.updRunning = false;
    sim::W.updGood = tail.size() >= 7 && tail.substr(tail.size() - 7) == "GOODIMG";
    if (!sim::W.updGood) { sim::W.updErr = true; return false; }
    sim::W.updSlotSwitched = true;               // the other slot becomes the one to start from
    return true;
  }
  bool hasError() { return sim::W.updErr; }
  void abort() { sim::W.updRunning = false; }
  void printError(HardwareSerial& s) { s.println("update error: not a good firmware file"); }
};
extern UpdateClass Update;
