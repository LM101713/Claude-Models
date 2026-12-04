// The simulated hardware the firmware runs against (see ../sim.cpp for the models).
#pragma once
#include <stdint.h>
#include <string>
#include <map>
#include <vector>

namespace sim {

struct StepGen {                       // FastAccelStepper: the step-pulse generator
  enum State { STOP, RUN, STOPPING, MOVE } st = STOP;
  double pos = 0, v = 0, vset = 0, accel = 1000, startpos = 0;
  int linSteps = 0;
  long long issued = 0, base = 0, target = 0, pulses = 0;
  bool enabled = false;                // EN pin (driver outputs on)
  int pcntHigh = 19200;
  double stoppedFor = 0;               // seconds at standstill (hold-current fallback)
};

struct World {
  uint64_t us = 0;                     // simulated time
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
  bool button = false;
  uint64_t buttonUntilUs = 0;          // if set: the held button lets go by itself at this time (power-on gestures)
  double hallBop = 6.9, hallBrp = 3.2; // DRV5033AJ operate / release, mT
  double magnetB0 = 27.0;              // field at the sensor when the magnet is straight above, mT
  // --- driver (set by the firmware over UART) ----------------------------------------
  double runMa = 0, holdFrac = 0.5;
  bool drvResetFlag = false, drvUvFlag = false, drvOverTemp = false;
  // --- motor and crank ------------------------------------------------------------------
  double thM = 0, wM = 0;              // rotor angle, speed (rad, rad/s)
  bool jam = false; double jamTh = 0;  // crank blocked at this rotor angle
  double tEm = 0;                      // motor torque now, N m
  double peakCrankNm = 0, peakJamNm = 0;
  double slipSteps = 0;                // commanded minus real, in microsteps
  double maxLoadFrac = 0;              // worst (torque used / torque available) while running
  // --- hall --------------------------------------------------------------------------------
  int hallLevel = 1;                   // HIGH = no magnet
  void (*hallIsr)() = nullptr;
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
  // --- NVS ----------------------------------------------------------------------------------------
  std::map<std::string, long> nvs;
  std::map<std::string, std::string> nvsStr;
  // --- restart, WiFi and firmware slots (update mode, wifi_update.h) -------------------------------
  int restarts = 0;                    // ESP.restart() calls
  int wifiMode = 0;                    // 0 off, 1 station, 2 access point
  bool wifiEverOn = false;             // the radio was switched on at least once
  std::string apName, apKey;           // the engine's own network (while it exists)
  std::string staSsid, staKey;         // what the firmware tries to join
  uint64_t staBeginUs = 0;
  std::string routerSsid, routerKey;   // a network that exists in the room ("" = none)
  bool mdnsOn = false;
  bool webOn = false;
  struct Http { bool post; std::string uri, user, pass, body; bool breakOff; };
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
void advanceUs(uint64_t us);           // run the physics for this long
double crankDeg();                     // true crank angle, unwrapped
double trueRpm();
}  // namespace sim
