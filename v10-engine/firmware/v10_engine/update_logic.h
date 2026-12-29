// Pure helpers of the WiFi update (no hardware calls: unit-tested on the PC in
// firmware/test/test_engine_logic.cpp). Used by wifi_update.h.
#pragma once
#include <stdint.h>
#include <string.h>

namespace upd {

enum class Net : uint8_t { Off, Joining, Station, AccessPoint };

// update password: 8..63 printable characters, no spaces (it is also the WPA2 key of the
// engine's own network, and WPA2 needs at least 8)
inline bool passwordOk(const char* p) {
  size_t n = strlen(p);
  if (n < 8 || n > 63) return false;
  for (size_t i = 0; i < n; i++)
    if (p[i] < 33 || p[i] > 126) return false;
  return true;
}
// network name: 1..32 characters
inline bool ssidOk(const char* s) {
  size_t n = strlen(s);
  return n >= 1 && n <= 32;
}
// network key: empty (open network) or 8..63 characters
inline bool keyOk(const char* k) {
  size_t n = strlen(k);
  return n == 0 || (n >= 8 && n <= 63);
}
// 1.4.0: every firmware of this engine carries this text. PlatformIO calls every project's file firmware.bin;
// a file without the text is some other program (or older than 1.4.0) and would leave an engine that only a
// USB cable can bring back, so the upload page refuses it.
constexpr char FW_MARK[] = "V8-display-engine-firmware";
// looks for the text while the file comes in, in pieces of any size (works because its first letter does not
// come again further on)
struct MarkFinder {
  uint8_t hit = 0;               // letters that fit so far
  bool found = false;
  void feed(const uint8_t* b, size_t n) {
    for (size_t i = 0; i < n && !found; i++) {
      hit = b[i] == (uint8_t)FW_MARK[hit] ? hit + 1 : (b[i] == (uint8_t)FW_MARK[0] ? 1 : 0);
      found = FW_MARK[hit] == 0;
    }
  }
};
// START ring in update mode. Mostly ON with short dips, so it can never be read as a
// fault code (those are mostly dark with N flashes): 1 dip every 2 s = joined a network,
// 2 dips = the engine's own network, fast flicker = joining or an upload in progress.
inline float ringLevel(Net net, bool uploading, uint32_t now) {
  if (uploading || net == Net::Joining) return ((now / 80) % 2) ? 1.0f : 0.2f;
  uint32_t t = now % 2000;
  uint8_t dips = net == Net::AccessPoint ? 2 : 1;
  for (uint8_t i = 0; i < dips; i++) {
    uint32_t a = 1500 + i * 250;
    if (t >= a && t < a + 120) return 0.0f;
  }
  return 1.0f;
}

}  // namespace upd
