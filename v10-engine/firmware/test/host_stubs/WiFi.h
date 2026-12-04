// Host stub: only for a syntax / type check of main.cpp (g++ -fsyntax-only).
#pragma once
#include <Arduino.h>
enum { WIFI_OFF = 0, WIFI_STA = 1, WIFI_AP = 2 };
enum { WL_IDLE_STATUS = 0, WL_CONNECTED = 3, WL_DISCONNECTED = 6 };
struct IPAddress { String toString() const { return String(""); } };
struct WiFiClass {
  void persistent(bool) {} bool mode(int) { return true; } void macAddress(uint8_t*) {}
  bool softAP(const char*, const char*) { return true; } bool softAPdisconnect(bool = false) { return true; }
  int begin(const char*, const char*) { return 0; } bool disconnect(bool = false, bool = false) { return true; }
  int status() { return 0; } IPAddress localIP() { return IPAddress(); }
};
extern WiFiClass WiFi;
