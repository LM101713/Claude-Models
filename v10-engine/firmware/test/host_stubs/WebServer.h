#pragma once
#include <Arduino.h>
enum HTTPMethod { HTTP_GET, HTTP_POST };
enum HTTPAuthMethod { BASIC_AUTH, DIGEST_AUTH };
enum HTTPUploadStatus { UPLOAD_FILE_START, UPLOAD_FILE_WRITE, UPLOAD_FILE_END, UPLOAD_FILE_ABORTED };
struct HTTPUpload { HTTPUploadStatus status; String filename; size_t totalSize, currentSize; uint8_t buf[1436]; };
struct WebServer {
  typedef void (*Fn)();
  explicit WebServer(int) {}
  void on(const char*, HTTPMethod, Fn, Fn = nullptr) {} void begin() {} void stop() {} void handleClient() {}
  bool authenticate(const char*, const char*) { return true; } void requestAuthentication(HTTPAuthMethod = BASIC_AUTH, const char* = nullptr) {}
  void send(int, const char*, const char*) {} HTTPUpload& upload();
};
