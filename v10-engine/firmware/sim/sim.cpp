// =============================================================================
// Whole-engine simulator: the REAL controller firmware (../v10_engine/main.cpp,
// unchanged) and the REAL step library (lib/FastAccelStepper-1.3.4, unchanged)
// compiled for this computer and run against models of everything they are wired
// to on the board:
//   - the ESP32's pulse hardware (MCPWM timer, pulse counter) that works off the
//     step library's queue, and the library's own 4 ms task
//   - TMC2209 over UART: its registers, its power-on values, its status flags
//   - the stepper motor at coil level, driven the way StealthChop does it: with a
//     voltage that a slow regulator trims to the set current. So it can lose
//     steps, stall, and draw far more than the set current for a moment in a jam
//   - belt 3:1, crank + rods + pistons as inertia and friction, optional jams
//   - the hall sensor and its magnet in the rear end web (field vs angle)
//   - speed knob (ADC), START button (with bounce), START ring (PWM)
//   - the board's power path: adapter -> F1 -> D1 -> C1 -> driver / regulator -> D3 -> ESP32
//   - the settings memory, with the standstill of the ESP32 while it erases flash
// The clock runs on inside loop(): every call into the hardware takes time.
//
// Build and run with tools/simulate_engine.py, which writes docs/SIMULATION.md.
// It is a model: it tests the firmware's behaviour and the margins, it cannot
// find a bad solder joint or a part that differs from its datasheet.
// =============================================================================
#include <Arduino.h>
#include <vector>
#include <string>
#include "FastAccelStepper.h"
#include "fas_queue/stepper_queue.h"

#ifndef SIM_J_MOTOR
#define SIM_J_MOTOR 16.4e-6         // kg m2 at the motor: rotor 5.4e-6 + (damper, crank, pulley, rods, pistons as solid parts) / 9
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
static const double STEP_RAD = TWO_PI_ / 3200.0;   // one 1/16 step at the motor
static const double NR = 50.0;                     // rotor teeth: electrical angle = 50 x mechanical
static const double T_HOLD = 0.40, I_RATED = 1.7;  // 17HS4401S
static const double KT = T_HOLD / (1.41421356 * I_RATED);   // N m per amp of phase-current amplitude (= V s of back-EMF)
static const double R_PH = 1.5, L_PH = 2.8e-3;
static const double R_LOOP = R_PH + 0.34 + 0.11;   // coil + the driver's switches + sense resistor
static const double RATIO = 3.0;
static const double HALL_AT_DEG = 90.0;            // magnet under the sensor at this crank angle (config HALL_PHI)
static const double R_MAG = 22.2, R_SENS = 30.8;   // mm from the crank axis: magnet centre, sensor element
static const double DT = 50e-6;                    // the physics step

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

// ---- the ESP32's pulse hardware: what the MCPWM timer and its interrupt do with the library's queue --------
// (StepperISR_idf4_esp32_mcpwm_pcnt.cpp; that interrupt lives in RAM, so it goes on while the flash is busy)
static struct Pulses {
  bool on = false, pause = false;
  uint64_t next = 0, last = 0, readyAt = 0;               // in ticks of 1/16 us
  uint32_t period = 400, newPeriod = 400;
  uint8_t left = 0;
} P;
static double fieldTo = 0;                                // where the driver's sequencer stands, in 1/16 steps
static double perPulse = 1;                               // 1/16 steps per pulse, signed
static uint64_t taskDueUs = 0;
static FastAccelStepperEngine* engine = nullptr;

static void onePulse() {
  auto& u = PCNT.conf_unit[7];                            // the counter the firmware reads the crank angle from
  int back = (GPIO.level[SIM_PIN_DIR] ? u.hctrl : u.lctrl) == PCNT_MODE_REVERSE;
  int c = PCNT.cnt_unit[7].cnt_val + (back ? -1 : 1);
  if (c == u.conf2.cnt_h_lim || c == u.conf2.cnt_l_lim) c = 0;
  PCNT.cnt_unit[7].cnt_val = (int16_t)c;
  if (W.v12 > 4.5 && W.driverPresent) {
    perPulse = (GPIO.level[SIM_PIN_DIR] ? 1.0 : -1.0) * 16.0 / W.tmc.microsteps();
    fieldTo += perPulse;
  }
}
static void loadCommand(StepperQueue* q) {
  auto& e = q->entry[q->read_idx & QUEUE_LEN_MASK];
  if (e.toggle_dir) GPIO.level[q->dirPin] ^= 1;
  P.left = e.steps; P.pause = e.steps == 0; P.newPeriod = e.ticks;
  PCNT.cnt_unit[0].cnt_val = 0;
}
static void nextCommand(StepperQueue* q) {
  if (q->read_idx != q->next_write_idx) {
    q->read_idx = q->read_idx + 1;
    if (q->read_idx != q->next_write_idx) { loadCommand(q); return; }
  }
  q->_isRunning = false; P.on = false; P.readyAt = P.next + P.period;
}
static uint64_t ticksNow() { return W.us * 16ULL + W.ns * 2ULL / 125ULL; }
static void pulses() {
  StepperQueue* q = &fas_queue[0];
  const uint64_t t = W.us * 16ULL;
  while (P.on && P.next <= t) {
    P.newPeriod = P.period;
    if (P.pause) nextCommand(q);
    else { onePulse(); P.last = P.next; PCNT.cnt_unit[0].cnt_val++; if (--P.left == 0) nextCommand(q); }
    P.next += P.period; P.period = P.newPeriod;
  }
  StepGen& g = W.sg;
  if (P.on || P.last + P.period > t) {                    // the driver spreads each step over the time to the next one
    double f = std::min(1.0, (double)(t - P.last) / P.period);
    g.pos = fieldTo - perPulse * (1.0 - f);
    g.v = P.pause ? 0.0 : perPulse * 16e6 / P.period;
    g.stoppedFor = 0;
  } else {
    g.pos = fieldTo; g.v = 0; g.stoppedFor += DT;
  }
}

// ---- driver and motor ------------------------------------------------------------------------------------
static bool chipSetUp() { return !(W.tmc.gconf & 1) && W.tmc.microsteps() == 16; }
static void chipReset() {                                 // its supply was gone for a moment: registers back to power-on values
  double trimmer = W.tmc.trimmerMa;
  W.tmc = Tmc(); W.tmc.trimmerMa = trimmer;
  W.drvResetFlag = true;
  fieldTo = 64.0 * floor(fieldTo / 64.0 + 0.5);           // the sequencer starts at its first position again
}
static bool energised() { return W.sg.enabled && W.driverPresent && W.v12 > 4.5 && W.tmc.chopperOn() && !W.drvOverTemp; }

static void motor() {
  StepGen& g = W.sg;
  W.runMa = W.tmc.runMa(); W.holdFrac = W.tmc.holdFrac();
  const bool on = energised();
  double iPk = W.runMa / 1000.0 * 1.41421356;
  if (g.stoppedFor > 0.45) iPk *= W.holdFrac;              // TPOWERDOWN: hold current at standstill
  const double tMax = KT * iPk;
  if (!on) {
    W.ia = W.ib = 0; W.pwmAuto = 0; W.pkA = W.pkB = 0; W.pCoils = 0;
  } else {
    // StealthChop puts out a voltage: resistance x current + a part that grows with the speed + what its
    // regulator adds. The regulator looks at the current peak of every half wave and may then change the
    // voltage by PWM_REG / 2 counts of 255 only. There is no other current limit in this mode.
    const double wTune = 18.8;                             // speed at which the driver tuned itself (60 RPM at the crank)
    const double uTune = hypot(R_LOOP * iPk + KT * wTune, NR * wTune * L_PH * iPk);
    const double vMax = std::max(0.0, W.v12 - 0.1);
    const double w = fabs(g.v) * STEP_RAD;
    const double u = std::min(std::max(R_LOOP * iPk + (uTune - R_LOOP * iPk) / wTune * w + W.pwmAuto, 0.0), vMax);
    const double fe = g.pos * TWO_PI_ / 64.0, re = NR * W.thM;
    const double ua = u * cos(fe), ub = u * sin(fe), k = DT / L_PH;
    W.ia = (W.ia + k * (ua + KT * W.wM * sin(re))) / (1.0 + k * R_LOOP);
    W.ib = (W.ib + k * (ub - KT * W.wM * cos(re))) / (1.0 + k * R_LOOP);
    W.pCoils = ua * W.ia + ub * W.ib;
    W.pkA = std::max(W.pkA, fabs(W.ia)); W.pkB = std::max(W.pkB, fabs(W.ib));
    const double q = 0.5 * W.tmc.pwmReg() * vMax / 255.0;
    auto halfWave = [&](double volts, bool& sign, double& peak) {
      if ((volts >= 0) == sign) return;
      sign = volts >= 0;
      W.pwmAuto += 0.5 * std::max(-q, std::min(q, (iPk - peak) * R_LOOP));
      peak = 0;
    };
    halfWave(ua, W.sA, W.pkA); halfWave(ub, W.sB, W.pkB);
  }
  const double re = NR * W.thM;
  const double tEm = KT * (W.ib * cos(re) - W.ia * sin(re));
  // iron losses damp the rotor towards the field, but only while it is locked to it: a slipping rotor is not dragged along
  double kDamp = 0;
  const double wCmd = g.v * STEP_RAD;
  if (on) {
    const double w0 = sqrt(NR * tMax / SIM_J_MOTOR), s = (wCmd - W.wM) * NR / w0;
    kDamp = 2.0 * 0.12 * sqrt(NR * tMax * SIM_J_MOTOR) / (1.0 + s * s);
  }
  const double tDrive = tEm + kDamp * (wCmd - W.wM);
  // friction of the engine, seen at the motor (uneven over a turn: 8 pistons), and a tight spot if there is one
  double phi = crankDeg();
  double tF = W.dragNm * (1.0 + W.ripple * sin(4.0 * phi * TWO_PI_ / 360.0));
  if (W.stiffNm > 0) { double d = fmod(phi - W.stiffAtDeg, 360.0); if (d < 0) d += 360.0; if (d < W.stiffDeg) tF += W.stiffNm; }
  tF /= RATIO;
  if (!on) tF += 0.004;                                    // detent torque keeps a free rotor from drifting
  double tLoad = 0;
  if (W.jam && W.jamSpring > 0 && W.thM > W.jamTh) tLoad = W.jamSpring * (W.thM - W.jamTh);   // a finger, a cable, foam
  double wNew;
  const double tNet = tDrive - tLoad;
  if (W.handOn) {
    wNew = W.dirSign * W.handRpm * RATIO * TWO_PI_ / 60.0;
  } else if (fabs(W.wM) < 0.02 && fabs(tNet) <= tF) {
    wNew = 0;                                              // stuck
  } else {
    double dir = fabs(W.wM) >= 0.02 ? (W.wM > 0 ? 1 : -1) : (tNet > 0 ? 1 : -1);
    wNew = W.wM + DT * (tNet - dir * tF - 2e-5 * W.wM) / SIM_J_MOTOR;
    if (fabs(W.wM) >= 0.02 && wNew * W.wM < 0) wNew = 0;   // friction cannot reverse it
  }
  double thNew = W.thM + DT * wNew;
  bool against = W.jam && W.jamSpring <= 0 && thNew >= W.jamTh - 0.02;
  if (W.jam && W.jamSpring <= 0 && thNew >= W.jamTh && wNew > 0) { thNew = W.jamTh; wNew = 0; }   // crank against a hard stop
  if (W.jam && on && (against || tLoad > 0)) {
    W.peakJamNm = std::max(W.peakJamNm, fabs(tEm) * RATIO);
    if (fabs(tEm) > 1.4 * tMax) W.lastHardUs = W.us;       // pushing harder than the set current should allow
  }
  if (W.rattleDeg > 0) {                                    // stalled, and thrown back two electrical cycles at a time
    thNew = W.jamTh + W.rattleDeg * RATIO * TWO_PI_ / 360.0 * sin(g.pos * TWO_PI_ / 128.0); wNew = 0;
  }
  W.thM = thNew; W.wM = wNew; W.tEm = tEm;
  W.peakCrankNm = std::max(W.peakCrankNm, fabs(tEm) * RATIO);
  W.peakRpm = std::max(W.peakRpm, fabs(trueRpm()));
  if (on && g.v != 0 && !chipSetUp()) W.wrongDriveS += DT;
  W.slipSteps = g.pos - W.thM / STEP_RAD;
  if (on && g.v != 0 && tMax > 1e-6) W.maxLoadFrac = std::max(W.maxLoadFrac, fabs(tEm) / tMax);
}

// ---- hall sensor -------------------------------------------------------------------------------------------
static void hall() {
  int level = 1;
  if (W.hallConnected) {
    double d = fmod(crankDeg() - HALL_AT_DEG, 360.0);
    if (d > 180) d -= 360; if (d < -180) d += 360;
    double b = fabs(d) < 80 ? fabs(hallField(d)) : 0;      // omnipolar sensor; far away the field is below 1 mT
    if (b > W.hallBop) W.hallOut = 0; else if (b < W.hallBrp) W.hallOut = 1;
    level = W.hallOut;
  }
  if (W.hallNoise > 0) {                                   // a spike shows the wrong level for a moment
    static uint32_t seed = 99;
    if (W.us >= W.noiseUntilUs) {
      seed = seed * 1664525u + 1013904223u;
      if ((seed >> 8) % 1000000 < W.hallNoise * DT * 1e6) W.noiseUntilUs = W.us + 50 * (1 + (seed >> 4) % 6);
    }
    if (W.us < W.noiseUntilUs) level = !level;
  }
  if (level != W.hallLevel) {
    if (level == 0) W.hallOnDeg = crankDeg();
    else { W.hallPulseDeg = fabs(crankDeg() - W.hallOnDeg); W.hallPulses++; }
    W.hallLevel = level;
    if (W.flashBusy) W.hallPending = true;                 // the firmware's hall interrupt lives in flash: it has to wait
    else if (W.hallIsr) W.hallIsr();
  }
}

// ---- power path --------------------------------------------------------------------------------------------
static void power(double dt) {
  double pMotor = energised() ? W.pCoils + 0.10 : 0.03;    // what the driver really puts into the coils, also in a jam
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
  if (W.v12 >= 4.0 && vNew < 4.0) W.drvUvFlag = true;       // driver loses its supply
  if (W.v12 < 4.5 && vNew >= 4.5) chipReset();             // and comes back reset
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

// ---- the clock ---------------------------------------------------------------------------------------------
static void step50() {
  W.us += 50;
  pulses();
  power(DT);
  motor();
  hall();
  if (W.trace && W.us % 10000 == 0)
    fprintf(W.trace, "%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,%.3f,%d,%.1f,%.3f\n", W.us / 1e6, W.sg.v * 60.0 / 9600.0, trueRpm(), fmod(crankDeg(), 360.0),
            W.v12, W.iIn, W.ring, W.hallLevel, W.slipSteps, W.tEm * RATIO);
  if (W.flashBusy) return;
  if (engine && W.us >= taskDueUs) { taskDueUs = W.us + 4000; engine->manageSteppers(); }     // the library's task, on the other core
  if (W.wdtOn && W.us - W.lastWdtUs > 5000000ULL) { W.wdtOn = false; throw ChipReset{"watchdog"}; }
  if (W.giveUpUs && W.us > W.giveUpUs) { W.giveUpUs = 0; throw ChipReset{"the scenario gave up waiting"}; }
}
void spend(uint64_t ns) {
  static uint64_t owed = 0;                                // time that has still to be simulated. Not part of "now"
  static bool busy = false;
  owed += ns;
  if (busy) return;                                        // called from inside a step (the library's task, the hall interrupt): the loop below goes on
  struct Done { ~Done() { busy = false; owed = 0; } } done;   // also when the chip restarts in the middle of it
  busy = true;
  while (W.ns + owed >= 50000) { owed -= 50000 - W.ns; W.ns = 0; step50(); }
  W.ns += owed;
}
void flashErase() {
  W.erases++;
  W.eraseMaxRpm = std::max(W.eraseMaxRpm, fabs(W.sg.v) * 60.0 / 9600.0);
  W.flashBusy = true;
  advanceUs((uint64_t)(W.eraseMs * 1000.0));
  W.flashBusy = false;
  if (W.hallPending) { W.hallPending = false; if (W.hallIsr) W.hallIsr(); }
}
}  // namespace sim

// ---- the step library's hardware functions, on the pulse hardware above ----------------------------------------
gpio_dev_t GPIO;
pcnt_dev_t PCNT;
void simPin(int pin, int level) { GPIO.level[pin] = level; if (pin == SIM_PIN_EN) sim::W.sg.enabled = level == 0; }
void simStartTask(void* e) { sim::engine = (FastAccelStepperEngine*)e; }
void StepperQueue::init_mcpwm_pcnt(uint8_t, uint8_t step_pin) { _step_pin = step_pin; }
void StepperQueue::startQueue_mcpwm_pcnt() {
  _isRunning = true; _nextCommandIsPrepared = false;
  sim::loadCommand(this);
  sim::P.on = true; sim::P.period = sim::P.newPeriod; sim::P.next = sim::ticksNow() + 2;
}
void StepperQueue::forceStop_mcpwm_pcnt() { sim::P.on = false; sim::P.readyAt = sim::P.next; _isRunning = false; read_idx = next_write_idx; }
bool StepperQueue::isReadyForCommands_mcpwm_pcnt() const { return isRunning() || sim::ticksNow() >= sim::P.readyAt; }
uint16_t StepperQueue::_getPerformedPulses_mcpwm_pcnt() const { return (uint16_t)PCNT.cnt_unit[0].cnt_val; }
void StepperQueue::connect_mcpwm_pcnt() {}
void StepperQueue::disconnect_mcpwm_pcnt() {}
void StepperQueue::init_rmt(uint8_t, uint8_t) {}           // the RMT pulse hardware is not used
void StepperQueue::startQueue_rmt() {}
void StepperQueue::forceStop_rmt() {}
bool StepperQueue::isReadyForCommands_rmt() const { return true; }
uint16_t StepperQueue::_getPerformedPulses_rmt() const { return 0; }
void StepperQueue::connect_rmt() {}
void StepperQueue::disconnect_rmt() {}

HardwareSerial Serial, Serial2;
EspClass ESP;
#include <WiFi.h>
#include <ESPmDNS.h>
#include <Update.h>
WiFiClass WiFi;
MDNSResponder MDNS;
UpdateClass Update;
int digitalRead(uint8_t pin) {
  sim::spend(200);
  if (pin == SIM_PIN_HALL) return sim::W.hallLevel;
  if (pin == SIM_PIN_BUTTON) {
    if (sim::W.us < sim::W.sparkUntilUs) return LOW;
    return sim::W.button && (!sim::W.buttonUntilUs || sim::W.us < sim::W.buttonUntilUs) ? LOW : HIGH;
  }
  return HIGH;
}
uint32_t analogReadMilliVolts(uint8_t pin) {
  sim::spend(60000);
  if (pin != SIM_PIN_POT) return 0;
  static uint32_t seed = 12345;
  seed = seed * 1664525u + 1013904223u;
  double noise = ((seed >> 16) % 31) - 15.0;               // +-15 mV of ADC noise
  double mv = sim::W.knob * 3300.0 + noise;
  seed = seed * 1664525u + 1013904223u;
  if ((seed >> 16) % 1000 < sim::W.knobNoise * 1000.0) { seed = seed * 1664525u + 1013904223u; mv = (seed >> 16) % 3300; }   // worn track
  if (mv > 3120) mv = 3120;                                // the ESP32 ADC is flat at the top
  return mv < 0 ? 0 : (uint32_t)mv;
}

// ------------------------------------------------------------------ the firmware itself
#ifndef FW_MAIN
#define FW_MAIN "../v10_engine/main.cpp"                   // another version: simulate_engine.py --firmware <folder>
#endif
#include FW_MAIN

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
static void chipStops(const sim::ChipReset& r) {           // the ESP32 restarts: its pins let go, its loop no longer runs
  W.restarts++; W.restartWhy = r.why; W.restartUs = W.us; W.wdtOn = false; W.giveUpUs = 0;
  sim::P.on = false; sim::engine = nullptr; W.sg.enabled = false; W.ring = 0;
  if (W.restartWhy == "watchdog") { W.wifiMode = 0; W.webOn = false; }
  event("the ESP32 restarts: %s", r.why);
}
static void runMs(uint32_t ms) {
  const uint64_t end = W.us + (uint64_t)ms * 1000ULL;
  while (W.us < end) {
    if (W.restarts) { sim::advanceUs(end - W.us); return; }
    try {
      loop();
      if (mode != lastMode) { event("mode %s -> %s", modeName(lastMode), modeName(mode)); lastMode = mode; }
      sim::spend(W.passNs);
    } catch (const sim::ChipReset& r) { chipStops(r); }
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
  W.button = false; runMs(60);
}
static bool boot(double limitS = 0) {
  if (limitS > 0) W.giveUpUs = W.us + (uint64_t)(limitS * 1e6);
  try { setup(); } catch (const sim::ChipReset& r) { chipStops(r); return false; }
  W.giveUpUs = 0;
  lastMode = mode;
  event("boot done, mode %s", modeName(mode));
  return true;
}
static bool toReady() { return runUntil([]() { return mode == Mode::Ready; }, 40000); }   // up to 1.3.0 it homed first
static bool turning() { return (mode == Mode::Run || mode == Mode::Idle) && fabs(sim::trueRpm()) > 15.0; }
// how many presses of START it takes until the crank really turns; 0 = never
static int pressesToRun(int most) {
  for (int n = 1; n <= most; n++) {
    press(120);
    for (int i = 0; i < 250 && !turning() && !(i > 40 && (mode == Mode::Ready || mode == Mode::Fault || mode == Mode::Sleep)); i++) runMs(100);
    if (turning()) return n;
    runMs(1600);
  }
  return 0;
}
static void turnKnob(double to, uint32_t ms) {
  const double from = W.knob;
  for (uint32_t i = 10; i <= ms; i += 10) { W.knob = from + (to - from) * i / ms; runMs(10); }
  W.knob = to;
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
static const double CRANK = sim::RATIO * sim::TWO_PI_ / 360.0;            // rotor angle per crank degree
static void jamAhead(double deg) { W.peakJamNm = 0; W.lastHardUs = 0; W.jamSpring = 0; W.jamTh = W.thM + deg * CRANK; W.jam = true; }
static double degTo(double crankAngle) { double d = fmod(crankAngle - sim::crankDeg(), 360.0); if (d < 5) d += 360; return d; }
static double secondsUntilOff(uint32_t maxMs) {            // how long the driver stays on from now
  uint64_t t0 = W.us;
  runUntil([]() { return !W.sg.enabled; }, maxMs);
  return W.sg.enabled ? 999.0 : (W.us - t0) / 1e6;
}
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
  check("no fault at power-on", fault == F_NONE, "mode %s, fault %d", modeName(mode), (int)fault);
  double c0 = sim::crankDeg(), lo = 1, hi = 0, moved = 0;
  for (int i = 0; i < 4000; i++) { runMs(1); lo = std::min(lo, W.ring); hi = std::max(hi, W.ring); moved = std::max(moved, fabs(sim::crankDeg() - c0)); }
  check("power-on: the crank stands still until someone presses START", mode == Mode::Ready && moved < 0.5 && !W.sg.enabled,
        "mode %s, crank moved %.1f degrees in 4 s, motor %s", modeName(mode), moved, W.sg.enabled ? "powered" : "off");
  check("power-on: the ring breathes (ready)", lo < 0.4 && hi > 0.9, "ring level %.2f to %.2f", lo, hi);
  toReady();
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
  check("found the crank's position by itself", synced, "synced %s after one turn", synced ? "yes" : "no");
  note("hall pulse", "magnet seen for %.1f crank degrees per pass (firmware accepts 2 to 90)", W.hallPulseDeg);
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
  check("timing held", stepsToCrankDeg(worstSyncError) < 1.0, "worst timing error %.2f crank degrees over %lu magnet passes",
        stepsToCrankDeg(worstSyncError), (unsigned long)magnetPasses);
  check("no steps lost", fabs(W.slipSteps) < 20, "motor is %.0f microsteps from where it was told to be", W.slipSteps);
  check("torque margin", W.maxLoadFrac < 0.7, "the motor used at most %.0f %% of the torque it has", W.maxLoadFrac * 100);
  check("supply stays up", W.v12Min > 10.5 && !W.espBrownout, "12 V rail lowest %.2f V", W.v12Min);
  runMs(4000);
  check("ready after a stop: motor off", mode == Mode::Ready && !W.sg.enabled, "mode %s, motor %s", modeName(mode), W.sg.enabled ? "still holding" : "off");
  // homing, for the maker: console `home`
  double t0 = W.us / 1e6;
  console("home");
  bool ok = runUntil([]() { return mode == Mode::Ready; }, 30000);
  check("`home` finds the magnet and parks", ok && fault == F_NONE, "took %.1f s", W.us / 1e6 - t0);
  check("parked at cylinder 1 TDC", fabs(tdcErrorDeg()) < 3.0, "crank is %.2f deg from TDC (the sensor switches on stronger field than it "
        "switches off at, which reads the magnet about 2 deg late; `trim` on the console corrects it)", tdcErrorDeg());
  summary();
  fclose(W.trace); W.trace = nullptr;
  return 0;
}

static int sAutoSleep() {
  W.knob = 0.4;
  boot(); toReady();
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
  boot(); toReady();
  press(120);
  runMs(15000);
  double rpm = sim::trueRpm();
  jamAhead(5.0);
  runUntil([]() { return W.thM >= W.jamTh - 0.01; }, 1000);
  double tJam = W.us / 1e6;
  event("crank jammed at %.0f RPM", rpm);
  bool got = runUntil([]() { return mode == Mode::Fault; }, 30000);
  check("jam detected", got, "fault %d raised %.1f s after the jam at %.0f RPM", (int)fault, W.us / 1e6 - tJam, rpm);
  check("fault is 'no rotation' or 'lost steps'", fault == F_STALL || fault == F_SYNC, "fault code %d", (int)fault);
  check("motor switched off", !W.sg.enabled, "outputs %s", W.sg.enabled ? "on" : "off");
  double hard = W.lastHardUs ? W.lastHardUs / 1e6 - tJam : 0.0;
  check("the hard first push is over within 0.15 s", hard < 0.15, "the driver took %.2f s to bring its current down to the set 400 mA", hard);
  note("jam torque", "the motor pushed with up to %.2f N m at the crank in the first moment, then with the 0.28 N m of its set current", W.peakJamNm);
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

// 1.4.0: how long the motor pushes against a jam, wherever in the turn it happens
static int sJamTimes() {
  W.knob = 0.0;
  boot(); toReady();
  double worst = 0; int codes = 0;
  for (int k = 0; k < 12; k++) {
    int n = pressesToRun(3);
    runMs(9000);
    jamAhead(degTo(30.0 * k + 7.0));
    runUntil([]() { return W.thM >= W.jamTh - 0.01; }, 8000);
    double s = secondsUntilOff(20000);
    worst = std::max(worst, s); codes += fault == F_STALL || fault == F_SYNC;
    if (n == 0) break;
    W.jam = false; runMs(2500);
  }
  check("jam at idle, 12 places round the turn: motor off within 3.4 s", worst < 3.4, "worst place %.1f s (the magnet comes round once in 3 s at 20 RPM)", worst);
  check("... and every one of them was a jam code (2 or 3)", codes == 12, "%d of 12", codes);
  // the crank is already stuck when START is pressed: from ready and from sleep, slow and fast knob
  double wStart = 0;
  for (int k = 0; k < 4; k++) {
    if (pressesToRun(3) == 0) break;
    runMs(6000);
    W.knob = k & 1 ? 1.0 : 0.0;
    press(k & 2 ? 2300 : 120);
    runUntil([]() { return mode == Mode::Ready || mode == Mode::Sleep; }, 15000);
    runMs(3000);
    jamAhead(0.0);
    press(120);
    wStart = std::max(wStart, secondsUntilOff(20000));
    W.jam = false; W.knob = 0; runMs(2500);
  }
  check("already stuck when START is pressed: motor off within 5 s", wStart < 5.0, "worst of 4 starts %.1f s", wStart);
  // ... and someone presses START again because nothing moves: every press stops it or starts it again
  double wFour = 0, wOn = 0;
  for (int k = 0; k < 6; k++) {
    if (pressesToRun(3) == 0) break;
    runMs(6000);
    press(120);
    runUntil([]() { return mode == Mode::Ready; }, 15000);
    runMs(3000);
    W.knob = 0.5 * (k / 2); runMs(500);
    jamAhead(0.0);
    const uint64_t t0 = W.us;
    auto offAfter = [&]() { runUntil([]() { return !W.sg.enabled; }, 20000); return W.sg.enabled ? 999.0 : (W.us - t0) / 1e6; };
    if (k & 1) {                                           // one press every 1.5 s, on and on
      for (int i = 0; i < 40 && mode != Mode::Fault; i++) { press(120); runUntil([]() { return mode == Mode::Fault; }, 1300); }
      wOn = std::max(wOn, mode == Mode::Fault ? (W.us - t0) / 1e6 : 999.0);
    } else {                                               // starts it, 3 s later four quick presses, then hands off
      press(120); runMs(2800);
      for (int i = 0; i < 4 && mode != Mode::Fault; i++) { press(80); runMs(300); }
      wFour = std::max(wFour, offAfter());
    }
    W.jam = false; W.knob = 0; runMs(2500);
  }
  check("stuck, and START pressed four more times: motor off within 6.5 s of the first press", wFour < 6.5, "worst of 3 speeds %.1f s", wFour);
  check("stuck, and someone goes on pressing START every 1.5 s: motor off within 15 s", wOn < 15.0, "worst of 3 speeds %.1f s", wOn);
  double wHome = 0;
  for (int k = 0; k < 6; k++) {
    console("clear");
    runMs(300);
    jamAhead(20.0 + 55.0 * k);
    runUntil([]() { return W.thM >= W.jamTh - 0.01; }, 9000);
    wHome = std::max(wHome, secondsUntilOff(20000));
    W.jam = false; runMs(2500);
  }
  check("jam while it finds its position (15 RPM), 6 places: motor off within 6 s", wHome < 6.0, "worst place %.1f s", wHome);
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
  // 1.4.0: the adapter goes in after the USB cable. START used to end in "finding its position" for ever
  W.adapterV = 12.0;
  runMs(3000);
  press(120);
  bool ok = runUntil([]() { return mode == Mode::Ready; }, 30000);
  check("12 V plugged in after USB: START clears the fault and it finds its position", ok && fault == F_NONE, "mode %s, crank %.1f deg from TDC", modeName(mode), tdcErrorDeg());
  int p = pressesToRun(2);
  check("... and the next START runs it", p == 1, "%d press(es), crank at %.0f RPM", p, sim::trueRpm());
  return 0;
}

static int sNoDriver() {
  W.driverPresent = false;                                 // driver missing, or its UART pin not connected
  boot();
  runMs(2000);
  check("missing driver is fault 4", mode == Mode::Fault && fault == F_DRIVER, "mode %s, fault %d", modeName(mode), (int)fault);
  int n = countRingFlashes();
  check("ring flashes 4", n == 4, "ring flashed %d times", n);
  // 1.4.0: START (or `clear`) on a fault that is still there used to leave the ring dark for good
  press(120);
  runMs(3000);
  n = countRingFlashes();
  check("START with the driver still missing: the 4 flashes come back", n == 4 && mode == Mode::Fault, "mode %s, ring flashed %d times", modeName(mode), n);
  console("clear");
  runMs(3000);
  n = countRingFlashes();
  check("the same with `clear` on the console", n == 4 && mode == Mode::Fault, "ring flashed %d times", n);
  W.driverPresent = true;
  int p = pressesToRun(3);
  check("driver back: START gets it going without pulling the plug", p > 0 && p <= 2, "%d press(es)", p);
  return 0;
}

static int sNoHall() {
  W.hallConnected = false;
  W.knob = 0.0;
  boot(); if (mode != Mode::Homing) press(120);
  double t0 = W.us / 1e6;
  bool got = runUntil([]() { return mode == Mode::Fault; }, 60000);
  check("missing hall sensor is fault 1", got && fault == F_HALL, "fault %d, %.1f s after START", (int)fault, W.us / 1e6 - t0);
  int n = countRingFlashes();
  check("ring flashes 1", n == 1, "ring flashed %d times", n);
  return 0;
}

// 1.4.0: noise on the hall sensor's wire (nothing on the board filters its supply)
static int sHallNoise() {
  W.hallNoise = 30;
  W.knob = 0;
  boot(); toReady();
  int bad = 0; double worst = 0;
  for (double k : {0.0, 0.4, 1.0}) {
    W.knob = k;
    runMs(1000);
    bad += pressesToRun(3) != 1;
    runMs(60000);
    bad += fault != F_NONE || mode == Mode::Fault;
    worst = std::max(worst, (double)stepsToCrankDeg(worstSyncError));
    press(120);
    toReady();
  }
  check("30 spikes a second on the hall wire: runs on at 20, 60 and 120 RPM, timing within 1.5 degrees", bad == 0 && worst < 1.5,
        "%d false starts or faults, worst timing error %.2f deg, %d changes of level instead of about 240", bad, worst, 2 * W.hallPulses);
  return 0;
}

static int sDip() {
  // A supply dip of 10 to 30 ms resets the driver chip but not the ESP32, which lives on C2. Without its
  // settings the chip makes 8 microsteps per step (its MS pins are on ground) and takes its current from the
  // trimmer on the module: twice the speed, twice the strength.
  W.knob = 0.5;
  boot(); toReady();
  press(120);
  runMs(10000);
  double worst = 0, rpm = 0;
  for (int k = 0; k < 5; k++) {
    runMs(97 * (uint32_t)k);
    event("driver resets (supply dip)");
    W.wrongDriveS = 0; W.peakRpm = 0;
    sim::chipReset();
    bool got = runUntil([]() { return mode == Mode::Fault; }, 5000);
    if (k == 0) {
      check("driver reset is caught", got && fault == F_POWER, "fault %d", (int)fault);
      int n = countRingFlashes();
      check("ring flashes 5", n == 5, "ring flashed %d times", n);
    }
    worst = std::max(worst, W.wrongDriveS); rpm = std::max(rpm, W.peakRpm);
    runMs(2000);
    press(120);
    bool home = runUntil([]() { return mode == Mode::Ready; }, 40000);
    if (k == 0) check("recovers with START", home && fault == F_NONE && fabs(W.runMa - settings.runMa) < 15, "mode %s, driver current back to %.0f mA", modeName(mode), W.runMa);
    press(120);
    runMs(9000);
  }
  check("turned with the wrong settings for less than 0.15 s", worst < 0.15, "longest of 5 dips %.2f s, crank up to %.0f RPM at 71 asked for", worst, rpm);
  // the same dip while nobody watches: ready, then asleep. The next START must simply work
  for (int asleep = 0; asleep < 2; asleep++) {
    press(asleep ? 2300 : 120);
    runUntil([]() { return mode == Mode::Ready || mode == Mode::Sleep; }, 15000);
    runMs(4000);
    sim::chipReset();
    runMs(3000);
    W.wrongDriveS = 0;
    int p = pressesToRun(4);
    runMs(4000);
    check(asleep ? "dip while asleep: one press of START, no lurch, no code" : "dip while ready: one press of START, no lurch, no code",
          p == 1 && W.wrongDriveS < 0.001 && fault == F_NONE && fabs(W.runMa - settings.runMa) < 15, "%d press(es), %.2f s with the wrong settings, driver at %.0f mA", p, W.wrongDriveS, W.runMa);
  }
  // how long the board rides through a power cut
  press(120);
  runUntil([]() { return mode == Mode::Ready; }, 15000);
  runMs(4000);
  W.adapterV = 0; uint64_t t0 = W.us;
  while (W.v12 > 5.6 && W.us - t0 < 2000000) sim::advanceUs(100);
  note("power cut", "with the engine stopped the 12 V rail holds the ESP32 up for about %.0f ms; a longer cut restarts the controller, "
       "which then waits in READY, standing still", (W.us - t0) / 1000.0);
  return 0;
}

static int sSlip(int fullSteps) {
  // a stiff spot makes the rotor fall back by whole electrical cycles (4 full steps = 2.4 crank degrees each)
  W.knob = 0.5;
  boot(); toReady();
  press(120);
  runMs(15000);
  double deg = fullSteps * 1.8 / sim::RATIO;
  event("crank knocked back %.1f degrees", deg);
  W.thM -= fullSteps * 1.8 * sim::TWO_PI_ / 360.0;
  runMs(12000);
  if (deg < 7.0) {
    check("small slip corrected silently", fault == F_NONE && mode == Mode::Run, "%.1f deg slip: fault %d, worst timing error %.1f deg", deg, (int)fault, stepsToCrankDeg(worstSyncError));
    // one knock now and then is no reason to stop: 6 more, one every 40 turns
    for (int k = 0; k < 6 && fault == F_NONE; k++) { turnKnob(k & 1 ? 0.5 : 0.55, 200); runMs(34000); W.thM -= fullSteps * 1.8 * sim::TWO_PI_ / 360.0; }
    runMs(3000);
    check("a knock now and then does not stop it", fault == F_NONE && mode == Mode::Run, "7 knocks in 4 minutes: fault %d", (int)fault);
  } else {
    check("big slip raises 'lost steps'", mode == Mode::Fault && fault == F_SYNC, "%.1f deg slip: fault %d", deg, (int)fault);
    int n = countRingFlashes();
    check("ring flashes 2", n == 2, "ring flashed %d times", n);
  }
  return 0;
}

// 1.4.0: something that slips on every single turn used to go on for ever without a word
static int sSlipping(bool belt) {
  W.knob = belt ? 0.3 : 0.6;
  boot(); toReady();
  press(120);
  runMs(12000);
  int slips = 0; double last = sim::crankDeg();
  for (int i = 0; i < 90000 && mode != Mode::Fault; i++) {
    runMs(1);
    if (sim::crankDeg() - last < 360.0) continue;
    last = sim::crankDeg(); slips++;
    if (belt) W.crankDeg0 -= 6.0;                          // the belt climbs one tooth of the 60T pulley
    else W.thM -= 4 * 1.8 * sim::TWO_PI_ / 360.0;          // a tight spot: the motor drops back 4 full steps = 2.4 degrees
  }
  check(belt ? "belt climbs one tooth on every turn: stops with code 2" : "tight spot, the motor slips on every turn: stops with code 2",
        mode == Mode::Fault && fault == F_SYNC && slips <= 8, "mode %s, fault %d after %d slips", modeName(mode), (int)fault, slips);
  return 0;
}

static int sCurrent() {
  boot(); toReady();
  check("default current is 400 mA", fabs(W.runMa - 400) < 15, "driver set to %.0f mA (it can only be set in steps of about 30 mA)", W.runMa);
  console("current 300");
  check("console sets the current", fabs(W.runMa - 300) < 25 && settings.runMa == 300, "driver now %.0f mA, saved %u", W.runMa, settings.runMa);
  check("setting is stored", W.nvs.count("runma") && W.nvs["runma"] == 300, "saved value %ld", W.nvs.count("runma") ? W.nvs["runma"] : -1L);
  console("current 5000");
  check("silly values refused", settings.runMa == 300, "still %u mA", settings.runMa);
  console("current 250");
  check("too weak for the driver's silent mode refused (below 280 mA)", settings.runMa == 300, "still %u mA", settings.runMa);
  console("current 280");
  check("280 mA is the weakest setting", settings.runMa == 280 && ((W.tmc.ihold_irun >> 8) & 31) >= 8, "saved %u mA, driver current step %u (8 or more wanted)", settings.runMa, (W.tmc.ihold_irun >> 8) & 31);
  loadSettings();
  check("survives a restart", settings.runMa == 280, "loaded %u mA", settings.runMa);
  console("status");
  check("console answers", W.serialOut.find("mode READY") != std::string::npos, "status printed");
  return 0;
}

// 1.4.0: one lost message on the driver's data wire left the motor almost twice as strong, and nothing noticed
static int sLostWrite() {
  boot(); toReady();
  int n0 = W.uartWrites;
  driverConfigured = false; configureDriver();
  const int n = W.uartWrites - n0;
  int bad = 0; double worstMa = W.runMa; int worstN = 0;
  for (int k = 1; k <= n; k++) {
    sim::chipReset();
    W.dropWrite = W.uartWrites + k;
    driverConfigured = false; bool ok = configureDriver();
    sim::advanceUs(1000);
    if (!ok || fabs(W.runMa - 400) > 15 || W.tmc.microsteps() != 16 || W.drvResetFlag) { bad++; if (fabs(W.runMa - 400) > fabs(worstMa - 400)) { worstMa = W.runMa; worstN = k; } }
  }
  W.dropWrite = 0;
  check("one of the driver's settings gets lost on the wire: noticed and sent again", bad == 0,
        "%d settings lost one after the other, %d left the driver set up wrong%s", n, bad, bad ? "" : ", strength 400 mA every time");
  if (bad) note("worst", "message %d lost: %.0f mA instead of 400", worstN, worstMa);
  return 0;
}
static int sButtons() {
  W.knob = 0.5;
  boot(); toReady();
  console("home");
  runMs(1500);                                             // finding its position
  press(120);
  bool run = runUntil([]() { return mode == Mode::Run; }, 30000);
  check("START pressed while homing starts as soon as parked", run, "mode %s", modeName(mode));
  runMs(8000);
  press(2300);                                             // long press
  bool sl = runUntil([]() { return mode == Mode::Sleep; }, 15000);
  check("long press puts it to sleep", sl && !W.sg.enabled, "mode %s", modeName(mode));
  press(120);
  check("press wakes it", mode == Mode::Run, "mode %s", modeName(mode));
  runMs(10000);
  check("no fault", fault == F_NONE, "fault %d", (int)fault);
  // 1.4.0: START was ignored while it slowed down, and holding it while homing did the opposite of the guide
  W.knob = 1.0;
  runMs(9000);
  press(120);
  runMs(1500);
  double before = sim::trueRpm();
  press(120);
  runMs(200);
  bool again = mode == Mode::Run;
  runMs(6000);
  check("START while it is slowing down: it runs on", again && mode == Mode::Run && sim::trueRpm() > 110.0 && fault == F_NONE,
        "pressed again at %.0f RPM: mode %s, back at %.0f RPM", before, modeName(mode), sim::trueRpm());
  press(120);
  runMs(500);
  press(2300);
  sl = runUntil([]() { return mode == Mode::Sleep || mode == Mode::Ready; }, 15000);
  check("START held while it is slowing down: it goes to sleep", mode == Mode::Sleep, "mode %s", modeName(mode));
  console("home");
  runMs(1000);
  press(2300);
  runMs(9000);
  check("START held while it finds its position: it goes to sleep", mode == Mode::Sleep && !W.sg.enabled, "mode %s", modeName(mode));
  return 0;
}

// 1.4.0: turning the knob sent the engine to sleep ("no interaction"): loop() compared a time taken at its
// start with a newer one from readKnob(), and 1 ms "in the future" counted as 49.7 days
static int sKnob() {
  W.knob = 0.5;
  boot(); toReady();
  int slept = 0;
  auto wakeUp = [&]() { runUntil([]() { return mode != Mode::Stopping; }, 15000); if (mode == Mode::Sleep) { slept++; press(120); runMs(3000); return true; } return false; };
  for (int i = 0; i < 8; i++) {
    turnKnob(i & 1 ? 0.8 : 0.2, 600);
    runMs(300);
    if (wakeUp()) { press(120); toReady(); }
  }
  check("ready: turning the knob before pressing START", slept == 0, "8 turns, went to sleep %d times", slept);
  slept = 0;
  press(120);
  runMs(4000);
  for (int i = 0; i < 8; i++) { turnKnob(i & 1 ? 1.0 : 0.2, 2000); runMs(1500); wakeUp(); }
  int big = slept; slept = 0;
  for (int i = 0; i < 20; i++) { turnKnob(W.knob > 0.6 ? 0.5 : W.knob + 0.05, 300); runMs(700); wakeUp(); }
  check("running: turning the knob changes the speed and nothing else", big == 0 && slept == 0 && mode == Mode::Run && fault == F_NONE,
        "8 big turns: went to sleep %d times; 20 small ones: %d times", big, slept);
  slept = 0;
  W.knob = 0.1;
  for (int i = 0; i < 12; i++) {
    if (mode == Mode::Ready || mode == Mode::Sleep) press(120);
    runMs(3000);
    press(120);
    runUntil([]() { return mode == Mode::Ready || mode == Mode::Sleep; }, 15000);
    if (mode == Mode::Sleep) slept++;
  }
  check("START to stop ends in ready, not asleep", slept == 0, "12 stops, asleep after %d", slept);
  return 0;
}

// 1.4.0: START held for 3 to 10 s while switching on. How it gets out of service mode again
static int sService(const std::string& how) {
  W.knob = 0.3;
  W.button = true;
  W.buttonUntilUs = 5000000ULL;
  boot();
  W.button = false; W.buttonUntilUs = 0;
  bool ok = runUntil([]() { return parked; }, 30000);
  check("START held 5 s at power-on: service mode, parks at cylinder 1 TDC", mode == Mode::Service && ok && fabs(tdcErrorDeg()) < 3.0, "mode %s, %.2f deg from TDC", modeName(mode), tdcErrorDeg());
  if (how == "short") {
    int on = 0, changes = 0; bool was = W.ring > 0.5;
    for (int i = 0; i < 8000; i++) { runMs(1); bool lit = W.ring > 0.5; on += lit; changes += lit != was; was = lit; }
    check("the ring does not say 'running' while it stands still", on < 6000 && changes >= 6 && changes <= 10, "lit %d %% of the time, %d changes in 8 s: evenly on and off", on / 80, changes);
    press(120);
    runMs(500);
    check("a press leaves service mode: ready", mode == Mode::Ready, "mode %s", modeName(mode));
    if (mode != Mode::Ready) return 0;
    int p = pressesToRun(2);
    check("the next press runs it", p == 1 && sim::trueRpm() > 0, "%d press(es), %.0f RPM forwards", p, sim::trueRpm());
  } else if (how == "long") {
    press(2500);
    runMs(3000);
    check("holding START never reverses the motor", !settings.dirInvert && W.nvs["dir"] == 0 && W.restarts == 0, "direction %s", settings.dirInvert ? "FLIPPED and saved" : "unchanged");
    check("... it goes to sleep, as the guide says", mode == Mode::Sleep, "mode %s", modeName(mode));
  } else {
    runMs(4 * 60000);
    check("forgotten in service mode: ready by itself after 2 minutes", mode == Mode::Ready, "mode %s", modeName(mode));
  }
  return 0;
}

// 1.4.0: START contact that never opens (jammed button, pinched lead)
static int sStuckStart(bool withPassword) {
  if (withPassword) W.nvsStr["pass"] = "engine-1234";
  W.button = true;
  bool up = boot(60);
  check("START stuck at power-on: does not wait for ever", up, "%s", up ? "goes on after 30 s" : "still waiting after 60 s, ring steady on (= 'running')");
  if (!up) return 0;
  check("... it is fault 6, WiFi stays off", mode == Mode::Fault && (int)fault == 6 && !W.wifiEverOn, "mode %s, fault %d after %.0f s", modeName(mode), (int)fault, W.us / 1e6);
  int n = countRingFlashes();
  check("ring flashes 6", n == 6, "ring flashed %d times", n);
  W.button = false;
  runMs(2000);
  check("letting go starts nothing", mode == Mode::Fault && !W.sg.enabled, "mode %s", modeName(mode));
  int p = pressesToRun(3);
  check("then START works again", p > 0 && p <= 2, "running after %d press(es)", p);
  return 0;
}

// 1.4.0: a fault must not leave anything behind that keeps START from working
static int sAfterFault() {
  W.knob = 0.4;
  boot(); toReady();
  // a press made while an engine that cannot find its magnet is still searching must not be remembered
  W.hallConnected = false;
  console("home");
  runMs(1500);
  press(120);
  runUntil([]() { return mode == Mode::Fault; }, 30000);
  W.hallConnected = true;
  runMs(3000);
  press(120);
  runUntil([]() { return mode == Mode::Ready || mode == Mode::Run; }, 30000);
  runMs(3000);
  check("START pressed in a failed homing: after clearing the fault it waits, it does not start by itself", mode == Mode::Ready, "mode %s", modeName(mode));
  // a press that is let go at the moment of the fault, or right after it
  int hang = 0, unseen = 0, tries = 0;
  for (int k = 0; k <= 24; k += 4) {
    if (pressesToRun(3) == 0) break;
    runMs(3000);
    W.button = true; runMs(100);
    W.drvOverTemp = true;                                  // the driver gets too hot: fault 4 at the next look
    runUntil([]() { return mode == Mode::Fault; }, 3000);
    runMs((uint32_t)k);
    W.button = false;
    W.drvOverTemp = false;
    runMs(1200);
    tries++;
    if (mode != Mode::Fault) unseen++;                     // the code was wiped before anyone could read it
    runMs(15000);
    if (mode == Mode::Homing && !stepper->isRunning()) hang++;
    runMs(1500);
  }
  check("START let go in the moment of a fault does not wipe the code", tries == 7 && unseen == 0, "%d tries, code gone at once in %d", tries, unseen);
  check("... and never leaves it 'finding its position' without turning", tries == 7 && hang == 0, "%d of %d hung: only the plug would help", hang, tries);
  // the driver stops answering for a while (loose data wire) with the engine standing still, then START
  if (mode == Mode::Fault) { press(120); toReady(); }
  W.driverPresent = false; runMs(4000); W.driverPresent = true; runMs(2000);
  int p = pressesToRun(3);
  check("driver gone for 4 s while ready, then back: START gets it running", p > 0 && p <= 2, "%d press(es), mode %s", p, modeName(mode));
  return 0;
}

// 1.4.0: a spark or a worn contact on the START line
static int sSpark() {
  W.knob = 0.3;
  boot(); toReady();
  runMs(500);
  int wrong = 0;
  auto sparks = [&]() { Mode m = mode; for (double ms : {0.1, 0.3, 1.0, 4.0, 10.0}) { W.sparkUntilUs = W.us + (uint64_t)(ms * 1000.0); runMs(300); wrong += mode != m; if (mode != m) return; } };
  sparks();
  check("sparks of 0.1 to 10 ms on the START wire while ready: nothing happens", wrong == 0 && mode == Mode::Ready, "mode %s", modeName(mode));
  if (mode != Mode::Ready) return 0;
  press(120); runMs(4000);
  sparks();
  check("... while running", wrong == 0 && mode == Mode::Run, "mode %s", modeName(mode));
  press(2300); runUntil([]() { return mode == Mode::Sleep; }, 15000);
  sparks();
  check("... while asleep", wrong == 0 && mode == Mode::Sleep, "mode %s", modeName(mode));
  // a worn button: the contact chatters for 80 ms at both ends of one press
  int bad = 0;
  uint32_t seed = 7;
  for (int k = 0; k < 6; k++) {
    Mode before = mode;
    for (int e = 0; e < 2; e++) {
      bool c = e == 0;
      for (int t = 0; t < 80;) { seed = seed * 1103515245u + 12345u; int d = 2 + (int)((seed >> 16) % 12); W.button = c; c = !c; runMs((uint32_t)d); t += d; }
      W.button = e == 0; runMs(e == 0 ? 150 : 100);
    }
    bool on = before == Mode::Ready || before == Mode::Sleep;
    if (on ? mode != Mode::Run : mode != Mode::Stopping && mode != Mode::Ready) bad++;
    runMs(9000);
    if (on ? mode != Mode::Run : mode != Mode::Ready) bad++;
  }
  check("worn button, 80 ms of chatter: one press counts once", bad == 0, "6 presses, %d went wrong", bad);
  return 0;
}

// 1.4.0: someone turns the crank by hand while the engine is ready
static int sHandTurn() {
  W.knob = 0.4;
  boot(); toReady();
  int faults = 0; double worst = 0;
  for (double deg : {10.0, -45.0, 90.0, -170.0, 180.0, -20.0}) {
    if (pressesToRun(3) == 0) { faults++; break; }
    runMs(6000);
    press(120);
    runUntil([]() { return mode == Mode::Ready; }, 15000);
    runMs(3000);
    W.handRpm = deg > 0 ? 30.0 : -30.0; W.handOn = true;
    runMs((uint32_t)(fabs(deg) / 180.0 * 1000.0));
    W.handOn = false; W.wM = 0;
    runMs(1000);
    press(120);
    runMs(9000);
    if (fault != F_NONE) { faults++; worst = deg; runMs(2000); }
    else { press(120); runUntil([]() { return mode == Mode::Ready; }, 15000); }
  }
  check("crank turned by hand while ready (10 to 180 degrees, both ways): the next START just runs", faults == 0, "6 times, %d false faults%s", faults, faults ? "" : ", no code");
  if (faults) note("worst", "turned by %.0f degrees", worst);
  // ... and a crank that is stuck right after it was parked
  console("home");
  runMs(2000);
  runUntil([]() { return parking; }, 30000);
  jamAhead(20.0);
  runUntil([]() { return mode == Mode::Ready || mode == Mode::Fault; }, 30000);
  runMs(5000);
  check("crank jams while it parks: the motor does not keep pushing against it", !W.sg.enabled, "mode %s, motor %s 5 s later", modeName(mode), W.sg.enabled ? "still pushing" : "off");
  return 0;
}

// 1.4.0: the crank stalls just where the magnet meets the sensor and rattles there. Every rattle is a magnet
// pass for the sensor, it comes again within 8 degrees of steps, and so it looked like a crank in perfect time
static int sRattle() {
  W.knob = 0.1;
  boot(); toReady();
  press(2300);
  runUntil([]() { return mode == Mode::Sleep; }, 15000);
  const double edge = 74.6;                                // between the angles where the sensor lets go and where it switches on
  W.jamTh = W.thM + degTo(edge) * CRANK;
  press(120);
  runUntil([]() { return W.thM >= W.jamTh; }, 9000);
  W.rattleDeg = 3.0;
  unsigned long p0 = magnetPasses;
  double s = secondsUntilOff(30000);
  W.rattleDeg = 0;
  check("stalled crank rattles the magnet in and out of the sensor's range: noticed", s < 4.0 && mode == Mode::Fault, "%s, %lu 'passes' counted meanwhile",
        s < 900 ? "motor off in time" : "still pushing after 30 s, ring says running", (unsigned long)magnetPasses - p0);
  if (mode != Mode::Fault) return 0;
  // something springy (a finger, a cable) stops it near the sensor, right after START
  double worst = 0; int missed = 0, n = 0;
  for (double at = 72.0; at <= 78.01; at += 1.0) {
    runMs(2500);
    if (pressesToRun(3) == 0) break;
    runMs(5000);
    press(120);
    runUntil([]() { return mode == Mode::Ready; }, 15000);
    runMs(2500);
    W.jamSpring = 0.6; W.jamTh = W.thM + degTo(at) * CRANK; W.jam = true;
    press(120);
    s = secondsUntilOff(25000);
    if (s > 900) { missed++; press(120); } else worst = std::max(worst, s);
    n++;
    W.jam = false; W.jamSpring = 0;
  }
  check("something springy stops it near the sensor: motor off within 7 s", n == 7 && missed == 0 && worst < 7.0,
        "%d places tried: %d never noticed, worst of the others %.1f s after START", n, missed, worst);
  return 0;
}

// 1.4.0: a worn or loose knob: its readings jump about, which counted as "someone is here" day and night
static int sBadKnob() {
  W.knobNoise = 0.05;
  boot(); toReady();
  press(120);
  W.passNs = 1000000;
  runMs(60000);
  check("the speed wanders with the knob (nothing the firmware can do about that)", mode == Mode::Run || mode == Mode::Idle, "mode %s", modeName(mode));
  for (int i = 0; i < 29; i++) { W.msBase += 4UL * 60000UL; runMs(2000); }      // the next 1 h 56 min in jumps of 4 minutes
  check("1 h 57 min after the last press of START: still running", mode == Mode::Run || mode == Mode::Idle, "mode %s", modeName(mode));
  runMs(5 * 60000);
  check("2 hours after the last press of START: asleep, whatever the knob does", mode == Mode::Sleep && !W.sg.enabled, "mode %s", modeName(mode));
  return 0;
}

// 1.4.0: the settings memory is old and full: saving stops both processor cores for 45 ms, the step pulses run dry
static int sOldFlash() {
  W.eraseMs = 45;
  W.knob = 1.0;
  boot(); toReady();
  press(120);
  for (int i = 0; i < 12 && mode == Mode::Run; i++) { runMs(59000); turnKnob(i & 1 ? 1.0 : 0.8, 1000); }     // someone plays with the knob, so it stays fast
  check("12 minutes at 107 to 120 RPM: saving the running hours does not make it stumble", mode == Mode::Run && fault == F_NONE && stepsToCrankDeg(worstSyncError) < 1.0 && W.eraseMaxRpm < 45.0,
        "mode %s, fault %d, worst timing error %.1f deg; flash cleared at up to %.0f RPM", modeName(mode), (int)fault, stepsToCrankDeg(worstSyncError), W.eraseMaxRpm);
  if (mode != Mode::Run) return 0;
  runMs(11 * 60000);                                       // left alone: idles after 5 minutes
  check("the hours are saved while it idles", W.nvs["runmin"] >= 15 && fault == F_NONE, "%ld minutes saved, fault %d", W.nvs["runmin"], (int)fault);
  press(120);
  runUntil([]() { return mode == Mode::Ready; }, 15000);
  runMs(1000);
  check("... and after the stop", W.nvs["runmin"] >= 22, "%ld minutes saved", W.nvs["runmin"]);
  return 0;
}

// 1.4.0: auto-sleep switched off and nobody there for 50 days: millis() starts again at 0 after 49.7 days
static int sFiftyDays() {
  W.knob = 1.0;
  boot(); toReady();
  console("autosleep 0");
  press(120);
  W.passNs = 1000000;
  runMs(7 * 60000);
  check("idles after 5 minutes untouched", mode == Mode::Idle, "mode %s at %.0f RPM", modeName(mode), currentRpm());
  W.msBase += 0xFFFFFFFFu - 9u * 60000u;                    // 49.7 days later, just before the clock has gone round once
  double top = 0;
  for (int i = 0; i < 480; i++) { runMs(1000); top = std::max(top, sim::trueRpm()); }
  check("does not speed up by itself after 49.7 days", top < 25.0 && mode == Mode::Idle, "fastest %.0f RPM in the 8 minutes around it, mode %s", top, modeName(mode));
  return 0;
}

static int sReversed() {
  W.dirSign = -1;                                          // one motor coil plugged in the other way round
  boot(); toReady();
  console("home");
  runUntil([]() { return mode == Mode::Ready || mode == Mode::Fault; }, 40000);
  note("reversed motor", "mode %s, fault %d; it parks %.0f crank degrees from the real TDC (%s)", modeName(mode), (int)fault, tdcErrorDeg(),
       fabs(tdcErrorDeg()) < 3 ? "by luck right" : "the firmware cannot know: check the direction once at first power-up");
  return 0;
}

// how much friction the engine tolerates before the motor loses steps
static int sMargin(double ma, double rpm) {
  stepEngine.init();
  stepper = stepEngine.stepperConnectToPin(PIN_STEP);
  stepper->setDirectionPin(PIN_DIR, true);
  stepper->setEnablePin(PIN_EN, true);
  stepper->setAcceleration((int32_t)rpmToStepHz(geo::ACCEL_RPM_S));
  stepper->setLinearAcceleration(geo::STEPS_PER_REV / 10);
  stepper->attachToPulseCounter(STEP_PCNT_UNIT, -(int16_t)geo::STEPS_PER_CYCLE, (int16_t)geo::STEPS_PER_CYCLE);
  W.hallConnected = false;
  sim::advanceUs(20000);
  configureDriver();
  driver.rms_current((uint16_t)ma, geo::MOTOR_HOLD_FRACTION);
  double lo = 0.0, hi = 0.8;
  for (int it = 0; it < 9; it++) {
    W.dragNm = 0.5 * (lo + hi);
    stepper->enableOutputs();
    stepper->setSpeedInMilliHz((uint32_t)(rpmToStepHz((float)rpm) * 1000.0f));
    stepper->runForward();
    sim::advanceUs((uint64_t)((rpm / 15.0 + 8.0) * 1e6));
    bool held = fabs(W.slipSteps) < 64 && fabs(sim::trueRpm() - rpm) < 2.0;
    if (held) lo = W.dragNm; else hi = W.dragNm;
    stepper->forceStopAndNewPosition(0);
    stepper->disableOutputs();
    sim::advanceUs(300000);
    W.wM = 0; W.thM = W.sg.pos * sim::STEP_RAD;            // back in step for the next try
  }
  printf("MARGIN|%.0f|%.0f|%.3f\n", ma, rpm, lo);
  return 0;
}

static int sBurnIn(double hours) {
  W.knob = 0.3;
  boot(); toReady();
  char b[40]; snprintf(b, sizeof b, "burnin %.2f", hours);
  console(b);
  W.passNs = 1000000;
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

// 1.4.0: a burn-in must not pass without having been done, nor with an engine that slips
static int sBurnInHonest() {
  W.knob = 0.3;
  boot(); toReady();
  int early = 0;
  for (int i = 0; i < 25; i++) {
    size_t from = W.serialOut.size();
    W.serialIn += "status\nburnin 1\n";                    // two commands sent together, as a script or a paste does
    runMs(400);
    if (W.serialOut.find("PASSED", from) != std::string::npos) { early++; press(120); runMs(300); }
    console("stop");
    runUntil([]() { return mode == Mode::Ready || mode == Mode::Fault; }, 15000);
    if (mode == Mode::Fault) { press(120); toReady(); }
  }
  check("`burnin` never says PASSED the moment it is started", early == 0, "25 starts, passed at once %d times", early);
  burnInDone = false;
  console("burnin 0.1");
  int slips = 0; double last = sim::crankDeg();
  for (int i = 0; i < 400000 && !burnInDone; i++) {        // the motor slips once, three times in 6 minutes
    runMs(1);
    if (i == 60000 || i == 150000 || i == 240000) { W.thM -= 4 * 1.8 * sim::TWO_PI_ / 360.0; slips++; }
  }
  check("an engine that slipped now and then during the burn-in does not pass", burnInDone && !burnInPassed, "%d slips of 2.4 degrees: %s, worst timing error %.2f deg", slips, burnInPassed ? "PASSED" : "FAILED", stepsToCrankDeg(worstSyncError));
  int n = countRingFlashes();
  check("... the ring shows code 2 for it", n == 2, "ring flashed %d times", n);
  press(120); runMs(500);
  if (mode == Mode::Fault) { press(120); toReady(); }
  console("burnin 0.1");
  slips = 0;
  for (int i = 0; i < 400000 && !burnInDone; i++) {        // and one that slips on every turn
    runMs(1);
    if (sim::crankDeg() - last >= 360.0) { last = sim::crankDeg(); W.thM -= 4 * 1.8 * sim::TWO_PI_ / 360.0; slips++; }
  }
  check("an engine that slips on every turn fails at once", burnInDone && !burnInPassed && slips < 12, "%s after %d slips", burnInPassed ? "PASSED" : "FAILED", slips);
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
  boot(); toReady();
  console("run 40");
  runMs(9000);
  check("run 40: holds 40 RPM with the knob at half (was overwritten by the knob)", mode == Mode::Run && fabs(currentRpm() - 40.0) < 1.0,
        "running at %.1f RPM, knob asks for %.0f", currentRpm(), knobRawRpm);
  W.knob = 0.8;
  runMs(9000);
  check("turning the knob takes over again", consoleRpm < 0 && currentRpm() > 90.0, "now %.1f RPM", currentRpm());
  // 1.4.0: `home` typed at speed: the crank cannot stop within the 1.5 turns of the parking move, the library
  // turned it round, and that looked like a jam
  for (const char* c : {"home", "wake", "clear"}) console(c);
  runMs(15000);
  check("home, wake or clear typed at 100 RPM: refused, it runs on", mode == Mode::Run && fault == F_NONE && sim::trueRpm() > 90.0, "mode %s, fault %d, %.0f RPM", modeName(mode), (int)fault, sim::trueRpm());
  if (mode == Mode::Fault) { runMs(2000); console("clear"); toReady(); press(120); runMs(9000); }
  else if (mode == Mode::Ready) { press(120); runMs(9000); }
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
  check("trim typed while ready: parks again by itself", mode == Mode::Homing, "mode %s", modeName(mode));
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
  if (with12v) toReady();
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
static std::string firmwareFile(size_t n, bool good, bool ours = true) {
  std::string f(n, 'x');
  f[0] = (char)0xE9;                                         // ESP32 image magic byte
  const std::string mark = "V8-display-engine-firmware";     // 1.4.0: the text every firmware of this engine carries
  if (ours) f.replace(1436 * 100 - 9, mark.size(), mark);    // across the border of two pieces of the upload
  if (good) f.replace(n - 7, 7, "GOODIMG");                  // stands in for a correct check sum
  return f;
}
static void http(bool post, const char* uri, const char* user, const char* pass, const std::string& body = "", int breakOff = 0) {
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
  boot(); toReady();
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
  check("WiFi is off in normal use", !W.wifiEverOn && W.wifiMode == 0, "radio never switched on through a run and a stop");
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
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, true), 1);
  check("an upload that breaks off half way changes nothing", !W.updSlotSwitched && W.restarts == 0 && mode == Mode::Update, "still the old firmware, still in update mode");
  // 1.4.0: PlatformIO calls every project's file firmware.bin
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, true, false));
  runMs(1500);
  check("a good firmware of some other ESP32 project is refused", W.httpLastBody.find("FAILED") != std::string::npos && !W.updSlotSwitched && W.restarts == 0, "%s",
        W.updSlotSwitched ? "ACCEPTED: this engine would now run the other project's program" : "page says FAILED, the old firmware stays");
  if (W.restarts) return 0;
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

static int sUpdateTrial(const std::string& how) {
  // first start of a freshly uploaded firmware: it must run 15 s before it keeps itself
  const bool usbOnly = how == "usb";
  W.otaState = 1;
  if (usbOnly) W.adapterV = 0;
  if (how == "running") {                                    // START pressed right away, knob at maximum
    // 1.4.0: keeping itself writes to the flash, and that stops the step pulses for 45 ms
    W.eraseMs = 45; W.knob = 1.0;
    boot(); if (mode == Mode::Homing) runMs(1500);
    press(120);
    runMs(30000);
    check("new firmware, engine already at speed after 15 s: no stumble", mode == Mode::Run && fault == F_NONE && W.eraseMaxRpm < 45.0,
          "mode %s, fault %d, flash written at up to %.0f RPM", modeName(mode), (int)fault, W.eraseMaxRpm);
    if (mode == Mode::Run) { press(120); runUntil([]() { return mode == Mode::Ready; }, 20000); runMs(500); }
    check("it keeps itself as soon as the engine has stopped", W.otaConfirmed, "%s", W.otaConfirmed ? "confirmed" : "still on trial");
    return 0;
  }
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
    bool ok = toReady();
    check("START held 10 s with no update password: a normal start, WiFi stays off", ok && !W.wifiEverOn, "mode %s, WiFi %s", modeName(mode), W.wifiEverOn ? "ON" : "off");
  }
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
    W.passNs = 1000000;
    runMs(10UL * 60UL * 1000UL + 2000UL);
    check("10 quiet minutes: WiFi off, restart", W.restarts == 1 && W.wifiMode == 0, "restarts %d, WiFi %s", W.restarts, W.wifiMode ? "ON" : "off");
  }
  return 0;
}

// 1.4.0: things on the network that keep asking for the page, without the password
static int sUpdateAskers() {
  W.nvsStr["pass"] = "engine-1234";
  boot(); toReady();
  console("update");
  W.passNs = 1000000;
  int min = 0;
  for (; min < 60 && W.restarts == 0; min++) { runMs(60000); if (min % 4 == 3) { http(false, "/", "", ""); http(true, "/update", "v8", "guess", firmwareFile(300000, false)); } }
  check("requests without the password do not keep WiFi on", W.restarts == 1 && W.wifiMode == 0 && min <= 11, "%s after %d minutes", W.restarts ? "WiFi off, restarted" : "WiFi still ON", min);
  return 0;
}

static int sUpdateStall() {
  // the phone walks out of range in the middle of an upload and never closes the connection
  W.nvsStr["pass"] = "engine-1234";
  boot(); toReady();
  console("update");
  double t0 = W.us / 1e6;
  http(true, "/update", "v8", "engine-1234", firmwareFile(900000, true), 2);
  runMs(12000);
  check("upload goes silent half way: the watchdog restarts the engine, the old firmware stays", W.restarts == 1 && W.restartWhy == "watchdog" && !W.updSlotSwitched && W.wifiMode == 0,
        "%s %.0f s after the upload began: WiFi off, nothing changed", W.restarts ? "restarted" : "NOT restarted", (W.restarts ? W.restartUs : W.us) / 1e6 - t0);
  return 0;
}

int main(int argc, char** argv) {
  Serial.console = true;
  std::string s = argc > 1 ? argv[1] : "normal", a = argc > 2 ? argv[2] : "";
  SC = s;
  if (argc > 2) SC += " " + a;
  int r = 0;
  if (s == "normal") r = sNormal();
  else if (s == "autosleep") r = sAutoSleep();
  else if (s == "jam") r = sJam(argc > 2 ? atof(argv[2]) : 0.5);
  else if (s == "jamtimes") r = sJamTimes();
  else if (s == "no12v") r = sNo12v();
  else if (s == "nodriver") r = sNoDriver();
  else if (s == "nohall") r = sNoHall();
  else if (s == "dip") r = sDip();
  else if (s == "slip") r = sSlip(argc > 2 ? atoi(argv[2]) : 4);
  else if (s == "slipping") r = sSlipping(a == "belt");
  else if (s == "current") r = sCurrent();
  else if (s == "lostwrite") r = sLostWrite();
  else if (s == "buttons") r = sButtons();
  else if (s == "knob") r = sKnob();
  else if (s == "service") r = sService(a);
  else if (s == "stuckstart") r = sStuckStart(a == "pass");
  else if (s == "afterfault") r = sAfterFault();
  else if (s == "spark") r = sSpark();
  else if (s == "handturn") r = sHandTurn();
  else if (s == "hallnoise") r = sHallNoise();
  else if (s == "rattle") r = sRattle();
  else if (s == "badknob") r = sBadKnob();
  else if (s == "oldflash") r = sOldFlash();
  else if (s == "fiftydays") r = sFiftyDays();
  else if (s == "console2") r = sConsole2();
  else if (s == "inputs") r = sInputs(a == "12v");
  else if (s == "reversed") r = sReversed();
  else if (s == "margin") r = sMargin(atof(argv[2]), atof(argv[3]));
  else if (s == "burnin") r = sBurnIn(argc > 2 ? atof(argv[2]) : 2.0);
  else if (s == "burnhonest") r = sBurnInHonest();
  else if (s == "hall") r = sHallScan();
  else if (s == "update") r = sUpdate();
  else if (s == "updtrial") r = sUpdateTrial(a);
  else if (s == "updbutton") r = sUpdateButton(a != "nopass");
  else if (s == "updjoin") r = sUpdateJoin(a != "absent");
  else if (s == "updaskers") r = sUpdateAskers();
  else if (s == "updstall") r = sUpdateStall();
  else { fprintf(stderr, "unknown scenario %s\n", s.c_str()); return 2; }
  if (s != "margin" && s != "hall" && s.rfind("upd", 0) != 0)
    check("WiFi stayed off", !W.wifiEverOn && W.wifiMode == 0, "the radio was never switched on in this scenario");
  if (getenv("SIM_SERIAL")) printf("---- serial console ----\n%s", W.serialOut.c_str());
  return r ? r : (nFail ? 1 : 0);
}
