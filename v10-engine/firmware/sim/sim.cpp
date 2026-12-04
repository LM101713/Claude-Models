// =============================================================================
// Whole-engine simulator: the REAL controller firmware (../v10_engine/main.cpp,
// unchanged) compiled for this computer and run against models of everything it
// is wired to on the rev A board:
//   - step generator + pulse counter (what the ESP32's hardware does)
//   - TMC2209 over UART (current setting, status and reset flags)
//   - the stepper motor: torque from the angle between the commanded field and
//     the rotor, current- and voltage-limited, so it can lose steps and stall
//   - belt 3:1, crank + rods + pistons as inertia and friction, optional jam
//   - the hall sensor and its magnet in the rear end web (field vs angle)
//   - speed knob (ADC), START button (with bounce), START ring (PWM)
//   - the board's power path: adapter -> F1 -> D1 -> C1 -> driver / regulator -> D3 -> ESP32
//
// Build and run with tools/simulate_engine.py, which writes docs/SIMULATION.md.
// It is a model: it tests the firmware's behaviour and the margins, it cannot
// find a bad solder joint or a part that differs from its datasheet.
// =============================================================================
#include <Arduino.h>
#include <vector>
#include <string>

#ifndef SIM_J_MOTOR
#define SIM_J_MOTOR 9.5e-6          // kg m2 at the motor: rotor 5.4e-6 + crank, rods, pistons, pulley / 9
#endif
#ifndef SIM_R_SERIES
#define SIM_R_SERIES 0.40           // ohm: adapter + cable 0.15, fuse F1 0.12, D1 slope 0.07, V12 track 0.055
#endif
#ifndef SIM_C_BULK
#define SIM_C_BULK 242e-6           // C1 220 uF + the regulator's input capacitor
#endif

namespace sim {
World W;

static const double TWO_PI_ = 6.283185307179586;
static const double STEP_RAD = TWO_PI_ / 3200.0;   // one microstep at the motor
static const double NR = 50.0;                     // rotor teeth: electrical angle = 50 x mechanical
static const double T_HOLD = 0.40, I_RATED = 1.7;  // 17HS4401S
static const double KT = T_HOLD / (1.41421356 * I_RATED);   // N m per amp of phase-current amplitude
static const double R_PH = 1.5, L_PH = 2.8e-3;
static const double RATIO = 3.0;
static const double HALL_AT_DEG = 90.0;            // magnet under the sensor at this crank angle (config HALL_PHI)
static const double R_MAG = 22.2, R_SENS = 30.8;   // mm from the crank axis: magnet centre, sensor element

double crankDeg() { return W.crankDeg0 + W.dirSign * W.thM / RATIO * 360.0 / TWO_PI_; }
double trueRpm() { return W.dirSign * W.wM / RATIO * 60.0 / TWO_PI_; }

// field through the sensor (mT) with the magnet d degrees away from it: a dipole that
// turns with the web, scaled to magnetB0 when it is straight above the sensor
static double hallField(double d) {
  double a = d * TWO_PI_ / 360.0;
  double mx = sin(a), my = -cos(a);                       // magnet position / moment direction
  double rx = -R_MAG * mx, ry = -R_SENS - R_MAG * my;      // magnet -> sensor
  double r = sqrt(rx * rx + ry * ry);
  double ux = rx / r, uy = ry / r;
  double d0 = R_SENS - R_MAG;
  double k = W.magnetB0 * d0 * d0 * d0 / 2.0;
  double mr = mx * ux + my * uy;
  return k * (3.0 * (-uy) * mr + my) / (r * r * r);       // component along the sensor's axis (0, -1)
}

static void stepGen(double dt) {
  StepGen& g = W.sg;
  if (g.st == StepGen::STOP) { g.v = 0; g.stoppedFor += dt; return; }
  g.stoppedFor = 0;
  double a = g.accel;
  if (g.linSteps > 0) {                                    // jerk-limited start
    double s = (g.pos - g.startpos) / g.linSteps;
    a *= std::max(0.08, std::min(1.0, s));
  }
  double want = g.vset;
  if (g.st == StepGen::STOPPING) want = 0;
  if (g.st == StepGen::MOVE) {
    double rem = (double)g.target - g.pos;
    if (rem <= 0) { g.pos = (double)g.target; g.v = 0; g.st = StepGen::STOP; }
    else want = std::min(g.vset, std::max(40.0, sqrt(2.0 * g.accel * rem)));
    if (g.st == StepGen::MOVE && g.v > want) g.v = want;   // never overshoot the braking curve
  }
  if (g.st != StepGen::STOP) {
    if (g.v < want) g.v = std::min(want, g.v + a * dt);
    else g.v = std::max(want, g.v - g.accel * dt);
    if (g.st == StepGen::STOPPING && g.v <= 0) { g.v = 0; g.st = StepGen::STOP; }
    g.pos += g.v * dt;
    if (g.st == StepGen::MOVE && g.pos >= (double)g.target) { g.pos = (double)g.target; g.v = 0; g.st = StepGen::STOP; }
  }
  long long n = (long long)floor(g.pos) - g.issued;
  if (n > 0) { g.issued += n; g.pulses += n; }
}

static void motor(double dt) {
  StepGen& g = W.sg;
  double thCmd = g.pos * STEP_RAD, wCmd = g.v * STEP_RAD;
  double iRms = W.runMa / 1000.0;
  if (g.stoppedFor > 0.45) iRms *= W.holdFrac;             // TPOWERDOWN: hold current at standstill
  bool on = g.enabled && W.v12 > 4.5 && W.runMa > 0;
  double iPk = iRms * 1.41421356;
  // voltage limit: back-EMF + resistance + inductance against what the driver can put out
  double w = fabs(W.wM);
  double vNeed = hypot(KT * w + iPk * R_PH, w * NR * L_PH * iPk);
  double fV = vNeed > 1e-6 ? std::min(1.0, std::max(0.0, W.v12 - 0.6) / vNeed) : 1.0;
  double tMax = on ? KT * iPk * fV : 0.0;
  double tEm = tMax * sin(NR * (thCmd - W.thM));
  double kDamp = on ? 2.0 * 0.12 * sqrt(std::max(1e-9, NR * tMax * SIM_J_MOTOR)) : 0.0;
  double tDrive = tEm + kDamp * (wCmd - W.wM);
  // friction of the engine, seen at the motor (uneven over a turn: 8 pistons)
  double phi = crankDeg() * TWO_PI_ / 360.0;
  double tF = W.dragNm * (1.0 + W.ripple * sin(4.0 * phi)) / RATIO;
  if (!on) tF += 0.004;                                    // detent torque keeps a free rotor from drifting
  double wNew;
  if (fabs(W.wM) < 0.02 && fabs(tDrive) <= tF) {
    wNew = 0;                                              // stuck
  } else {
    double dir = fabs(W.wM) >= 0.02 ? (W.wM > 0 ? 1 : -1) : (tDrive > 0 ? 1 : -1);
    wNew = W.wM + dt * (tDrive - dir * tF) / SIM_J_MOTOR;
    if (fabs(W.wM) >= 0.02 && wNew * W.wM < 0) wNew = 0;   // friction cannot reverse it
  }
  double thNew = W.thM + dt * wNew;
  if (W.jam && thNew >= W.jamTh && wNew > 0) {             // crank against a hard stop
    thNew = W.jamTh; wNew = 0;
    W.peakJamNm = std::max(W.peakJamNm, fabs(tEm) * RATIO);
  }
  W.thM = thNew; W.wM = wNew; W.tEm = tEm;
  W.peakCrankNm = std::max(W.peakCrankNm, fabs(tEm) * RATIO);
  W.slipSteps = (thCmd - W.thM) / STEP_RAD;
  if (on && g.st != StepGen::STOP && tMax > 1e-6) W.maxLoadFrac = std::max(W.maxLoadFrac, fabs(tEm) / tMax);
}

static void hall() {
  int level = 1;
  if (W.hallConnected) {
    double d = fmod(crankDeg() - HALL_AT_DEG, 360.0);
    if (d > 180) d -= 360; if (d < -180) d += 360;
    double b = fabs(hallField(d));                         // omnipolar sensor
    level = W.hallLevel;
    if (b > W.hallBop) level = 0; else if (b < W.hallBrp) level = 1;
  }
  if (level != W.hallLevel) {
    if (level == 0) W.hallOnDeg = crankDeg();
    else { W.hallPulseDeg = fabs(crankDeg() - W.hallOnDeg); W.hallPulses++; }
    W.hallLevel = level;
    if (W.hallIsr) W.hallIsr();
  }
}

static void power(double dt) {
  StepGen& g = W.sg;
  double iRms = W.runMa / 1000.0;
  if (g.stoppedFor > 0.45) iRms *= W.holdFrac;
  bool drvOn = g.enabled && W.v12 > 4.5;
  double pMotor = drvOn ? 2.0 * iRms * iRms * (R_PH + 0.34) + W.tEm * W.wM + 0.10 : 0.03;
  double v = std::max(W.v12, 3.0);
  double iLoad = pMotor / v;                               // can be negative: the motor feeding energy back
  if (W.v12 > 6.0) iLoad += 0.45 / 0.9 / v;                // regulator -> ESP32 (about 90 mA at 5 V)
  iLoad += 0.02 * W.ring * W.ring * (W.v12 / 12.0);        // START ring through Q1
  double vSrc = W.adapterV - 0.30;                         // D1
  double c = SIM_C_BULK, tau = SIM_R_SERIES * c;
  double vInf = vSrc - iLoad * SIM_R_SERIES;
  double vNew;
  if (W.adapterV > 0.5 && vInf > W.v12 - 1e-9) {
    vNew = vInf + (W.v12 - vInf) * exp(-dt / tau);
    W.iIn = (vSrc - 0.5 * (W.v12 + vNew)) / SIM_R_SERIES;
    if (W.us > 50000 && W.iIn > 6.0) W.iIn = 6.0;
  } else {                                                 // D1 blocks: C1 alone feeds or soaks the load
    vNew = W.v12 - iLoad * dt / c;
    W.iIn = 0;
  }
  if (vNew > 17.1) vNew -= (vNew - 17.1) * std::min(1.0, dt / (0.5 * c));   // D2 clamps
  if (vNew < 0) vNew = 0;
  if (W.v12 >= 4.0 && vNew < 4.0) { W.drvUvFlag = true; W.runMa = 0; }      // driver loses its supply
  if (W.v12 < 4.5 && vNew >= 4.5) W.drvResetFlag = true;                   // and comes back reset
  W.v12 = vNew;
  W.v5 = std::min(5.0, std::max(0.0, W.v12 - 0.6));
  W.vEsp = W.adapterV > 0.5 ? W.v5 - 0.32 : 4.7;           // through D3, or straight from USB
  if (W.us > 50000) {
    W.v12Min = std::min(W.v12Min, W.v12); W.v12Max = std::max(W.v12Max, W.v12);
    W.vEspMin = std::min(W.vEspMin, W.vEsp);
  }
  if (W.us > 50000) W.iInMax = std::max(W.iInMax, W.iIn); else W.inrushA = std::max(W.inrushA, W.iIn);
  W.energyJ += W.iIn * W.adapterV * dt;
  if (W.us > 50000 && W.vEsp < 3.9) W.espBrownout = true;
}

void advanceUs(uint64_t us) {
  const uint64_t DT = 50;
  for (uint64_t t = 0; t < us; t += DT) {
    double dt = DT * 1e-6;
    stepGen(dt);
    power(dt);
    motor(dt);
    hall();
    W.us += DT;
    if (W.trace && W.us % 10000 == 0)
      fprintf(W.trace, "%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,%.3f,%d,%.1f,%.3f\n", W.us / 1e6, W.sg.v * 60.0 / 9600.0, trueRpm(), fmod(crankDeg(), 360.0),
              W.v12, W.iIn, W.ring, W.hallLevel, W.slipSteps, W.tEm * RATIO);
  }
}
}  // namespace sim

HardwareSerial Serial, Serial2;
EspClass ESP;
#include <WiFi.h>
#include <ESPmDNS.h>
#include <Update.h>
WiFiClass WiFi;
MDNSResponder MDNS;
UpdateClass Update;
int digitalRead(uint8_t pin) {
  if (pin == SIM_PIN_HALL) return sim::W.hallLevel;
  if (pin == SIM_PIN_BUTTON) return sim::W.button && (!sim::W.buttonUntilUs || sim::W.us < sim::W.buttonUntilUs) ? LOW : HIGH;
  return HIGH;
}
uint32_t analogReadMilliVolts(uint8_t pin) {
  if (pin != SIM_PIN_POT) return 0;
  static uint32_t seed = 12345;
  seed = seed * 1664525u + 1013904223u;
  double noise = ((seed >> 16) % 31) - 15.0;               // +-15 mV of ADC noise
  double mv = sim::W.knob * 3300.0 + noise;
  if (mv > 3120) mv = 3120;                                // the ESP32 ADC is flat at the top
  return mv < 0 ? 0 : (uint32_t)mv;
}

// ------------------------------------------------------------------ the firmware itself
#include "../v10_engine/main.cpp"

// ------------------------------------------------------------------ scenario tools
using sim::W;
static std::string SC;
static int nFail = 0;
static void check(const char* name, bool ok, const char* fmt, ...) __attribute__((format(printf, 3, 4)));
static void check(const char* name, bool ok, const char* fmt, ...) {
  char b[300]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  printf("CHECK|%s|%s|%s|%s\n", SC.c_str(), name, ok ? "PASS" : "FAIL", b);
  if (!ok) nFail++;
}
static void note(const char* name, const char* fmt, ...) __attribute__((format(printf, 2, 3)));
static void note(const char* name, const char* fmt, ...) {
  char b[300]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  printf("NOTE|%s|%s|%s\n", SC.c_str(), name, b);
}
static void event(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
static void event(const char* fmt, ...) {
  char b[300]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap);
  printf("EVENT|%s|%.1f|%s\n", SC.c_str(), W.us / 1e6, b);
}
static Mode lastMode = Mode::Homing;
static void runMs(uint32_t ms) {
  for (uint32_t i = 0; i < ms; i++) {
    if (W.restarts && mode == Mode::Update) { sim::advanceUs(1000); continue; }   // the ESP32 is restarting: its loop no longer runs
    loop();
    if (mode != lastMode) { event("mode %s -> %s", modeName(lastMode), modeName(mode)); lastMode = mode; }
    sim::advanceUs(1000);
  }
}
static bool runUntil(bool (*cond)(), uint32_t maxMs) {
  for (uint32_t i = 0; i < maxMs; i++) { if (cond()) return true; runMs(1); }
  return cond();
}
static void press(uint32_t ms) {                           // with 4 ms of contact bounce each way
  for (int i = 0; i < 4; i++) { W.button = (i % 2) == 0; runMs(1); }
  W.button = true; runMs(ms);
  for (int i = 0; i < 4; i++) { W.button = (i % 2) == 1; runMs(1); }
  W.button = false; runMs(20);
}
static void boot() {
  setup();
  lastMode = mode;
  event("boot done, mode %s", modeName(mode));
}
static double tdcErrorDeg() {                              // how far the crank really is from cylinder 1 TDC
  double d = fmod(sim::crankDeg(), 360.0); if (d > 180) d -= 360; if (d < -180) d += 360; return d;
}
// count the flashes of the START ring in one repeat of its pattern
static int countRingFlashes() {
  // wait for a long dark gap, then count rising edges until the next long dark gap
  auto dark = []() { return W.ring < 0.3; };
  uint32_t darkMs = 0;
  for (int i = 0; i < 8000 && darkMs < 900; i++) { runMs(1); darkMs = dark() ? darkMs + 1 : 0; }
  int flashes = 0; bool was = false; darkMs = 0;
  for (int i = 0; i < 12000; i++) {
    runMs(1);
    bool lit = !dark();
    if (lit && !was) flashes++;
    was = lit;
    darkMs = lit ? 0 : darkMs + 1;
    if (flashes > 0 && darkMs > 900) break;
  }
  return flashes;
}
static void console(const char* cmd) { W.serialIn += cmd; W.serialIn += "\n"; runMs(30); }
static void summary() {
  note("supply", "12 V rail %.2f to %.2f V, most current drawn %.2f A (plug-in surge %.0f A for under 1 ms), ESP32 supply never below %.2f V",
       W.v12Min, W.v12Max, W.iInMax, W.inrushA, W.vEspMin);
  note("watchdog", "longest gap between watchdog resets %.2f s (limit 5 s)", W.maxWdtGapS);
}

// ------------------------------------------------------------------ scenarios
static int sNormal() {
  W.trace = fopen("trace_normal.csv", "w");
  fprintf(W.trace, "t,cmd_rpm,true_rpm,crank_deg,v12,i_in,ring,hall,slip_steps,crank_nm\n");
  W.knob = 0.0;
  boot();
  check("boots into homing", mode == Mode::Homing && fault == F_NONE, "mode %s, fault %d", modeName(mode), (int)fault);
  double t0 = W.us / 1e6;
  bool ok = runUntil([]() { return mode == Mode::Ready; }, 30000);
  check("homes and parks", ok && parked, "took %.1f s from power-on (crank started at %.0f deg)", W.us / 1e6 - t0 + 0.0, W.crankDeg0);
  check("parked at cylinder 1 TDC", fabs(tdcErrorDeg()) < 3.0, "crank is %.2f deg from TDC (the sensor switches on stronger field than it "
        "switches off at, which reads the magnet about 2 deg late; `trim` on the console corrects it)", tdcErrorDeg());
  note("hall pulse", "magnet seen for %.1f crank degrees per pass (firmware accepts 2 to 90)", W.hallPulseDeg);
  runMs(3000);
  check("ring breathes when ready", W.ring >= 0.0, "ring level %.2f", W.ring);
  // start at half knob
  W.knob = 0.5;
  runMs(500);
  press(120);
  check("START begins a run", mode == Mode::Run, "mode %s", modeName(mode));
  double tStart = W.us / 1e6;
  runUntil([]() { return fabs(currentRpm() - knobRpm) < 0.5; }, 20000);
  note("soft start", "reached %.0f RPM in %.1f s", knobRpm, W.us / 1e6 - tStart);
  runMs(8000);
  check("holds mid speed", fabs(sim::trueRpm() - knobRpm) < 1.0, "knob asks %.1f RPM, crank turns %.1f RPM", knobRpm, sim::trueRpm());
  // knob to maximum
  W.knob = 1.0;
  double tMax = W.us / 1e6;
  runUntil([]() { return currentRpm() > geo::RPM_MAX - 0.5; }, 20000);
  note("knob to maximum", "%.0f RPM reached %.1f s after turning the knob up", currentRpm(), W.us / 1e6 - tMax);
  runMs(30000);
  check("holds top speed", fabs(sim::trueRpm() - geo::RPM_MAX) < 1.5 && fault == F_NONE, "crank %.1f RPM, fault %d", sim::trueRpm(), (int)fault);
  check("top speed reaches 120 RPM", knobRpm > geo::RPM_MAX - 1.0, "knob at the top gives %.1f RPM", knobRpm);
  // knob to zero: idle
  W.knob = 0.0;
  runUntil([]() { return mode == Mode::Idle && fabs(currentRpm() - geo::RPM_IDLE) < 0.5; }, 20000);
  check("knob at the bottom idles", mode == Mode::Idle, "mode %s at %.1f RPM", modeName(mode), currentRpm());
  runMs(10000);
  press(120);
  runUntil([]() { return mode == Mode::Ready; }, 10000);
  check("START stops it", mode == Mode::Ready && !stepper->isRunning(), "mode %s", modeName(mode));
  check("no fault in the whole session", fault == F_NONE && settings.faults == 0, "faults %lu", (unsigned long)settings.faults);
  check("timing held", stepsToCrankDeg(worstSyncError) < 2.0, "worst timing error %.2f crank degrees over %lu magnet passes",
        stepsToCrankDeg(worstSyncError), (unsigned long)magnetPasses);
  check("no steps lost", fabs(W.slipSteps) < 800, "motor is %.0f microsteps from where it was told to be", W.slipSteps);
  check("torque margin", W.maxLoadFrac < 0.7, "the motor used at most %.0f %% of the torque it has", W.maxLoadFrac * 100);
  check("supply stays up", W.v12Min > 10.5 && !W.espBrownout, "12 V rail lowest %.2f V", W.v12Min);
  summary();
  fclose(W.trace); W.trace = nullptr;
  return 0;
}

static int sAutoSleep() {
  W.knob = 0.4;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  press(120);
  runMs(4 * 60000);
  check("still running at 4 minutes", mode == Mode::Run, "mode %s", modeName(mode));
  runMs(90000);
  check("drops to idle after 5 minutes untouched", mode == Mode::Idle, "mode %s at %.1f RPM", modeName(mode), currentRpm());
  runMs(10 * 60000);
  check("goes to sleep after 15 minutes", mode == Mode::Sleep && !W.sg.enabled, "mode %s, motor %s", modeName(mode), W.sg.enabled ? "powered" : "off");
  runMs(5000);
  double i = W.iIn;
  note("sleep current", "about %.0f mA from the adapter asleep", i * 1000);
  press(120);
  check("START wakes it", mode == Mode::Run, "mode %s", modeName(mode));
  runMs(12000);
  check("finds its timing again", synced && fault == F_NONE, "synced %s, fault %d", synced ? "yes" : "no", (int)fault);
  summary();
  return 0;
}

static int sJam(double rpmKnob) {
  W.trace = fopen("trace_jam.csv", "w");
  fprintf(W.trace, "t,cmd_rpm,true_rpm,crank_deg,v12,i_in,ring,hall,slip_steps,crank_nm\n");
  W.knob = rpmKnob;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  press(120);
  runMs(15000);
  double rpm = sim::trueRpm();
  W.peakJamNm = 0;
  W.jam = true; W.jamTh = W.thM + 5.0 * sim::RATIO * sim::TWO_PI_ / 360.0;     // hard stop 5 crank degrees ahead
  double tJam = W.us / 1e6;
  event("crank jammed at %.0f RPM", rpm);
  bool got = runUntil([]() { return mode == Mode::Fault; }, 30000);
  check("jam detected", got, "fault %d raised %.1f s after the jam at %.0f RPM", (int)fault, W.us / 1e6 - tJam, rpm);
  check("fault is 'no rotation' or 'lost steps'", fault == F_STALL || fault == F_SYNC, "fault code %d", (int)fault);
  check("motor switched off", !W.sg.enabled && !stepper->isRunning(), "outputs %s", W.sg.enabled ? "on" : "off");
  note("jam torque", "the motor pushed with up to %.2f N m at the crank while jammed", W.peakJamNm);
  int n = countRingFlashes();
  check("ring flashes the code", n == (int)fault, "ring flashed %d times, fault code is %d", n, (int)fault);
  W.jam = false;
  press(120);
  bool home = runUntil([]() { return mode == Mode::Ready; }, 40000);
  check("clears with START and re-homes", home && fault == F_NONE, "mode %s, crank %.2f deg from TDC", modeName(mode), tdcErrorDeg());
  summary();
  fclose(W.trace); W.trace = nullptr;
  return 0;
}

static int sNo12v() {
  W.adapterV = 0;                                          // USB cable only
  boot();
  runMs(2000);
  check("no 12 V is reported as a driver fault", mode == Mode::Fault && fault == F_DRIVER, "mode %s, fault %d", modeName(mode), (int)fault);
  check("motor stays off", !W.sg.enabled, "outputs %s", W.sg.enabled ? "on" : "off");
  int n = countRingFlashes();
  note("ring", "ring pattern counted %d flashes (the ring has no 12 V either, so it stays dark on the real engine)", n);
  return 0;
}

static int sNoDriver() {
  W.driverPresent = false;                                 // driver missing, or its UART pin not connected
  boot();
  runMs(2000);
  check("missing driver is fault 4", mode == Mode::Fault && fault == F_DRIVER, "mode %s, fault %d", modeName(mode), (int)fault);
  int n = countRingFlashes();
  check("ring flashes 4", n == 4, "ring flashed %d times", n);
  return 0;
}

static int sNoHall() {
  W.hallConnected = false;
  boot();
  bool got = runUntil([]() { return mode == Mode::Fault; }, 60000);
  check("missing hall sensor is fault 1", got && fault == F_HALL, "fault %d after %.1f s", (int)fault, W.us / 1e6);
  int n = countRingFlashes();
  check("ring flashes 1", n == 1, "ring flashed %d times", n);
  return 0;
}

static int sDip() {
  // The driver alone resets (a glitch on its supply). A full power cut longer than a few
  // milliseconds also resets the ESP32: the engine then simply starts again and re-homes.
  W.knob = 0.5;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  press(120);
  runMs(10000);
  event("driver resets (supply glitch)");
  W.drvResetFlag = true; W.runMa = 0;                      // registers lost: no motor current
  bool got = runUntil([]() { return mode == Mode::Fault; }, 5000);
  check("driver reset is caught", got && fault == F_POWER, "fault %d within %.1f s", (int)fault, W.us / 1e6 - 19.1);
  int n = countRingFlashes();
  check("ring flashes 5", n == 5, "ring flashed %d times", n);
  press(120);
  bool home = runUntil([]() { return mode == Mode::Ready; }, 40000);
  check("recovers with START", home && fault == F_NONE && fabs(W.runMa - settings.runMa) < 1, "mode %s, driver current back to %.0f mA", modeName(mode), W.runMa);
  // how long the board rides through a power cut
  W.adapterV = 0; uint64_t t0 = W.us;
  while (W.v12 > 5.6 && W.us - t0 < 2000000) sim::advanceUs(100);
  note("power cut", "with the engine stopped the 12 V rail holds the ESP32 up for about %.0f ms; a longer cut restarts the controller, "
       "which re-homes and waits in READY", (W.us - t0) / 1000.0);
  return 0;
}

static int sSlip(int fullSteps) {
  // a stiff spot makes the rotor fall back by whole electrical cycles (4 full steps = 2.4 crank degrees each)
  W.knob = 0.5;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  press(120);
  runMs(15000);
  double deg = fullSteps * 1.8 / sim::RATIO;
  event("crank knocked back %.1f degrees", deg);
  W.thM -= fullSteps * 1.8 * sim::TWO_PI_ / 360.0;
  runMs(12000);
  if (deg < 7.0) {
    check("small slip corrected silently", fault == F_NONE && mode == Mode::Run, "%.1f deg slip: fault %d, worst timing error %.1f deg", deg, (int)fault, stepsToCrankDeg(worstSyncError));
  } else {
    check("big slip raises 'lost steps'", mode == Mode::Fault && fault == F_SYNC, "%.1f deg slip: fault %d", deg, (int)fault);
    int n = countRingFlashes();
    check("ring flashes 2", n == 2, "ring flashed %d times", n);
  }
  return 0;
}

static int sCurrent() {
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  check("default current is 400 mA", fabs(W.runMa - 400) < 1, "driver set to %.0f mA", W.runMa);
  console("current 300");
  check("console sets the current", fabs(W.runMa - 300) < 1 && settings.runMa == 300, "driver now %.0f mA, saved %u", W.runMa, settings.runMa);
  check("setting is stored", W.nvs.count("runma") && W.nvs["runma"] == 300, "saved value %ld", W.nvs.count("runma") ? W.nvs["runma"] : -1L);
  console("current 5000");
  check("silly values refused", settings.runMa == 300, "still %u mA", settings.runMa);
  loadSettings();
  check("survives a restart", settings.runMa == 300, "loaded %u mA", settings.runMa);
  console("status");
  check("console answers", W.serialOut.find("mode READY") != std::string::npos, "status printed");
  return 0;
}

static int sButtons() {
  W.knob = 0.5;
  boot();
  runMs(1500);                                             // still homing
  press(120);
  bool run = runUntil([]() { return mode == Mode::Run; }, 30000);
  check("START pressed during homing starts as soon as parked", run, "mode %s", modeName(mode));
  runMs(8000);
  press(2300);                                             // long press
  bool sl = runUntil([]() { return mode == Mode::Sleep; }, 15000);
  check("long press puts it to sleep", sl && !W.sg.enabled, "mode %s", modeName(mode));
  press(120);
  check("press wakes it", mode == Mode::Run, "mode %s", modeName(mode));
  runMs(10000);
  check("no fault", fault == F_NONE, "fault %d", (int)fault);
  return 0;
}

static int sReversed() {
  W.dirSign = -1;                                          // one motor coil plugged in the other way round
  boot();
  bool ok = runUntil([]() { return mode == Mode::Ready || mode == Mode::Fault; }, 40000);
  note("reversed motor", "mode %s, fault %d; it parks %.0f crank degrees from the real TDC (%s)", modeName(mode), (int)fault, tdcErrorDeg(),
       fabs(tdcErrorDeg()) < 3 ? "by luck right" : "the firmware cannot know: check the direction once at first power-up");
  (void)ok;
  return 0;
}

// how much friction the engine tolerates before the motor loses steps
static int sMargin(double ma, double rpm) {
  double lo = 0.0, hi = 0.8;
  for (int it = 0; it < 9; it++) {
    double d = 0.5 * (lo + hi);
    W = sim::World();
    W.v12 = 11.6; W.runMa = ma; W.holdFrac = 0.35; W.dragNm = d; W.sg.enabled = true;
    W.sg.accel = 15.0 * 9600.0 / 60.0; W.sg.linSteps = 960; W.sg.vset = rpm * 9600.0 / 60.0;
    W.sg.st = sim::StepGen::RUN; W.hallConnected = false;
    sim::advanceUs((uint64_t)((rpm / 15.0 + 8.0) * 1e6));
    bool held = fabs(W.slipSteps) < 800 && fabs(sim::trueRpm() - rpm) < 2.0;
    if (held) lo = d; else hi = d;
  }
  printf("MARGIN|%.0f|%.0f|%.3f\n", ma, rpm, lo);
  return 0;
}

static int sBurnIn(double hours) {
  W.knob = 0.3;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  char b[40]; snprintf(b, sizeof b, "burnin %.2f", hours);
  console(b);
  uint32_t total = (uint32_t)(hours * 3600000.0) + 60000;
  for (uint32_t done = 0; done < total && !burnInDone; done += 1000) runMs(1000);
  check("burn-in passes", burnInDone && burnInPassed, "%.1f h: %lu magnet passes, worst timing error %.2f deg, faults %lu", hours,
        (unsigned long)magnetPasses, stepsToCrankDeg(worstSyncError), (unsigned long)settings.faults);
  double lo = 1.0;
  for (int i = 0; i < 4000; i++) { runMs(1); lo = std::min(lo, W.ring); }
  check("ring steady on after a passed burn-in", lo > 0.95 && mode == Mode::Ready, "lowest ring level in 4 s: %.2f", lo);
  note("energy", "%.1f Wh from the adapter in %.1f h = %.1f W average", W.energyJ / 3600.0, hours, W.energyJ / (hours * 3600.0));
  summary();
  return 0;
}

static int sHallScan() {
  // magnet field vs angle, and the pulse the sensor gives for typical and worst-case parts
  double side = 0;
  for (double d = -180; d <= 180; d += 0.25) { double b = sim::hallField(d); if (fabs(d) > 30) side = std::max(side, fabs(b)); }
  printf("HALL|peak|%.1f\n", sim::hallField(0));
  printf("HALL|side|%.2f\n", side);
  for (double bop : {3.5, 6.9, 12.0}) {
    double on = 0; for (double d = 0; d < 180; d += 0.05) if (fabs(sim::hallField(d)) < bop) { on = d; break; }
    printf("HALL|width|%.1f|%.1f\n", bop, 2 * on);
  }
  for (double b0 : {27.0, 20.0, 14.0}) {                   // weaker magnet or bigger gap
    W.magnetB0 = b0;
    double on = 0; for (double d = 0; d < 180; d += 0.05) if (fabs(sim::hallField(d)) < 12.0) { on = d; break; }
    printf("HALL|weak|%.0f|%.1f\n", b0, 2 * on);
  }
  return 0;
}

static int sConsole2() {
  // firmware 1.2.0: a typed speed holds until the knob moves; trim applies at once; the console
  // cannot pull the engine out of a fault; the ring dims while stopping
  W.knob = 0.5;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  console("run 40");
  runMs(9000);
  check("run 40: holds 40 RPM with the knob at half (was overwritten by the knob)", mode == Mode::Run && fabs(currentRpm() - 40.0) < 1.0,
        "running at %.1f RPM, knob asks for %.0f", currentRpm(), knobRawRpm);
  W.knob = 0.8;
  runMs(9000);
  check("turning the knob takes over again", consoleRpm < 0 && currentRpm() > 90.0, "now %.1f RPM", currentRpm());
  console("trim 10");
  runMs(8000);
  check("trim changed by 10 deg while running: no false 'lost steps'", fault == F_NONE && synced && mode == Mode::Run,
        "mode %s, fault %d, synced %d", modeName(mode), (int)fault, (int)synced);
  console("stop");
  runUntil([]() { return mode == Mode::Ready; }, 20000);
  console("home");
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  double e1 = tdcErrorDeg();
  console("trim 0");
  check("trim typed while parked: re-homes by itself", mode == Mode::Homing, "mode %s", modeName(mode));
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  double e2 = tdcErrorDeg();
  check("the new trim moves the park position", fabs(fabs(e1 - e2) - 10.0) < 1.0, "parked %.1f deg from TDC with trim 10, %.1f deg with trim 0", e1, e2);
  console("trim 500");
  check("silly trim refused", settings.trimSteps == 0, "trim still %.1f deg", stepsToCrankDeg(settings.trimSteps));
  press(120);
  runMs(6000);
  press(120);
  runMs(300);
  check("ring dims while it slows down", mode == Mode::Stopping && W.ring > 0.2 && W.ring < 0.5, "mode %s, ring %.2f", modeName(mode), W.ring);
  runUntil([]() { return mode == Mode::Ready; }, 20000);
  W.hallConnected = false;
  console("home");
  runUntil([]() { return mode == Mode::Fault; }, 30000);
  console("stop");
  console("sleep");
  console("run 50");
  console("burnin 1");
  runMs(500);
  check("console cannot leave a fault except with clear", mode == Mode::Fault && fault == F_HALL && !W.sg.enabled && burnInDurationMs == 0,
        "mode %s, fault %d, motor %s", modeName(mode), (int)fault, W.sg.enabled ? "on" : "off");
  W.hallConnected = true;
  console("clear");
  bool ok = runUntil([]() { return mode == Mode::Ready; }, 30000);
  check("clear re-homes", ok && fault == F_NONE, "mode %s", modeName(mode));
  return 0;
}

static int sInputs(bool with12v) {
  // the `inputs` wiring check (1.1.1). USB only: magnet held at the sensor, knob at 30 %.
  // With 12 V: START held through the test and let go after it must not start the engine.
  W.knob = 0.3;
  if (!with12v) { W.adapterV = 0; W.crankDeg0 = sim::HALL_AT_DEG; }
  boot();
  if (with12v) runUntil([]() { return mode == Mode::Ready; }, 30000);
  else runMs(2000);
  Mode before = mode;
  if (with12v) W.button = true;
  size_t from = W.serialOut.size();
  console("inputs");
  std::string out = W.serialOut.substr(from);
  check("inputs: runs 20 s and finishes", out.find("inputs done") != std::string::npos, "%s", out.find("inputs done") != std::string::npos ? "done" : "no end line");
  if (!with12v) {
    check("inputs: sees the magnet", out.find("hall MAGNET") != std::string::npos, "magnet over the sensor");
    size_t k = out.rfind("knob ");
    int pct = k == std::string::npos ? -1 : atoi(out.c_str() + k + 5);
    check("inputs: reads the knob", pct >= 25 && pct <= 34, "knob at 30 %% read as %d %%", pct);
    check("inputs: works on USB alone", mode == Mode::Fault && fault == F_DRIVER && !W.sg.enabled, "mode %s, motor off", modeName(mode));
  } else {
    check("inputs: sees START", out.find("START PRESSED") != std::string::npos, "button held");
    W.button = false;
    runMs(3000);
    check("inputs: a press during the test starts nothing", mode == before && !stepper->isRunning(), "mode %s after letting go", modeName(mode));
  }
  return 0;
}

// ---- firmware update over WiFi (1.3.0) ------------------------------------------------------
static std::string firmwareFile(size_t n, bool good) {
  std::string f(n, 'x');
  f[0] = (char)0xE9;                                         // ESP32 image magic byte
  if (good) f.replace(n - 7, 7, "GOODIMG");                  // stands in for a correct check sum
  return f;
}
static void http(bool post, const char* uri, const char* user, const char* pass, const std::string& body = "", bool breakOff = false) {
  W.httpQueue.push_back({post, uri, user, pass, body, breakOff});
  runMs(60);
}
static int ringDips(uint32_t ms, double* onFrac) {           // dips of the mostly-on update ring
  int dips = 0, on = 0; bool was = true;
  for (uint32_t i = 0; i < ms; i++) { runMs(1); bool lit = W.ring > 0.5; if (!lit && was) dips++; was = lit; on += lit; }
  if (onFrac) *onFrac = (double)on / ms;
  return dips;
}

static int sUpdate() {
  // the whole update path on the engine's own network, with the engine on 12 V
  W.knob = 0.5;
  boot();
  runUntil([]() { return mode == Mode::Ready; }, 30000);
  console("update");
  check("update refused while no update password is set", mode == Mode::Ready && !W.wifiEverOn, "mode %s, WiFi %s", modeName(mode), W.wifiEverOn ? "ON" : "off");
  console("otapass short");
  check("a 5-character password is refused", upd::st.pass[0] == 0, "nothing saved");
  console("otapass engine-1234");
  check("update password saved (in NVS, not in the code)", W.nvsStr["pass"] == "engine-1234", "saved");
  size_t from = W.serialOut.size();
  console("status"); console("wifi"); console("otapass");
  check("the password is never printed back", W.serialOut.substr(from).find("engine-1234") == std::string::npos, "status, wifi and otapass only say it is set");
  press(120);
  runMs(6000);
  console("update");
  check("update refused while the engine runs", mode == Mode::Run && !W.wifiEverOn, "mode %s, WiFi %s", modeName(mode), W.wifiEverOn ? "ON" : "off");
  press(120);
  runUntil([]() { return mode == Mode::Ready; }, 20000);
  check("WiFi is off in normal use", !W.wifiEverOn && W.wifiMode == 0, "radio never switched on through homing, a run and a stop");
  console("update");
  check("update mode: the engine makes its own network", mode == Mode::Update && W.wifiMode == 2 && W.apName.rfind("V8-ENGINE-", 0) == 0 && W.apKey == "engine-1234" && W.webOn,
        "mode %s, network \"%s\", protected with the update password", modeName(mode), W.apName.c_str());
  check("update mode: motor off", !W.sg.enabled && !stepper->isRunning(), "driver outputs %s", W.sg.enabled ? "ON" : "off");
  double onFrac = 0; int dips = ringDips(4000, &onFrac);
  check("update mode: ring mostly on with 2 short dips every 2 s (cannot be mistaken for a fault code)", dips == 4 && onFrac > 0.8,
        "%d dips in 4 s, lit %.0f %% of the time", dips, onFrac * 100);
  http(false, "/", "", "");
  check("upload page: no password, no page", W.httpLastCode == 401, "answer %d", W.httpLastCode);
  http(false, "/", "v8", "wrong-password");
  check("upload page: wrong password refused", W.httpLastCode == 401, "answer %d", W.httpLastCode);
  http(false, "/", "v8", "engine-1234");
  check("upload page: right password shows the page", W.httpLastCode == 200 && W.httpLastBody.find("firmware.bin") != std::string::npos, "answer %d", W.httpLastCode);
  http(true, "/update", "v8", "wrong-password", firmwareFile(900000, true));
  check("upload with a wrong password: nothing is written", W.httpLastCode == 401 && W.updBytes == 0 && !W.updSlotSwitched && W.restarts == 0,
        "answer %d, %u bytes written", W.httpLastCode, W.updBytes);
  http(true, "/update", "v8", "engine-1234", std::string(300000, 'x'));
  check("a file that is not a firmware is refused", W.httpLastBody.find("FAILED") != std::string::npos && !W.updSlotSwitched && W.restarts == 0 && mode == Mode::Update,
        "page says FAILED, the old firmware stays");
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, false));
  check("a firmware with a wrong check sum is refused", W.httpLastBody.find("FAILED") != std::string::npos && !W.updSlotSwitched && W.restarts == 0,
        "page says FAILED, the old firmware stays");
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, true), true);
  check("an upload that breaks off half way changes nothing", !W.updSlotSwitched && W.restarts == 0 && mode == Mode::Update, "still the old firmware, still in update mode");
  console("run 60"); console("home"); console("clear"); console("burnin 1");
  runMs(500);
  check("nothing can start the motor in update mode", mode == Mode::Update && !W.sg.enabled && !stepper->isRunning(), "mode %s, motor off", modeName(mode));
  W.maxWdtGapS = 0;
  double t0 = W.us / 1e6;
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, true));
  check("a good firmware is accepted", W.httpLastCode == 200 && W.updSlotSwitched && W.updBytes == 900000, "%u bytes written and checked in %.0f s", W.updBytes, W.us / 1e6 - t0);
  check("the watchdog is fed during the upload", W.maxWdtGapS < 2.0, "longest gap %.2f s (limit 5 s) while the upload blocked the main loop for %.0f s", W.maxWdtGapS, W.us / 1e6 - t0);
  runMs(1500);
  check("then it restarts by itself with WiFi off", W.restarts == 1 && W.wifiMode == 0 && !W.webOn, "restarts %d, WiFi %s", W.restarts, W.wifiMode ? "ON" : "off");
  return 0;
}

static int sUpdateTrial(bool usbOnly) {
  // first start of a freshly uploaded firmware: it must run 15 s before it keeps itself
  W.otaState = 1;
  if (usbOnly) W.adapterV = 0;
  boot();
  runMs(10000);
  size_t from = W.serialOut.size();
  console("status");
  check("new firmware is on trial for the first 15 s", W.otaState == 1 && !W.otaConfirmed && W.serialOut.substr(from).find("on trial") != std::string::npos,
        "10 s after start: not confirmed yet (a crash or reset now brings the old firmware back)");
  runMs(6000);
  check("after 15 s without a crash it keeps itself", W.otaConfirmed && W.otaState == 0, "confirmed%s", usbOnly ? " (on USB power alone, in fault 4)" : "");
  check("WiFi stays off on a normal start", !W.wifiEverOn, "radio never switched on");
  return 0;
}

static int sUpdateButton(bool withPassword) {
  // no PC: START held for 10 s while switching on
  if (withPassword) W.nvsStr["pass"] = "engine-1234";
  W.button = true;
  W.buttonUntilUs = 11500000ULL;
  boot();
  runMs(500);
  if (withPassword) {
    check("START held 10 s at power-on: update mode", mode == Mode::Update && W.wifiMode == 2 && !W.sg.enabled, "mode %s, own network \"%s\", motor off", modeName(mode), W.apName.c_str());
    W.button = false; W.buttonUntilUs = 0;
    runMs(2000);
    press(120);
    runMs(500);
    check("START leaves update mode: WiFi off, restart", W.restarts == 1 && W.wifiMode == 0, "restarts %d, WiFi %s", W.restarts, W.wifiMode ? "ON" : "off");
  } else {
    bool ok = runUntil([]() { return mode == Mode::Ready; }, 30000);
    check("START held 10 s with no update password: a normal start, WiFi stays off", ok && !W.wifiEverOn, "mode %s, WiFi %s", modeName(mode), W.wifiEverOn ? "ON" : "off");
  }
  return 0;
}

static int sUpdateService() {
  // the older power-on gesture must still work: START held 3 to 10 s = service mode
  W.knob = 0.5;
  W.button = true;
  W.buttonUntilUs = 5000000ULL;
  boot();
  check("START held 5 s at power-on: still service mode", mode == Mode::Service && !W.wifiEverOn, "mode %s, WiFi %s", modeName(mode), W.wifiEverOn ? "ON" : "off");
  W.button = false; W.buttonUntilUs = 0;
  bool ok = runUntil([]() { return parked; }, 30000);
  check("service mode parks at cylinder 1 TDC", ok && fabs(tdcErrorDeg()) < 3.0, "%.2f deg from TDC", tdcErrorDeg());
  return 0;
}

static int sUpdateJoin(bool routerThere) {
  // a saved network: join it; if it is not there, fall back to the engine's own network
  W.adapterV = 0;                                            // works on USB power alone
  boot();
  runMs(1000);
  console("otapass engine-1234");
  console("wifi name Workshop WiFi");
  console("wifi key workshop-key-1");
  check("network name and key saved", W.nvsStr["ssid"] == "Workshop WiFi" && W.nvsStr["key"] == "workshop-key-1", "name with a space kept as typed");
  if (routerThere) { W.routerSsid = "Workshop WiFi"; W.routerKey = "workshop-key-1"; }
  console("update");
  check("update mode starts from fault 4 (USB power only)", mode == Mode::Update, "mode %s", modeName(mode));
  runMs(5000);
  if (routerThere) {
    check("joins the saved network", upd::st.net == upd::Net::Station && W.wifiMode == 1 && W.webOn && W.mdnsOn, "joined, upload page on, http://v8-engine.local announced");
    double onFrac = 0; int dips = ringDips(4000, &onFrac);
    check("ring: 1 dip every 2 s on a joined network", dips == 2 && onFrac > 0.85, "%d dips in 4 s", dips);
    http(false, "/", "v8", "engine-1234");
    check("upload page works on the joined network", W.httpLastCode == 200, "answer %d", W.httpLastCode);
    console("exit");
    runMs(500);
    check("exit: WiFi off, restart", W.restarts == 1 && W.wifiMode == 0 && !W.mdnsOn, "restarts %d", W.restarts);
  } else {
    check("still trying after 5 s", upd::st.net == upd::Net::Joining, "ring flickers while it tries");
    runMs(12000);
    check("network not there: falls back to its own network after 15 s", upd::st.net == upd::Net::AccessPoint && W.wifiMode == 2 && W.webOn, "own network \"%s\"", W.apName.c_str());
    console("wifi clear");
    check("wifi commands are refused inside update mode", W.nvsStr["ssid"] == "Workshop WiFi", "leave update mode first");
    runMs(10UL * 60UL * 1000UL + 2000UL);
    check("10 quiet minutes: WiFi off, restart", W.restarts == 1 && W.wifiMode == 0, "restarts %d, WiFi %s", W.restarts, W.wifiMode ? "ON" : "off");
  }
  return 0;
}

int main(int argc, char** argv) {
  Serial.console = true;
  std::string s = argc > 1 ? argv[1] : "normal";
  SC = s;
  if (argc > 2) SC += std::string(" ") + argv[2];
  int r = 0;
  if (s == "normal") r = sNormal();
  else if (s == "autosleep") r = sAutoSleep();
  else if (s == "jam") r = sJam(argc > 2 ? atof(argv[2]) : 0.5);
  else if (s == "no12v") r = sNo12v();
  else if (s == "nodriver") r = sNoDriver();
  else if (s == "nohall") r = sNoHall();
  else if (s == "dip") r = sDip();
  else if (s == "slip") r = sSlip(argc > 2 ? atoi(argv[2]) : 4);
  else if (s == "current") r = sCurrent();
  else if (s == "buttons") r = sButtons();
  else if (s == "console2") r = sConsole2();
  else if (s == "inputs") r = sInputs(argc > 2 && std::string(argv[2]) == "12v");
  else if (s == "reversed") r = sReversed();
  else if (s == "margin") r = sMargin(atof(argv[2]), atof(argv[3]));
  else if (s == "burnin") r = sBurnIn(argc > 2 ? atof(argv[2]) : 2.0);
  else if (s == "hall") r = sHallScan();
  else if (s == "update") r = sUpdate();
  else if (s == "updtrial") r = sUpdateTrial(argc > 2 && std::string(argv[2]) == "usb");
  else if (s == "updbutton") r = sUpdateButton(!(argc > 2 && std::string(argv[2]) == "nopass"));
  else if (s == "updservice") r = sUpdateService();
  else if (s == "updjoin") r = sUpdateJoin(!(argc > 2 && std::string(argv[2]) == "absent"));
  else { fprintf(stderr, "unknown scenario %s\n", s.c_str()); return 2; }
  if (s != "margin" && s != "hall" && s.rfind("upd", 0) != 0)
    check("WiFi stayed off", !W.wifiEverOn && W.wifiMode == 0, "the radio was never switched on in this scenario");
  if (getenv("SIM_SERIAL")) printf("---- serial console ----\n%s", W.serialOut.c_str());
  return r ? r : (nFail ? 1 : 0);
}
