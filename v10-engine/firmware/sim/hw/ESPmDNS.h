#pragma once
#include <Arduino.h>
struct MDNSResponder {
  bool begin(const char*) { sim::W.mdnsOn = true; return true; }
  void addService(const char*, const char*, uint16_t) {}
  void end() { sim::W.mdnsOn = false; }
};
extern MDNSResponder MDNS;
