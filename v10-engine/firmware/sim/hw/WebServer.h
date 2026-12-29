#pragma once
// Simulator stand-in for the ESP32 WebServer: a scenario queues requests (sim::W.httpQueue),
// handleClient() serves one. An upload is fed to the firmware in 1436-byte pieces and takes
// simulated time (30 ms a piece), exactly like the real server: handleClient() does not
// return until the whole file is in, so the watchdog must be fed from the upload handler.
// If the phone goes silent half way the real server waits for the next byte without a time
// limit (Arduino-ESP32 2.0.17, WebServer Parsing.cpp, _uploadReadByte), and so does this one.
#include <Arduino.h>
enum HTTPMethod { HTTP_GET, HTTP_POST };
enum HTTPAuthMethod { BASIC_AUTH, DIGEST_AUTH };
enum HTTPUploadStatus { UPLOAD_FILE_START, UPLOAD_FILE_WRITE, UPLOAD_FILE_END, UPLOAD_FILE_ABORTED };
struct HTTPUpload { HTTPUploadStatus status; String filename; size_t totalSize = 0, currentSize = 0; uint8_t buf[1436]; };
struct WebServer {
  typedef void (*Fn)();
  struct Route { std::string uri; HTTPMethod m; Fn fn, ufn; };
  std::vector<Route> routes;
  sim::World::Http cur;
  HTTPUpload up;
  explicit WebServer(int) {}
  void on(const char* uri, HTTPMethod m, Fn fn, Fn ufn = nullptr) { routes.push_back({uri, m, fn, ufn}); }
  void begin() { sim::W.webOn = true; }
  void stop() { sim::W.webOn = false; }
  bool authenticate(const char* user, const char* pass) { return cur.user == user && cur.pass == pass; }
  void requestAuthentication(HTTPAuthMethod = BASIC_AUTH, const char* = nullptr) { sim::W.httpLastCode = 401; sim::W.httpLastBody = "password needed"; }
  void send(int code, const char*, const char* body) { sim::W.httpLastCode = code; sim::W.httpLastBody = body; }
  HTTPUpload& upload() { return up; }
  void handleClient() {
    if (!sim::W.webOn || sim::W.httpQueue.empty()) return;
    cur = sim::W.httpQueue.front();
    sim::W.httpQueue.erase(sim::W.httpQueue.begin());
    sim::W.httpLastCode = 404; sim::W.httpLastBody.clear();
    for (auto& r : routes) {
      if (r.uri != cur.uri || (r.m == HTTP_POST) != cur.post) continue;
      if (r.ufn) {
        up.filename = "firmware.bin"; up.totalSize = 0; up.currentSize = 0; up.status = UPLOAD_FILE_START; r.ufn();
        size_t n = cur.body.size(), sent = 0;
        size_t stopAt = cur.breakOff ? n / 2 : n;
        while (sent < stopAt) {
          size_t c = std::min((size_t)1436, stopAt - sent);
          memcpy(up.buf, cur.body.data() + sent, c);
          up.currentSize = c; up.status = UPLOAD_FILE_WRITE; r.ufn();
          sent += c; up.totalSize = sent;
          sim::advanceUs(30000);
        }
        if (cur.breakOff == 2) { sim::W.httpLastCode = 0; while (true) sim::advanceUs(10000); }     // ends in a watchdog restart
        up.currentSize = 0;
        up.status = cur.breakOff ? UPLOAD_FILE_ABORTED : UPLOAD_FILE_END; r.ufn();
        if (cur.breakOff) { sim::W.httpLastCode = 0; return; }
      }
      r.fn();
      return;
    }
  }
};
