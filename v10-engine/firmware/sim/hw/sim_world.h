// The simulated hardware the firmware runs against (see ../sim.cpp for the models).
#pragma once
#include <stdint.h>
#include <string>
#include <map>
#include <vector>

namespace sim {

struct ChipReset { const char* why; };  // thrown where the real ESP32 would restart (ESP.restart(), watchdog)

struct StepGen {                       // the STEP pulses as they reach the driver, and what the driver makes of them
  double pos = 0, v = 0;               // where the motor's magnetic field stands / how fast it turns, in 1/16 steps
  bool enabled = false;                // EN pin (driver outputs on)
  double stoppedFor = 0;               // seconds without a pulse (hold-current fallback)
};

struct Tmc {                           // TMC2209 registers (0.11 ohm sense resistors, MS1 = MS2 = GND on the board)
  uint32_t gconf = 0x1, chopconf = 0x10000053, pwmconf = 0xC10D0024, ihold_irun = 0x1F10;   // values after a chip reset
  double trimmerMa = 900;              // RMS current the module's trimmer screw asks for while the chip is not set up
  int microsteps() const { return (gconf & 0x80) ? 256 >> ((chopconf >> 24) & 15) : 8; }    // MS1 = MS2 = GND: 8
  double runMa() const {
    int cs = (ihold_irun >> 8) & 31;
    if (gconf & 1) return trimmerMa * (cs + 1) / 32.0;
    return (cs + 1) / 32.0 * ((chopconf & 0x20000) ? 0.180 : 0.325) / 0.13 / 1.41421356 * 1000.0;
  }
  double holdFrac() const { return ((ihold_irun & 31) + 1.0) / (((ihold_irun >> 8) & 31) + 1.0); }
  int pwmReg() const { return (pwmconf >> 24) & 15; }
  bool chopperOn() const { return (chopconf & 15) != 0; }
};

struct World {
  uint64_t us = 0;                     // simulated time
  uint64_t ns = 0;                     // ... and the part of the next 50 us step that has passed
  uint32_t msBase = 0;                 // added to millis(): lets a scenario jump ahead by days
  uint64_t passNs = 10000;             // time one pass of loop() takes besides the calls below
  StepGen sg;
  // --- settings of the scenario ---------------------------------------------------
  double adapterV = 12.0;              // wall adapter voltage (0 = unplugged, USB only)
  bool driverPresent = true;           // TMC2209 plugged in and its UART wired right
  bool hallConnected = true;
  int dirSign = +1;                    // -1 = motor coils wired so it turns backwards
  double dragNm = 0.05;                // friction torque at the crank
  double ripple = 0.3;                 // how uneven the friction is over a turn (0..1)
  double crankDeg0 = 200.0;            // crank angle at power-on
  double knob = 0.5;                   // 0..1
  double knobNoise = 0;                // share of knob readings that jump somewhere else (worn track)
  bool button = false;
  uint64_t buttonUntilUs = 0;          // if set: the held button lets go by itself at this time (power-on gestures)
  uint64_t sparkUntilUs = 0;           // START line pulled low by a spark until then
  double hallBop = 6.9, hallBrp = 3.2; // DRV5033AJ operate / release, mT
  double magnetB0 = 27.0;              // field at the sensor when the magnet is straight above, mT
  // --- driver (set by the firmware over UART) ----------------------------------------
  Tmc tmc;
  bool drvResetFlag = false, drvUvFlag = false, drvOverTemp = false;
  int uartWrites = 0, dropWrite = 0;   // count of settings sent; the one with this number gets lost (0 = none)
  double runMa = 0, holdFrac = 0.5;    // what the chip makes of its registers now
  // --- motor and crank ------------------------------------------------------------------
  double ia = 0, ib = 0;               // coil currents, A
  double pCoils = 0;                   // power the driver puts into the coils, W (negative: the motor feeds back)
  double pwmAuto = 0, pkA = 0, pkB = 0; bool sA = true, sB = true;   // the driver's own current regulator (StealthChop)
  double thM = 0, wM = 0;              // rotor angle, speed (rad, rad/s)
  bool jam = false; double jamTh = 0;  // crank blocked at this rotor angle
  double jamSpring = 0;                // 0 = hard stop, else N m per rad at the motor: something springy
  double rattleDeg = 0;                // > 0: stalled at jamTh and rattling by this many crank degrees
  double stiffNm = 0, stiffAtDeg = 0, stiffDeg = 0;   // extra friction over part of the turn (a tight spot)
  bool handOn = false; double handRpm = 0;            // someone turns the crank by hand
  double tEm = 0;                      // motor torque now, N m
  double peakCrankNm = 0, peakJamNm = 0;
  uint64_t lastHardUs = 0;             // last moment it pushed against a jam with more than 1.4 x the torque of its set current
  double peakRpm = 0, wrongDriveS = 0; // fastest crank speed; seconds driven with settings that are not ours
  double slipSteps = 0;                // commanded minus real, in microsteps
  double maxLoadFrac = 0;              // worst (torque used / torque available) while running
  // --- hall --------------------------------------------------------------------------------
  int hallLevel = 1;                   // level on the ESP32's pin, HIGH = no magnet
  int hallOut = 1;                     // what the sensor itself says
  double hallNoise = 0;                // electrical spikes per second on its wire, 0.05 to 0.3 ms long
  uint64_t noiseUntilUs = 0;
  void (*hallIsr)() = nullptr;
  bool hallPending = false;            // edge that came while the flash was busy
  double hallPulseDeg = 0, hallOnDeg = 0; int hallPulses = 0;
  // --- power --------------------------------------------------------------------------------
  double v12 = 0, v5 = 0, vEsp = 0, iIn = 0;
  double v12Min = 99, v12Max = 0, iInMax = 0, vEspMin = 99, energyJ = 0, inrushA = 0;
  bool espBrownout = false;
  // --- outputs ------------------------------------------------------------------------------
  double ring = 0;                     // START ring brightness 0..1
  std::string serialOut, serialIn;
  // --- watchdog ---------------------------------------------------------------------------------
  uint64_t lastWdtUs = 0; double maxWdtGapS = 0; bool wdtOn = false;
  uint64_t giveUpUs = 0;               // if set: the scenario stops waiting for the firmware at this time
  // --- flash and NVS ------------------------------------------------------------------------------
  std::map<std::string, long> nvs;
  std::map<std::string, std::string> nvsStr;
  double eraseMs = 0;                  // > 0: every save also erases a flash sector, which takes this long (an old, full memory)
  bool flashBusy = false;              // both processor cores stand still, only code in RAM runs
  int erases = 0; double eraseMaxRpm = 0;                     // how many, and the fastest the crank turned during one
  // --- restart, WiFi and firmware slots (update mode, wifi_update.h) -------------------------------
  int restarts = 0;                    // the ESP32 restarted (ESP.restart() or watchdog)
  std::string restartWhy; uint64_t restartUs = 0;
  int wifiMode = 0;                    // 0 off, 1 station, 2 access point
  bool wifiEverOn = false;             // the radio was switched on at least once
  std::string apName, apKey;           // the engine's own network (while it exists)
  std::string staSsid, staKey;         // what the firmware tries to join
  uint64_t staBeginUs = 0;
  std::string routerSsid, routerKey;   // a network that exists in the room ("" = none)
  bool mdnsOn = false;
  bool webOn = false;
  struct Http { bool post; std::string uri, user, pass, body; int breakOff; };   // breakOff 1 = connection closed half way, 2 = goes silent half way
  std::vector<Http> httpQueue;         // requests a browser sends
  int httpLastCode = 0; std::string httpLastBody;
  bool updRunning = false, updErr = false, updSlotSwitched = false;
  uint32_t updBytes = 0; uint8_t updFirst = 0; bool updGood = false;
  int otaState = 0;                    // running firmware: 0 = normal, 1 = new and on trial
  bool otaConfirmed = false;           // the firmware marked itself as good
  // --- trace ------------------------------------------------------------------------------------------
  FILE* trace = nullptr;
};
extern World W;
void spend(uint64_t ns);               // the firmware is busy for this long: the world moves on meanwhile
inline void advanceUs(uint64_t us) { spend(us * 1000ULL); }
void flashErase();                     // a sector erase: the ESP32 stands still, the pulse hardware empties its queue
double crankDeg();                     // true crank angle, unwrapped
double trueRpm();
}  // namespace sim
