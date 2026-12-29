// =============================================================================
// Firmware update over WiFi (1.3.0, decisions D108 and D117)
//
// WiFi is OFF in normal use: this file never touches the radio unless update mode
// is started (main.cpp: console command `update`, or START held for 10 s at
// power-on). In update mode the motor is off and the engine does nothing else.
//
// How a new firmware gets in
//   The engine makes its own WiFi network "V8-ENGINE-xxxx" (or joins a network whose
//   name and key were saved with the `wifi` commands; if that fails within 15 s it
//   falls back to its own network). A phone or laptop on that network opens
//   http://192.168.4.1 , gives the update password and picks the firmware.bin file.
//   No program on the PC has to accept a connection, so no firewall is in the way.
//
// Passwords
//   One update password (8 to 63 characters), set with `otapass` on the USB console
//   and kept in NVS, never in the code. It is the key of the engine's own network and
//   the password of the upload page (user name "v8"). With no password set, update
//   mode refuses to start.
//
// A bad firmware cannot lock the engine out
//   The ESP32 has two firmware slots. An upload goes into the other slot and starts
//   "on trial". Only after it has run UPDATE_TRIAL_MS without a crash or a watchdog
//   reset does it mark itself as good (confirmIfHealthy). If it crashes or resets
//   before that, the bootloader goes back to the firmware that was there before.
//   The check sum of the upload is verified before the slot is switched at all, and so is
//   that it is a firmware of this engine (FW_MARK, 1.4.0).
// =============================================================================
#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <Update.h>
#include <Preferences.h>
#include <esp_ota_ops.h>
#include <esp_task_wdt.h>

#include "config.h"
#include "update_logic.h"

// Arduino-ESP32 marks a new firmware as good the moment it starts unless this returns
// true. We decide later, once it has really run (confirmIfHealthy below).
extern "C" bool verifyRollbackLater() { return true; }

namespace upd {

struct State {
  Net net = Net::Off;
  char ssid[33] = "";            // network to join ("" = always make our own)
  char key[65] = "";             // its key
  char pass[65] = "";            // update password
  char apName[20] = "";
  uint32_t joinSinceMs = 0;
  uint32_t lastActivityMs = 0;   // last page view or upload chunk with the right password (update-mode timeout)
  bool serverOn = false;
  bool uploading = false;
  bool uploadAuthed = false;
  bool uploadOk = false;
  bool uploadTried = false;      // an upload ended (for the console message)
  uint32_t uploadBytes = 0;
  MarkFinder mark;               // looks for FW_MARK in the file
  uint32_t restartAtMs = 0;      // 0 = no restart pending
  bool trialChecked = false;
  bool onTrial = false;          // this firmware is new and not yet confirmed
} st;

WebServer web(80);

// ---- stored names and passwords (NVS namespace "v10net") -------------------------
inline void load() {
  Preferences p;
  p.begin("v10net", true);
  p.getString("ssid", st.ssid, sizeof st.ssid);
  p.getString("key", st.key, sizeof st.key);
  p.getString("pass", st.pass, sizeof st.pass);
  p.end();
  if (!ssidOk(st.ssid)) st.ssid[0] = 0;
  if (!keyOk(st.key)) st.key[0] = 0;
  if (!passwordOk(st.pass)) st.pass[0] = 0;
}
inline void save() {
  Preferences p;
  p.begin("v10net", false);
  p.putString("ssid", st.ssid);
  p.putString("key", st.key);
  p.putString("pass", st.pass);
  p.end();
}

// ---- trial of a new firmware --------------------------------------------------------
inline bool pendingVerify() {
  esp_ota_img_states_t s;
  const esp_partition_t* run = esp_ota_get_running_partition();
  return run && esp_ota_get_state_partition(run, &s) == ESP_OK && s == ESP_OTA_IMG_PENDING_VERIFY;
}
inline const char* slotName() {
  const esp_partition_t* run = esp_ota_get_running_partition();
  return run ? run->label : "?";
}
// call from loop(): loopRunningMs = how long loop() has been running since this boot
inline void confirmIfHealthy(uint32_t loopRunningMs) {
  if (!st.trialChecked) {
    st.trialChecked = true;
    st.onTrial = pendingVerify();
    if (st.onTrial)
      Serial.printf("new firmware on trial: leave the power on for %lu s\n", (unsigned long)(UPDATE_TRIAL_MS / 1000UL));
  }
  if (st.onTrial && loopRunningMs >= UPDATE_TRIAL_MS) {
    st.onTrial = false;
    if (esp_ota_mark_app_valid_cancel_rollback() == ESP_OK) Serial.println("new firmware confirmed: it stays");
    else Serial.println("could not confirm the new firmware");
  }
}

// ---- the upload page -------------------------------------------------------------------
static const char PAGE[] PROGMEM =
    "<!doctype html><html><head><meta name=viewport content='width=device-width,initial-scale=1'>"
    "<title>V8 engine update</title><style>body{font-family:sans-serif;max-width:30em;margin:2em auto;padding:0 1em}"
    "input,button{font-size:1.1em;margin:.6em 0}</style></head><body><h2>V8 display engine</h2>"
    "<p>Firmware now: <b>" FW_VERSION "</b></p>"
    "<form method=POST action=/update enctype=multipart/form-data>"
    "<p>1. Pick the new <b>firmware.bin</b> file:</p><input type=file name=firmware accept=.bin required>"
    "<p>2. Press Update and wait about 1 minute. Do not switch the engine off.</p>"
    "<button>Update</button></form></body></html>";

inline bool authed() { return web.authenticate(UPDATE_USER, st.pass); }

inline void onPage() {
  if (!authed()) return web.requestAuthentication(BASIC_AUTH, "V8 engine update");
  st.lastActivityMs = millis();                // 1.4.0: only with the password, or any device that keeps asking keeps WiFi on
  web.send(200, "text/html", PAGE);
}

inline void onUploadChunk() {
  HTTPUpload& up = web.upload();
  esp_task_wdt_reset();                        // an upload takes far longer than the 5 s watchdog
  if (up.status == UPLOAD_FILE_START) st.uploadAuthed = authed();
  if (st.uploadAuthed) st.lastActivityMs = millis();
  if (up.status == UPLOAD_FILE_START) {
    st.uploadOk = false;
    st.uploadBytes = 0;
    st.mark = MarkFinder();
    st.uploading = st.uploadAuthed;
    if (!st.uploadAuthed) {
      Serial.println("update refused: wrong password");
      return;
    }
    Serial.printf("update: receiving %s\n", up.filename.c_str());
    if (!Update.begin(UPDATE_SIZE_UNKNOWN)) Update.printError(Serial);
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (!st.uploadAuthed || Update.hasError()) return;
    if (Update.write(up.buf, up.currentSize) != up.currentSize) Update.printError(Serial);
    st.uploadBytes += up.currentSize;
    st.mark.feed(up.buf, up.currentSize);
  } else if (up.status == UPLOAD_FILE_END) {
    st.uploading = false;
    if (!st.uploadAuthed) return;
    st.uploadTried = true;
    if (!st.mark.found) Serial.println("update: this is not a firmware of this engine (1.4.0 or newer)");
    // end(true): checks the image and only then makes the other slot the one to start from
    st.uploadOk = !Update.hasError() && st.uploadBytes >= UPDATE_MIN_BYTES && st.mark.found && Update.end(true);
    if (!st.uploadOk) {
      Update.abort();
      Update.printError(Serial);
    }
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    st.uploading = false;
    Update.abort();
    Serial.println("update: upload broken off, nothing changed");
  }
}

inline void onUploadDone() {
  if (!st.uploadAuthed || !authed()) return web.requestAuthentication(BASIC_AUTH, "V8 engine update");
  if (st.uploadOk) {
    web.send(200, "text/html", "<h2>Update received (" FW_VERSION " is being replaced)</h2><p>The engine restarts now. "
                               "Leave the power on for 1 minute.</p>");
    Serial.printf("update: %lu bytes written and checked - restarting\n", (unsigned long)st.uploadBytes);
    st.restartAtMs = millis() + 800;           // let the answer reach the browser first
    if (st.restartAtMs == 0) st.restartAtMs = 1;
  } else {
    web.send(200, "text/html", "<h2>Update FAILED</h2><p>The file was not a good firmware.bin for this engine. Nothing was changed. "
                               "<a href=/>Try again</a></p>");
    Serial.println("update: FAILED, the old firmware stays");
  }
}

inline void startServer() {
  if (st.serverOn) return;
  web.on("/", HTTP_GET, onPage);
  web.on("/update", HTTP_POST, onUploadDone, onUploadChunk);
  web.begin();
  st.serverOn = true;
}

inline void startAccessPoint() {
  uint8_t mac[6] = {0, 0, 0, 0, 0, 0};
  WiFi.macAddress(mac);
  snprintf(st.apName, sizeof st.apName, "V8-ENGINE-%02X%02X", mac[4], mac[5]);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(st.apName, st.pass);
  st.net = Net::AccessPoint;
  startServer();
  Serial.printf("UPDATE MODE: join the WiFi network \"%s\" (key = the update password),\n", st.apName);
  Serial.println("then open http://192.168.4.1 (user v8, the update password)");
}

// false + reason when update mode cannot start
inline bool begin(const char*& why) {
  if (!passwordOk(st.pass)) {
    why = "no update password yet: type  otapass <8 or more characters>";
    return false;
  }
  st.uploading = st.uploadOk = st.uploadTried = st.uploadAuthed = false;
  st.restartAtMs = 0;
  st.lastActivityMs = millis();
  WiFi.persistent(false);                      // names and keys live in our NVS only
  if (ssidOk(st.ssid)) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(st.ssid, st.key);
    st.net = Net::Joining;
    st.joinSinceMs = millis();
    Serial.printf("UPDATE MODE: joining \"%s\"...\n", st.ssid);
  } else {
    startAccessPoint();
  }
  return true;
}

inline void end() {
  if (st.serverOn) web.stop();
  st.serverOn = false;
  MDNS.end();
  WiFi.softAPdisconnect(true);
  WiFi.disconnect(true, false);
  WiFi.mode(WIFI_OFF);
  st.net = Net::Off;
  st.uploading = false;
}

// call from loop() while in update mode. Returns true when the firmware must restart
// (an upload finished). The caller does the restart.
inline bool handle() {
  // millis() here, never a time taken earlier in the loop pass: begin() and the upload
  // handlers stamp their times with millis(), and an unsigned "earlier minus later" wraps
  if (st.net == Net::Joining) {
    if (WiFi.status() == WL_CONNECTED) {
      st.net = Net::Station;
      startServer();
      MDNS.begin(UPDATE_HOSTNAME);
      MDNS.addService("http", "tcp", 80);
      Serial.printf("UPDATE MODE: on \"%s\". Open http://%s or http://" UPDATE_HOSTNAME ".local (user v8, the update password)\n",
                    st.ssid, WiFi.localIP().toString().c_str());
    } else if (millis() - st.joinSinceMs > UPDATE_JOIN_MS) {
      Serial.printf("could not join \"%s\": making the engine's own network instead\n", st.ssid);
      WiFi.disconnect(true, false);
      startAccessPoint();
    }
  }
  if (st.serverOn) web.handleClient();         // an upload is served in here and can take a minute
  return st.restartAtMs != 0 && (int32_t)(millis() - st.restartAtMs) >= 0;
}

inline bool radioOn() { return st.net != Net::Off; }

}  // namespace upd
