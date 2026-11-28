#!/bin/bash
# Compile-check firmware/v10_engine/main.cpp on this computer (no ESP32 toolchain needed):
# g++ -fsyntax-only against small stand-in headers in firmware/test/host_stubs. It catches
# typos and type errors before you flash; it does not replace the real PlatformIO build.
set -e
cd "$(dirname "$0")/../firmware/v10_engine"
g++ -std=gnu++17 -fsyntax-only -Wall -I../test/host_stubs -I. main.cpp
echo "FIRMWARE SYNTAX: OK"
