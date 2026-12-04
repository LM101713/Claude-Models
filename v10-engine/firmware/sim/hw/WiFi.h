#pragma once
// Simulator stand-in for the ESP32 WiFi library: records what the firmware does with the
// radio. A station joins after 3 s if the room has that network with that key.
#include <Arduino.h>
enum { WIFI_OFF = 0, WIFI_STA = 1, WIFI_AP = 2 };
enum { WL_IDLE_STATUS = 0, WL_CONNECTED = 3, WL_DISCONNECTED = 6 };
struct IPAddress { String toString() const { return String("192.168.1.50"); } };
struct WiFiClass {
  void persistent(bool) {}
  bool mode(int m) { sim::W.wifiMode = m; if (m != WIFI_OFF) sim::W.wifiEverOn = true; return true; }
  void macAddress(uint8_t* m) { const uint8_t mac[6] = {0x24, 0x6F, 0x28, 0x11, 0xA7, 0xC4}; memcpy(m, mac, 6); }
  bool softAP(const char* ssid, const char* key) { sim::W.apName = ssid; sim::W.apKey = key; return true; }
  bool softAPdisconnect(bool = false) { sim::W.apName.clear(); sim::W.apKey.clear(); return true; }
  int begin(const char* ssid, const char* key) { sim::W.staSsid = ssid; sim::W.staKey = key; sim::W.staBeginUs = sim::W.us; return 0; }
  bool disconnect(bool = false, bool = false) { sim::W.staSsid.clear(); sim::W.staKey.clear(); return true; }
  int status() {
    bool there = sim::W.wifiMode == WIFI_STA && !sim::W.routerSsid.empty() && sim::W.routerSsid == sim::W.staSsid &&
                 sim::W.routerKey == sim::W.staKey && sim::W.us - sim::W.staBeginUs > 3000000ULL;
    return there ? WL_CONNECTED : WL_DISCONNECTED;
  }
  IPAddress localIP() { return IPAddress(); }
};
extern WiFiClass WiFi;
