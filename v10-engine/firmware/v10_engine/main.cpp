// =============================================================================
// Display engine - controller firmware (V8; cylinder count and timing come from engine_geometry.h)
//
// Board:   ESP32-DevKitC-32E (ESP32-WROOM-32E)
// Driver:  TMC2209 (UART, StealthChop) -> NEMA17 -> GT2 3:1 -> crankshaft
// Sensors: DRV5033 hall switch under the rear crank web (one magnet, passing
//          at a known crank angle - see engine_geometry.h), 10k speed knob,
//          START button with ring LED
// LEDs:    none on the V8 (D77). The cylinder-strip code is kept behind
//          HAS_LED_STRIPS (config.h) and does nothing while that is false.
//
// How the firmware knows the crank angle
//   The ESP32's pulse-counter hardware counts every STEP pulse the driver gets
//   and wraps at one 4-stroke cycle (2 crank revolutions). That count IS the
//   crank angle. The hall magnet re-checks it once per revolution: a small
//   difference is corrected silently, a big one or many small ones mean the motor
//   lost steps (stall / belt skip) and raise a fault. Magnet more than 15 degrees
//   overdue = jammed or stalled.
//
// Why an ESP32 and not an Arduino Nano: a Nano has to switch interrupts off
// for ~0.9 ms every time it updates 30 WS2812B LEDs, which drops step pulses
// at the 19.2 kHz step rate needed for 120 RPM (audible jerk, LEDs drift out
// of time). The ESP32 makes both the step pulses (MCPWM) and the LED data
// (RMT) in hardware, counts the steps in hardware (PCNT) and has two cores.
//
// Operating modes
//   power on      -> READY. The crank never moves by itself after a power cut (1.4.0)
//   READY         -> stands still, motor off, START ring breathes
//                    START short press: run at the knob speed (soft start); the position
//                    is found at the first magnet pass, within one turn
//   RUN           -> knob sets 20-120 RPM; knob at the bottom = idle
//                    no interaction for 5 min -> IDLE (20 RPM, dimmer flames)
//                    no interaction for 15 min, or 2 h after the last START press -> soft stop -> SLEEP
//                    START short press -> soft stop -> READY (press again while it slows down: runs on)
//                    START long press (2 s) -> soft stop -> SLEEP
//   SLEEP         -> motor off, LEDs off, START ring breathes dimly; START wakes it
//   HOMING        -> after a fault, in service mode and with the command `home`: turns slowly,
//                    finds the magnet, parks cylinder 1 at TDC
//   FAULT         -> motor off, the START ring flashes a code (below); START clears the
//                    fault and re-homes
//   SERVICE       -> hold START 3 to 10 s while switching on: homing + park at cylinder 1
//                    TDC for inspection. START, or 2 minutes, leave it
//   BURN-IN       -> hold START while switching on with the knob at maximum,
//                    or type "burnin 48" on the USB serial console
//   UPDATE        -> hold START for 10 s while switching on, or type "update": motor off,
//                    WiFi on, a new firmware can be uploaded from a browser (wifi_update.h).
//                    START, "exit" or 10 quiet minutes leave it. WiFi is off in every other mode.
//
// Fault codes (number of START-ring flashes, then a pause)
//   1  no magnet after a start: the crank did not come round (jam, belt off), or the
//      hall sensor, its magnet or its wiring
//   2  lost steps: magnet more than 8 deg away from where it should be, or slipping
//      a little on turn after turn
//   3  no rotation: the magnet stopped coming round while running (jam / belt)
//   4  stepper driver not responding or reporting an error (heat, short)
//   5  supply problem: driver saw undervoltage or a reset
//   6  START button stuck: held down since power-on
//
// Serial console: 115200 baud, type "help".
// =============================================================================
#include <Arduino.h>
#include <Preferences.h>
#include <FastAccelStepper.h>
#include <TMCStepper.h>
#include <Adafruit_NeoPixel.h>
#include <esp_task_wdt.h>

#include "config.h"
#include "engine_geometry.h"
#include "engine_logic.h"
#include "wifi_update.h"

using namespace v10;

// -----------------------------------------------------------------------------
// objects
// -----------------------------------------------------------------------------
FastAccelStepperEngine stepEngine;
FastAccelStepper* stepper = nullptr;
TMC2209Stepper driver(&Serial2, TMC_RSENSE, TMC_ADDRESS);
Adafruit_NeoPixel stripA(geo::LEDS_PER_STRIP, PIN_LED_A, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel stripB(geo::LEDS_PER_STRIP, PIN_LED_B, NEO_GRB + NEO_KHZ800);
Preferences prefs;

enum class Mode : uint8_t { Homing, Ready, Run, Idle, Stopping, Sleep, Fault, Service, BurnIn, Update };
enum Fault : uint8_t { F_NONE = 0, F_HALL = 1, F_SYNC = 2, F_STALL = 3, F_DRIVER = 4, F_POWER = 5, F_BUTTON = 6 };

const char* modeName(Mode m) {
  switch (m) {
    case Mode::Homing: return "HOMING";
    case Mode::Ready: return "READY";
    case Mode::Run: return "RUN";
    case Mode::Idle: return "IDLE";
    case Mode::Stopping: return "STOPPING";
    case Mode::Sleep: return "SLEEP";
    case Mode::Fault: return "FAULT";
    case Mode::Service: return "SERVICE";
    case Mode::BurnIn: return "BURN-IN";
    case Mode::Update: return "UPDATE";
  }
  return "?";
}

// -----------------------------------------------------------------------------
// persistent settings (NVS)
// -----------------------------------------------------------------------------
struct Settings {
  bool dirInvert = false;          // flips the motor direction (service mode / "dir")
  int16_t trimSteps = 0;           // hall timing trim ("trim <deg>")
  uint16_t autoSleepMin = geo::AUTO_SLEEP_MIN;   // 0 = never sleep
  uint32_t runMinutes = 0;         // service-hour counter
  uint32_t faults = 0;             // lifetime fault count
  uint16_t runMa = geo::MOTOR_RUN_MA;   // motor run current, mA RMS ("current <mA>")
} settings;

void loadSettings() {
  prefs.begin("v10", true);
  settings.dirInvert = prefs.getBool("dir", false);
  settings.trimSteps = prefs.getShort("trim", 0);
  settings.autoSleepMin = prefs.getUShort("sleep", geo::AUTO_SLEEP_MIN);
  settings.runMinutes = prefs.getULong("runmin", 0);
  settings.faults = prefs.getULong("faults", 0);
  settings.runMa = prefs.getUShort("runma", geo::MOTOR_RUN_MA);
  if (settings.runMa < MOTOR_MIN_MA) settings.runMa = MOTOR_MIN_MA;      // saved by 1.3.0 or older, which took 200 and up
  if (settings.runMa > MOTOR_MAX_MA) settings.runMa = geo::MOTOR_RUN_MA;
  prefs.end();
}

void saveSettings() {
  prefs.begin("v10", false);
  prefs.putBool("dir", settings.dirInvert);
  prefs.putShort("trim", settings.trimSteps);
  prefs.putUShort("sleep", settings.autoSleepMin);
  prefs.putULong("runmin", settings.runMinutes);
  prefs.putULong("faults", settings.faults);
  prefs.putUShort("runma", settings.runMa);
  prefs.end();
}

// -----------------------------------------------------------------------------
// state
// -----------------------------------------------------------------------------
Mode mode = Mode::Homing;
Mode afterStop = Mode::Ready;      // where STOPPING ends up
Fault fault = F_NONE;
bool parkAfterHoming = true;       // homing parks at cylinder 1 TDC (not for a burn-in)
bool parking = false;
bool parked = false;               // standing at cylinder 1 TDC after homing
bool startAfterHoming = false;     // START pressed while homing: run as soon as parked
uint32_t stoodSinceMs = 0;         // ready, or parked in service mode, since

bool synced = false;               // crank phase known?
uint32_t tdc = 0;                  // cycle-counter value at cylinder 1 firing TDC
uint32_t lastCount = 0;            // cycle counter at the last loop
uint32_t stepsSinceMagnet = 0;     // steps run since the last good magnet pass (or since the start)
bool hallSeen = false;             // any edge of the hall sensor since the start
SlipWatch slips;                   // small corrections that come again and again
uint32_t magnetPasses = 0;
int32_t worstSyncError = 0;        // steps, since boot / burn-in start

float knobRpm = geo::RPM_IDLE;     // filtered knob reading
float knobFilt = 0.0f;
bool knobAtIdle = true;
float lastInteractionRpm = -100.0f;
uint32_t lastInteractionMs = 0;
uint32_t lastStartMs = 0;          // last start by a person (START or a typed `run`)
float targetRpm = 0.0f;

bool btnRaw = false;               // START: level at the last look
bool btnDown = false;              // ... and as it counts (stood still for BUTTON_DEBOUNCE_MS)
bool btnLongFired = false;         // this press has done its work, letting go does nothing more
uint32_t btnChangeMs = 0;
uint32_t btnDownMs = 0;

bool bootDone = false;             // setup() finished
uint32_t loopSinceMs = 0;          // when loop() first ran (a new firmware's trial is timed from here)
uint32_t runAccumMs = 0;           // running time not yet added to settings.runMinutes
uint32_t lastNvsSaveMs = 0;

// burn-in
uint32_t burnInStartMs = 0;
uint32_t burnInDurationMs = 0;
uint32_t burnInLastLogMs = 0;
bool burnInPassed = false;
bool burnInDone = false;

// -----------------------------------------------------------------------------
// hall sensor interrupt: stamp every edge with the hardware step count
// -----------------------------------------------------------------------------
struct HallEdge {
  int16_t count;
  uint8_t level;
  uint32_t us;
};
volatile HallEdge hallBuf[16];
volatile uint8_t hallHead = 0;
uint8_t hallTail = 0;
bool magnetOn = false;
uint32_t magnetOnCount = 0;
uint32_t magnetOnUs = 0;
bool pendingOff = false;           // magnet-left edge waiting to be confirmed
uint32_t pendingOffCount = 0;
constexpr uint32_t HALL_GLITCH_STEPS = geo::STEPS_PER_REV / 360;   // 1 crank degree
constexpr uint32_t HALL_NOISE_US = 1000;   // the magnet takes 10 ms or more to pass, even at 120 RPM

void ARDUINO_ISR_ATTR onHallEdge() {
  int16_t c = stepper ? stepper->readPulseCounter() : 0;
  uint8_t h = hallHead;
  hallBuf[h].count = c;
  hallBuf[h].level = (uint8_t)digitalRead(PIN_HALL);
  hallBuf[h].us = micros();
  hallHead = (uint8_t)((h + 1) & 15);
}

uint32_t cycleCount() { return wrapCycle(stepper->readPulseCounter()); }

// -----------------------------------------------------------------------------
// START button ring LED (PWM)
// -----------------------------------------------------------------------------
constexpr uint8_t RING_LEDC_CH = 0;
void ringInit() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_BUTTON_LED, 1000, 10);
#else
  ledcSetup(RING_LEDC_CH, 1000, 10);
  ledcAttachPin(PIN_BUTTON_LED, RING_LEDC_CH);
#endif
}
void ringWrite(float level) {   // 0..1
  if (level < 0) level = 0;
  if (level > 1) level = 1;
  uint32_t duty = (uint32_t)(level * level * 1023.0f);   // perceptual
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_BUTTON_LED, duty);
#else
  ledcWrite(RING_LEDC_CH, duty);
#endif
}
float breathe(uint32_t now, float periodS, float lo, float hi) {
  float t = (now % (uint32_t)(periodS * 1000.0f)) / (periodS * 1000.0f);
  return lo + (hi - lo) * 0.5f * (1.0f - cosf(2.0f * PI * t));
}

// -----------------------------------------------------------------------------
// motor
// -----------------------------------------------------------------------------
uint8_t driverReadFails = 0;
bool driverConfigured = false;
bool motorOn = false;              // driver outputs enabled

// 1.4.0: does the driver still have our settings? After a short dip of its supply (the ESP32 rides that out),
// or with one message lost on the wire, it runs on its power-on values and its trimmer screw: twice the speed
// and about twice the strength.
bool driverHolds() {
  return (driver.GSTAT() & 1) == 0 && driver.microsteps() == geo::MICROSTEPS && driver.mstep_reg_select() &&
         !driver.I_scale_analog() && abs((int)driver.rms_current() - (int)settings.runMa) < 50;
}

bool configureDriver() {
  // the TMC2209 needs its 12 V supply before it answers on the UART
  for (int attempt = 0; attempt < 6; attempt++) {
    driver.begin();
    if (driver.test_connection() == 0) {
      driver.GSTAT(0b111);              // clear reset / error flags
      driver.toff(4);
      driver.blank_time(24);
      driver.I_scale_analog(false);     // current from the UART setting, not VREF
      driver.internal_Rsense(false);
      driver.mstep_reg_select(true);
      driver.microsteps(geo::MICROSTEPS);
      driver.intpol(true);              // 256-step interpolation: silky smooth
      driver.rms_current(settings.runMa, geo::MOTOR_HOLD_FRACTION);
      driver.iholddelay(8);
      driver.TPOWERDOWN(20);
      driver.en_spreadCycle(false);     // StealthChop: silent
      // 1.4.0: in this mode the driver sets a voltage, and only a slow regulator turns it into the set current.
      // When the crank stops dead at speed the current jumps to 2 or 3 times the setting; at the default step
      // (1) that lasts about half a second, at 8 less than a tenth.
      driver.pwm_reg(8);
      driver.pwm_autoscale(true);
      driver.pwm_autograd(true);
      driver.TPWMTHRS(0);               // stay in StealthChop at every speed
      driver.TCOOLTHRS(0);
      driver.SGTHRS(0);
      driverReadFails = 0;
      driverConfigured = driverHolds();
      if (driverConfigured) return true;
    }
    delay(150);
  }
  driverConfigured = false;
  return false;
}

// before every start
bool driverReady() {
  if (driverConfigured && !driverHolds()) driverConfigured = false;
  return driverConfigured || configureDriver();
}

void motorSetRpm(float rpm) {
  targetRpm = rpm;
  uint32_t mhz = (uint32_t)(rpmToStepHz(rpm) * 1000.0f);
  stepper->setSpeedInMilliHz(mhz);
  // 1.4.0: always runForward(), which also takes over a new speed while turning and turns a soft stop back into
  // a run. Before, it was only called if nothing was running, and for 20 ms after a fault something still was.
  stepper->runForward();
}

void motorEnable(bool on) {
  motorOn = on;
  if (on) {
    stepper->enableOutputs();
  } else {
    stepper->disableOutputs();
  }
}

float currentRpm() {
  int32_t mhz = stepper->getCurrentSpeedInMilliHz();
  return stepHzToRpm(fabsf((float)mhz) / 1000.0f);
}

// -----------------------------------------------------------------------------
// LEDs
// -----------------------------------------------------------------------------
void ledsOff() {
  if (!HAS_LED_STRIPS) return;
  stripA.clear();
  stripB.clear();
  stripA.show();
  stripB.show();
}

void setCylinderPixels(Adafruit_NeoPixel& s, const uint8_t* cyl, const uint8_t* pos, uint32_t phase, float brightness) {
  for (int k = 0; k < geo::LEDS_PER_STRIP; k++) {
    float lv = ledLevel(phase, cyl[k], pos[k]);
    Rgb c = flashColour(lv, brightness);
    s.setPixelColor(k, c.r, c.g, c.b);
  }
}

void renderFiring(float brightness) {
  if (!HAS_LED_STRIPS) return;
  float b = brightness * geo::LED_MAX_BRIGHTNESS / 255.0f;
  uint32_t phase = cycleAhead(tdc, cycleCount());
  setCylinderPixels(stripA, geo::LED_CYL_A, geo::LED_POS_A, phase, b);
  setCylinderPixels(stripB, geo::LED_CYL_B, geo::LED_POS_B, phase, b);
  stripA.show();
  stripB.show();
}

void renderAll(uint8_t r, uint8_t g, uint8_t b) {
  if (!HAS_LED_STRIPS) return;
  for (int k = 0; k < geo::LEDS_PER_STRIP; k++) {
    stripA.setPixelColor(k, r, g, b);
    stripB.setPixelColor(k, r, g, b);
  }
  stripA.show();
  stripB.show();
}

// N blinks, pause, repeat. The pattern is timed from the moment the fault was raised and
// begins with a dark pause, so the first group is never cut short (found in simulation:
// timed from power-on, a fault 3 could show as "1 flash ... 3 flashes").
uint32_t faultSinceMs = 0;
Fault burnInFault = F_NONE;       // the fault that ended a burn-in (shown until START is pressed)
float consoleRpm = -1.0f;         // "run <rpm>": hold this speed until the knob is turned (-1 = knob in charge)
float consoleKnobRef = 0.0f;      // where the knob stood when the command came
float knobRawRpm = 0.0f;          // what the knob alone asks for
void renderFaultCode(uint32_t now, uint8_t code) {
  const uint32_t on = 250, off = 250, pause = 1500, lead = 700;
  uint32_t period = code * (on + off) + pause;
  uint32_t el = now - faultSinceMs;
  uint32_t t = el < lead ? period : (el - lead) % period;       // dark during the lead-in
  bool lit = t < code * (on + off) && (t % (on + off)) < on;
  uint8_t v = lit ? (uint8_t)(geo::LED_MAX_BRIGHTNESS / 2) : 0;
  renderAll(v, 0, 0);
  // The engine has no LED strips since D77, so the START ring carries the code:
  // N flashes, pause, repeat (1.1.0). Before this the ring only flickered.
  ringWrite(lit ? 1.0f : 0.0f);
}

// one cylinder after another in firing order, then red, green, blue
void ledTest() {
  if (!HAS_LED_STRIPS) return;
  ledsOff();
  for (int i = 0; i < geo::N_CYL; i++) {
    int cyl = geo::FIRING_ORDER[i];
    stripA.clear();
    stripB.clear();
    for (int k = 0; k < geo::LEDS_PER_STRIP; k++) {
      if (geo::LED_CYL_A[k] == cyl) stripA.setPixelColor(k, 120, 120, 120);
      if (geo::LED_CYL_B[k] == cyl) stripB.setPixelColor(k, 120, 120, 120);
    }
    stripA.show();
    stripB.show();
    delay(400);
    esp_task_wdt_reset();
  }
  const uint8_t cols[3][3] = {{120, 0, 0}, {0, 120, 0}, {0, 0, 120}};
  for (auto& c : cols) {
    renderAll(c[0], c[1], c[2]);
    delay(700);
    esp_task_wdt_reset();
  }
  ledsOff();
}

// -----------------------------------------------------------------------------
// faults
// -----------------------------------------------------------------------------
void raiseFault(Fault f, const char* why) {
  // 1.4.0: START and `clear` set `fault` to F_NONE before they try again. If the cause is still there its code has
  // to come back: before, the ring stayed dark.
  if (mode == Mode::Fault && fault != F_NONE) return;
  // 1.4.0: only while the ramp is running. At standstill the library (1.3.4) keeps the order and throws the NEXT
  // start away: the engine then "found its position" without turning until someone pulled the plug.
  if (stepper->isRampGeneratorActive()) stepper->forceStop();
  motorEnable(false);
  fault = f;
  mode = Mode::Fault;
  faultSinceMs = millis();
  btnLongFired = true;             // a press that is under way right now does not clear it (1.4.0)
  synced = false;
  consoleRpm = -1.0f;
  if (bootDone) {                  // a USB-only boot (no 12 V) is not a real fault
    settings.faults++;
    saveSettings();
  }
  Serial.printf("FAULT %d: %s\n", (int)f, why);
  if (burnInDurationMs) {
    burnInDone = true;
    burnInPassed = false;
    burnInFault = f;
    burnInDurationMs = 0;
    Serial.printf("BURN-IN FAILED: fault %d after %lu min, %lu magnet passes\n", (int)f,
                  (unsigned long)((millis() - burnInStartMs) / 60000UL), (unsigned long)magnetPasses);
  }
}

// -----------------------------------------------------------------------------
// mode changes
// -----------------------------------------------------------------------------
const char* const NO_DRIVER = "driver does not answer on UART (no 12 V?)";

// the crank may stand anywhere: take its position afresh from the next magnet pass
void forgetPosition() {
  synced = false;
  hallTail = hallHead;             // edges from before, e.g. a crank turned by hand
  hallSeen = false;
  magnetOn = false;
  pendingOff = false;
  stepsSinceMagnet = 0;
  slips = SlipWatch();
  lastCount = cycleCount();
}

void startHoming(bool park) {
  if (!driverReady()) {
    raiseFault(F_DRIVER, NO_DRIVER);
    return;
  }
  if (!stepper->isRunning()) stepper->setCurrentPosition(0);   // e.g. after a fault stop: rebase the 32-bit position
  forgetPosition();
  parkAfterHoming = park;
  parking = false;
  parked = false;
  startAfterHoming = false;        // 1.4.0: a press made in a homing that failed must not start the engine after the next one
  motorEnable(true);
  mode = Mode::Homing;
  motorSetRpm(geo::RPM_HOMING);
  Serial.println("homing...");
}

void startRun() {
  if (!driverReady()) {
    raiseFault(F_DRIVER, NO_DRIVER);
    return;
  }
  lastInteractionMs = lastStartMs = millis();
  lastInteractionRpm = knobRpm;
  parked = false;
  // 1.4.0: from ready too, not only from sleep. Someone may have turned the crank by hand meanwhile, and that
  // came out as "2 flashes: the crank slipped". Not while the motor still holds it (soft stop, and 2 s after it):
  // pressing START again and again would start the count afresh each time, and a jam would go unnoticed
  if (!motorOn) forgetPosition();
  motorEnable(true);
  mode = Mode::Run;
  motorSetRpm(knobRpm);
}

// Ready: standing still. The motor lets go after READY_HOLD_MS (1.4.0): friction holds the crank, and a motor that
// holds would keep pushing for 15 minutes if the crank had jammed on its last turn.
void enterReady() {
  mode = Mode::Ready;
  synced = false;
  lastInteractionMs = stoodSinceMs = millis();
}

void startStop(Mode then) {
  consoleRpm = -1.0f;
  parking = false;
  startAfterHoming = false;
  afterStop = then;
  mode = Mode::Stopping;
  stepper->stopMove();
}

void enterSleep() {
  consoleRpm = -1.0f;
  motorEnable(false);
  synced = false;              // the crank may be turned by hand while the motor is off
  mode = Mode::Sleep;
  ledsOff();
  Serial.println("sleep");
}

// -----------------------------------------------------------------------------
// hall edge processing (main loop)
// -----------------------------------------------------------------------------
void onMagnetPass(uint32_t center) {
  // 1.4.0: the magnet cannot be back within half a turn. That is noise, or a stalled crank that rattles just where
  // the sensor switches: no pass, and no proof that the crank turns.
  if (synced && stepsSinceMagnet < geo::STEPS_PER_REV / 2) return;
  magnetPasses++;
  lastCount = cycleCount();        // counted from the moment the magnet left, so it does not matter how late we look
  stepsSinceMagnet = cycleAhead(pendingOffCount, lastCount);
  if (!synced) {
    tdc = tdcFromMagnet(center, settings.trimSteps);
    synced = true;
    Serial.println("synchronised to the crank");
    if ((mode == Mode::Homing || mode == Mode::Service) && parkAfterHoming && !parking) {
      // park exactly at cylinder 1 TDC, at least half a turn ahead so the
      // ramp never has to reverse. Absolute target: a relative move would be
      // counted from the end of the step queue, not from here.
      int32_t pos = stepper->getCurrentPosition();
      uint32_t ahead = cycleAhead(cycleCount(), tdc) % geo::STEPS_PER_REV;
      if (ahead < geo::STEPS_PER_REV / 2) ahead += geo::STEPS_PER_REV;
      stepper->moveTo(pos + (int32_t)ahead);
      parking = true;
    }
    return;
  }
  SyncResult r = checkSync(tdc, center, settings.trimSteps);
  int32_t e = r.error < 0 ? -r.error : r.error;
  if (e > worstSyncError) worstSyncError = e;
  if (r.verdict == SyncVerdict::Fault) {
    char msg[80];
    snprintf(msg, sizeof msg, "lost steps: magnet %.1f deg off", stepsToCrankDeg(r.error));
    raiseFault(F_SYNC, msg);
    return;
  }
  if (slips.tooMany(r.error)) {
    raiseFault(F_SYNC, "slips a little on turn after turn (tight spot, or the belt climbs)");
    return;
  }
  tdc = r.newTdc;
}

// A "magnet left" edge only counts once the crank has turned another degree
// without the magnet coming back; a short drop-out inside a pulse (electrical
// noise) is ignored instead of splitting the pulse in two.
// 1.4.0: a "magnet" of under 1 ms is noise too. While the crank turns slowly, ten
// spikes a second were enough to add up to a false one (nothing filters the
// sensor's supply on the board).
void processHall() {
  while (hallTail != hallHead) {
    HallEdge e;
    e.count = hallBuf[hallTail].count;
    e.level = hallBuf[hallTail].level;
    e.us = hallBuf[hallTail].us;
    hallTail = (uint8_t)((hallTail + 1) & 15);
    hallSeen = true;
    uint32_t c = wrapCycle(e.count);
    if (e.level == LOW) {                   // magnet present
      if (pendingOff && cycleAhead(pendingOffCount, c) < HALL_GLITCH_STEPS) {
        pendingOff = false;                 // drop-out: still the same pulse
      } else if (!magnetOn) {
        magnetOn = true;
        magnetOnCount = c;
        magnetOnUs = e.us;
      }
    } else if (magnetOn && e.us - magnetOnUs < HALL_NOISE_US) {
      magnetOn = false;                     // a spike, not the magnet
      pendingOff = false;
    } else if (magnetOn) {                  // magnet gone (to be confirmed)
      pendingOff = true;
      pendingOffCount = c;
    }
  }
  if (pendingOff && cycleAhead(pendingOffCount, cycleCount()) >= HALL_GLITCH_STEPS) {
    pendingOff = false;
    magnetOn = false;
    MagnetPass p = magnetPass(magnetOnCount, pendingOffCount);
    if (p.valid) onMagnetPass(p.center);
  }
}

void trackSteps() {
  uint32_t now = cycleCount();
  stepsSinceMagnet += cycleAhead(lastCount, now);
  lastCount = now;
  bool moving = mode == Mode::Homing || mode == Mode::Run || mode == Mode::Idle ||
                mode == Mode::Stopping || mode == Mode::BurnIn || mode == Mode::Service;
  // 1.4.0: was 1.4 turns in every case, up to 4 s of pushing against a jam at idle and 6.5 s while homing. A turning
  // crank moves the magnet past the sensor in every turn, so one turn and a little is enough: with the position
  // known, or as long as the sensor has not switched at all since the start.
  const uint32_t limit = synced || !hallSeen ? MAGNET_LATE_STEPS : geo::NO_HALL_STEPS;
  if (moving && stepsSinceMagnet > limit) {
    if (!synced) {
      raiseFault(F_HALL, "no magnet after the start: crank jammed, belt off, or the hall sensor");
    } else {
      raiseFault(F_STALL, "the magnet stopped coming round: jammed or stalled");
    }
  }
}

// -----------------------------------------------------------------------------
// driver health
// -----------------------------------------------------------------------------
uint32_t lastDriverPollMs = 0;
uint32_t lastDrvStatus = 0;

// 1.4.0: 10 times a second (was 2), because a driver that has lost its settings turns the motor twice as fast and
// twice as strong until we notice. With the motor off nobody has to look: driverReady() does before every start.
void pollDriver(uint32_t now) {
  if (now - lastDriverPollMs < DRIVER_POLL_MS) return;
  lastDriverPollMs = now;
  if (!motorOn || !driverConfigured) return;
  uint32_t st = driver.DRV_STATUS();
  uint8_t gs = driver.GSTAT();
  if (st == 0xFFFFFFFF || (st == 0 && gs == 0 && driver.test_connection() != 0)) {
    if (++driverReadFails >= DRIVER_POLL_FAILS) {
      driverConfigured = false;
      raiseFault(F_DRIVER, "driver stopped answering");
    }
    return;
  }
  driverReadFails = 0;
  lastDrvStatus = st;
  const bool ot = st & (1UL << 1);
  const bool shortCircuit = st & ((1UL << 2) | (1UL << 3) | (1UL << 4) | (1UL << 5));
  if (ot || shortCircuit) {
    raiseFault(F_DRIVER, ot ? "driver over-temperature" : "motor short circuit");
    return;
  }
  if (gs & 0b101) {                         // reset or charge-pump undervoltage
    driverConfigured = false;
    raiseFault(F_POWER, (gs & 1) ? "driver was reset (supply dip)" : "supply undervoltage");
  }
}

// -----------------------------------------------------------------------------
// knob and button
// -----------------------------------------------------------------------------
void readKnob() {
  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last < 20) return;
  last = now;
  float mv = (float)analogReadMilliVolts(PIN_POT);
  float f = (mv - 120.0f) / (3000.0f - 120.0f);          // ESP32 ADC is flat in the last 0.1 V
  if (f < 0) f = 0;
  if (f > 1) f = 1;
  knobFilt += 0.15f * (f - knobFilt);
  const float idleZone = 0.04f;                          // bottom 4 % of the knob = idle
  knobAtIdle = knobFilt < idleZone;
  float rpm = knobAtIdle ? geo::RPM_IDLE
                         : geo::RPM_MIN + (knobFilt - idleZone) / (1.0f - idleZone) * (geo::RPM_MAX - geo::RPM_MIN);
  const bool atTop = knobFilt > 0.99f;                   // found in simulation: without this the deadband
  if (atTop) rpm = geo::RPM_MAX;                         // left the top of the knob at 119.x RPM, never 120
  knobRawRpm = rpm;
  if (consoleRpm >= 0.0f) {
    // 1.2.0: a speed typed on the console used to be overwritten by the knob 20 ms later.
    // It now holds until someone turns the knob by more than the interaction threshold.
    if (fabsf(rpm - consoleKnobRef) >= KNOB_INTERACTION_RPM) {
      consoleRpm = -1.0f;
      lastInteractionMs = now;
    } else {
      knobRpm = consoleRpm;
      knobAtIdle = false;
      return;
    }
  }
  if (fabsf(rpm - knobRpm) >= KNOB_DEADBAND_RPM || (knobAtIdle && knobRpm != geo::RPM_IDLE) ||
      (atTop && knobRpm != geo::RPM_MAX)) knobRpm = rpm;
  if (fabsf(knobRpm - lastInteractionRpm) >= KNOB_INTERACTION_RPM) {
    lastInteractionRpm = knobRpm;
    lastInteractionMs = now;
  }
}

enum class Press : uint8_t { None, Short, Long };

Press readButton() {
  uint32_t now = millis();
  // 1.4.0: a new level counts once it has stood still for a while. Before, the first look at it counted and only then
  // came the waiting: a spark of 0.1 ms was a press, and a worn contact started and stopped the engine in one press.
  bool raw = digitalRead(PIN_BUTTON) == LOW;
  if (raw != btnRaw) {
    btnRaw = raw;
    btnChangeMs = now;
  }
  if (btnRaw != btnDown && now - btnChangeMs >= BUTTON_DEBOUNCE_MS) {
    btnDown = btnRaw;
    if (btnDown) {
      btnDownMs = now;
      btnLongFired = false;
      lastInteractionMs = now;
    } else if (!btnLongFired) {
      return Press::Short;
    }
  }
  if (btnDown && !btnLongFired && now - btnDownMs > LONG_PRESS_MS) {
    btnLongFired = true;
    return Press::Long;
  }
  return Press::None;
}

// -----------------------------------------------------------------------------
// burn-in profile (repeats every 60 minutes)
// -----------------------------------------------------------------------------
//  0-10 min 120 RPM | 10-20 20 RPM | 20-40 sweep 20->120->20 | 40-58 70 RPM | 58-60 stopped
float burnInRpm(uint32_t msIntoHour, bool& stopped) {
  float m = msIntoHour / 60000.0f;
  stopped = false;
  if (m < 10) return geo::RPM_MAX;
  if (m < 20) return geo::RPM_MIN;
  if (m < 30) return geo::RPM_MIN + (m - 20) / 10.0f * (geo::RPM_MAX - geo::RPM_MIN);
  if (m < 40) return geo::RPM_MAX - (m - 30) / 10.0f * (geo::RPM_MAX - geo::RPM_MIN);
  if (m < 58) return 70.0f;
  stopped = true;
  return 0.0f;
}

void startBurnIn(float hours) {
  if (mode == Mode::Fault) {      // 1.2.0: started in a fault it sat in BURN-IN forever, doing nothing
    Serial.println("clear the fault first (press START or type clear)");
    return;
  }
  consoleRpm = -1.0f;
  burnInFault = F_NONE;
  burnInDurationMs = (uint32_t)(hours * 3600000.0f);
  burnInStartMs = millis();
  burnInLastLogMs = 0;
  burnInDone = false;
  burnInPassed = false;
  worstSyncError = 0;
  magnetPasses = 0;
  Serial.printf("BURN-IN start: %.1f h\n", hours);
  Serial.println("min,rpm,magnet_passes,worst_sync_deg,drv_status,faults,min_free_heap,state");
  if (!synced) startHoming(false);
  if (mode == Mode::Fault) return;               // homing could not start (driver): the fault stands
  mode = Mode::BurnIn;
}

void burnInStep(uint32_t now) {
  uint32_t el = now - burnInStartMs;
  if (el >= burnInDurationMs) {
    stepper->stopMove();
    if (!stepper->isRunning()) {
      motorEnable(false);
      // 1.4.0: a pass needs proof. At least 18 turns for every minute (it never runs slower than 20 RPM, and
      // stands still for 2 minutes in the hour), and not one slip.
      const bool turned = magnetPasses > burnInDurationMs / 60000UL * 18UL;
      const bool slipped = stepsToCrankDeg(worstSyncError) >= BURNIN_MAX_SYNC_DEG;
      burnInDone = true;
      burnInPassed = fault == F_NONE && turned && !slipped;
      burnInFault = burnInPassed ? F_NONE : slipped ? F_SYNC : F_STALL;
      faultSinceMs = now;
      Serial.printf("BURN-IN %s: %lu magnet passes, worst sync error %.2f deg\n",
                    burnInPassed ? "PASSED" : "FAILED", (unsigned long)magnetPasses,
                    stepsToCrankDeg(worstSyncError));
      burnInDurationMs = 0;
      enterReady();
    }
    return;
  }
  bool stopped;
  float rpm = burnInRpm(el % 3600000UL, stopped);
  if (stopped) {
    if (stepper->isRunning()) stepper->stopMove();
    else stepper->setCurrentPosition(0);         // standstill: rebase the 32-bit position
  } else if (fabsf(rpm - targetRpm) > 0.5f || !stepper->isRunning()) {
    motorSetRpm(rpm);
  }
  if (now - burnInLastLogMs >= 60000UL || burnInLastLogMs == 0) {
    burnInLastLogMs = now;
    Serial.printf("%lu,%.1f,%lu,%.2f,0x%08lX,%lu,%lu,%s\n", (unsigned long)(el / 60000UL), currentRpm(),
                  (unsigned long)magnetPasses, stepsToCrankDeg(worstSyncError), (unsigned long)lastDrvStatus,
                  (unsigned long)settings.faults, (unsigned long)ESP.getMinFreeHeap(), synced ? "synced" : "syncing");
  }
}

// -----------------------------------------------------------------------------
// update mode (firmware over WiFi, wifi_update.h)
// -----------------------------------------------------------------------------
void startUpdateMode() {
  if (stepper && stepper->isRunning()) {
    Serial.println("stop the engine first");
    return;
  }
  const char* why = "";
  if (!upd::begin(why)) {
    Serial.println(why);
    return;
  }
  if (stepper) motorEnable(false);     // the motor stays off for as long as WiFi is on
  synced = false;
  parked = false;
  parking = false;
  consoleRpm = -1.0f;
  burnInDurationMs = 0;
  mode = Mode::Update;
  Serial.println("press START or type exit to leave (it also leaves by itself after 10 quiet minutes)");
}

void leaveUpdateMode(const char* why) {
  upd::end();
  Serial.printf("%s - WiFi off, restarting\n", why);
  delay(200);
  ESP.restart();
}

// -----------------------------------------------------------------------------
// serial console
// -----------------------------------------------------------------------------
void printStatus() {
  Serial.printf("V%d firmware %s | mode %s | fault %d\n", geo::N_CYL, FW_VERSION, modeName(mode), (int)fault);
  Serial.printf("rpm %.1f (target %.1f, knob %.1f) | synced %s | magnet passes %lu | worst sync %.2f deg\n",
                currentRpm(), targetRpm, knobRpm, synced ? "yes" : "no", (unsigned long)magnetPasses,
                stepsToCrankDeg(worstSyncError));
  Serial.printf("run hours %.1f | lifetime faults %lu | dir %s | trim %.2f deg | auto-sleep %u min\n",
                settings.runMinutes / 60.0f, (unsigned long)settings.faults, settings.dirInvert ? "inverted" : "normal",
                stepsToCrankDeg(settings.trimSteps), settings.autoSleepMin);
  // stall value (1.4.0): the driver's own guess of how hard the motor has to work, 0 = at its limit. Nothing uses
  // it yet: write it down at 20, 40, 70 and 120 RPM on the first engine, free and with a hand on the knob
  Serial.printf("driver %s | DRV_STATUS 0x%08lX | motor current %u mA | stall value %u\n", driverConfigured ? "ok" : "not configured",
                (unsigned long)lastDrvStatus, settings.runMa, driverConfigured ? driver.SG_RESULT() : 0);
  Serial.printf("WiFi %s | update password %s | saved network %s%s | firmware slot %s%s\n", upd::radioOn() ? "ON (update mode)" : "off",
                upd::st.pass[0] ? "set" : "NOT set", upd::st.ssid[0] ? upd::st.ssid : "none", upd::st.ssid[0] ? "" : " (makes its own)",
                upd::slotName(), upd::st.onTrial ? " (new, on trial)" : "");
}

void handleCommand(String line) {
  line.trim();
  if (line.length() == 0) return;
  int sp = line.indexOf(' ');
  String cmd = sp < 0 ? line : line.substring(0, sp);
  String arg = sp < 0 ? String() : line.substring(sp + 1);
  cmd.toLowerCase();
  if (mode == Mode::Update && cmd != "help" && cmd != "status" && cmd != "version" && cmd != "exit" && cmd != "wifi") {
    Serial.println("update mode: only status, wifi and exit work here (press START or type exit to leave)");
    return;
  }
  if ((cmd == "home" || cmd == "wake" || cmd == "clear") &&
      (mode == Mode::Run || mode == Mode::Idle || mode == Mode::Stopping || mode == Mode::BurnIn)) {
    // 1.4.0: from speed the crank cannot stop within the parking move (up to 1.5 turns): it was turned round, and
    // that looked like a jam
    Serial.println("stop the engine first");
    return;
  }
  if (cmd == "help") {
    Serial.println("status | run <rpm> (holds until the knob is turned) | stop | sleep | wake | home | burnin <hours>");
    Serial.println("dir (flip motor direction) | trim <deg> | autosleep <min, 0=off> | clear | version");
    Serial.printf("current <mA> (motor strength, %u-%u; lower = gentler on the crank in a jam)\n", MOTOR_MIN_MA, MOTOR_MAX_MA);
    Serial.println("inputs (20 s live view of the hall sensor, knob and START: a wiring check, works on USB alone)");
    Serial.println("update (WiFi on for a firmware upload; exit leaves) | otapass <8+ characters> (update password)");
    Serial.println("wifi (what is saved) | wifi name <network> | wifi key <its password> | wifi clear");
  } else if (cmd == "status") {
    printStatus();
  } else if (cmd == "version") {
    Serial.println(FW_VERSION);
  } else if (cmd == "run") {
    float r = arg.toFloat();
    if (r < geo::RPM_MIN || r > geo::RPM_MAX) {
      Serial.printf("rpm must be %.0f-%.0f\n", geo::RPM_MIN, geo::RPM_MAX);
    } else if (mode == Mode::Ready || mode == Mode::Sleep || mode == Mode::Run || mode == Mode::Idle) {
      consoleRpm = r;                       // holds until the knob is turned
      consoleKnobRef = knobRawRpm;
      knobRpm = r;
      knobAtIdle = false;
      lastInteractionRpm = r;
      lastInteractionMs = lastStartMs = millis();
      burnInDone = false;
      if (mode == Mode::Ready || mode == Mode::Sleep) startRun();
      else motorSetRpm(r);
      if (mode != Mode::Fault) Serial.printf("running at %.0f RPM until the knob is turned\n", r);
    } else {
      Serial.printf("not now (mode %s)%s\n", modeName(mode), mode == Mode::Fault ? ": type clear first" : "");
    }
  } else if (cmd == "stop") {
    // 1.2.0: only stops something that runs. It used to pull the engine out of FAULT or SLEEP too.
    if (mode == Mode::Run || mode == Mode::Idle || mode == Mode::BurnIn) {
      burnInDurationMs = 0;
      startStop(Mode::Ready);
    } else {
      Serial.printf("nothing to stop (mode %s)\n", modeName(mode));
    }
  } else if (cmd == "sleep") {
    if (mode == Mode::Run || mode == Mode::Idle) startStop(Mode::Sleep);
    else if (mode == Mode::Ready) enterSleep();
    else Serial.printf("not now (mode %s)\n", modeName(mode));
  } else if (cmd == "wake" || cmd == "home") {
    fault = F_NONE;
    startHoming(true);
  } else if (cmd == "burnin") {
    float h = arg.toFloat();
    startBurnIn(h > 0 ? h : 48.0f);
  } else if (cmd == "ledtest") {
    if (!HAS_LED_STRIPS) Serial.println("this engine has no cylinder lights (use: inputs)");
    else if (stepper->isRunning()) Serial.println("stop the engine first");
    else ledTest();
  } else if (cmd == "inputs") {
    // Wiring check (1.1.1): needs only USB, the hall sensor, knob and START contact run on the
    // ESP32's 3.3 V. Motor stopped, so the step counter stands still while the magnet is waved.
    if (stepper->isRunning()) {
      Serial.println("stop the engine first");
      return;
    }
    Serial.println("inputs for 20 s: hold a magnet at the hall sensor, turn the knob, press START");
    uint32_t t0 = millis();
    while (millis() - t0 < 20000UL) {
      for (int i = 0; i < 15; i++) {
        readKnob();
        esp_task_wdt_reset();
        delay(20);
      }
      Serial.printf("hall %-6s | knob %3d %% | START %s\n", digitalRead(PIN_HALL) == LOW ? "MAGNET" : "-",
                    (int)(knobFilt * 100.0f + 0.5f), digitalRead(PIN_BUTTON) == LOW ? "PRESSED" : "-");
    }
    hallTail = hallHead;                    // the waved magnet is not a crank position
    magnetOn = false;
    pendingOff = false;
    btnDown = btnRaw = digitalRead(PIN_BUTTON) == LOW;
    btnLongFired = true;                    // presses during the test, or one still held, start nothing
    Serial.println("inputs done");
  } else if (cmd == "dir") {
    settings.dirInvert = !settings.dirInvert;
    saveSettings();
    Serial.println("direction flipped and saved - restarting");
    delay(200);
    ESP.restart();
  } else if (cmd == "trim") {
    float d = arg.toFloat();
    if (arg.length() == 0) {
      Serial.printf("trim %.2f deg\n", stepsToCrankDeg(settings.trimSteps));
    } else if (d < -45.0f || d > 45.0f) {
      Serial.println("trim must be -45 to 45 deg");
    } else {
      settings.trimSteps = (int16_t)crankDegToSteps(d);
      saveSettings();
      Serial.printf("trim %.2f deg saved\n", stepsToCrankDeg(settings.trimSteps));
      // 1.2.0: apply it now. Before, a parked engine stayed where it was, and a running one
      // could raise 'lost steps' at the next magnet pass if the change was more than 8 deg.
      if (mode == Mode::Ready) {
        startHoming(true);                  // park again at the corrected top position
      } else if (mode == Mode::Run || mode == Mode::Idle) {
        forgetPosition();                   // take the timing afresh from the next magnet pass
      }
    }
  } else if (cmd == "autosleep") {
    long m = arg.toInt();
    if (arg.length() == 0 || m < 0 || m > 1440) {
      Serial.printf("auto-sleep %u min (0 = never; set 0 to 1440)\n", settings.autoSleepMin);
      return;
    }
    settings.autoSleepMin = (uint16_t)m;
    saveSettings();
    Serial.printf("auto-sleep %u min saved\n", settings.autoSleepMin);
  } else if (cmd == "clear") {
    fault = F_NONE;
    startHoming(true);
  } else if (cmd == "update") {
    startUpdateMode();
  } else if (cmd == "exit") {
    if (mode == Mode::Update) leaveUpdateMode("update mode left");
    else Serial.println("not in update mode");
  } else if (cmd == "otapass") {
    // the update password is never printed back, only whether one is set
    if (arg.length() == 0) {
      Serial.printf("update password %s\n", upd::st.pass[0] ? "is set" : "NOT set");
    } else if (!upd::passwordOk(arg.c_str())) {
      Serial.println("the update password must be 8 to 63 characters, no spaces");
    } else {
      strncpy(upd::st.pass, arg.c_str(), sizeof upd::st.pass - 1);
      upd::st.pass[sizeof upd::st.pass - 1] = 0;
      upd::save();
      Serial.println("update password saved");
    }
  } else if (cmd == "wifi") {
    int sp2 = arg.indexOf(' ');
    String sub = sp2 < 0 ? arg : arg.substring(0, sp2);
    String val = sp2 < 0 ? String() : arg.substring(sp2 + 1);
    sub.toLowerCase();
    if (sub.length() == 0) {
      Serial.printf("WiFi %s | saved network: %s | its key: %s | update password: %s\n", upd::radioOn() ? "ON (update mode)" : "off",
                    upd::st.ssid[0] ? upd::st.ssid : "none (update mode makes the engine's own network)",
                    upd::st.key[0] ? "set" : "none", upd::st.pass[0] ? "set" : "NOT set");
    } else if (mode == Mode::Update) {
      Serial.println("leave update mode first (exit)");
    } else if (sub == "name") {
      if (!upd::ssidOk(val.c_str())) {
        Serial.println("the network name must be 1 to 32 characters");
      } else {
        strncpy(upd::st.ssid, val.c_str(), sizeof upd::st.ssid - 1);
        upd::st.ssid[sizeof upd::st.ssid - 1] = 0;
        upd::save();
        Serial.printf("network name \"%s\" saved\n", upd::st.ssid);
      }
    } else if (sub == "key") {
      if (!upd::keyOk(val.c_str())) {
        Serial.println("the network key must be 8 to 63 characters (or nothing for an open network)");
      } else {
        strncpy(upd::st.key, val.c_str(), sizeof upd::st.key - 1);
        upd::st.key[sizeof upd::st.key - 1] = 0;
        upd::save();
        Serial.println("network key saved");
      }
    } else if (sub == "clear") {
      upd::st.ssid[0] = 0;
      upd::st.key[0] = 0;
      upd::save();
      Serial.println("saved network forgotten: update mode makes the engine's own network");
    } else {
      Serial.println("wifi | wifi name <network> | wifi key <its password> | wifi clear");
    }
  } else if (cmd == "current") {
    // Motor run current. The motor's stall torque at the crank is about 1 N m per amp
    // (0.6 N m at 600 mA); the crank's printed joints are the weakest link in a jam, so
    // set this to roughly 3x what the engine needs to turn (docs/STRESS_TEST.md).
    int ma = arg.toInt();
    if (arg.length() == 0) {
      Serial.printf("motor current %u mA\n", settings.runMa);
    } else if (ma >= MOTOR_MIN_MA && ma <= MOTOR_MAX_MA) {
      settings.runMa = (uint16_t)ma;
      saveSettings();
      if (driverConfigured) driver.rms_current(settings.runMa, geo::MOTOR_HOLD_FRACTION);
      Serial.printf("motor current %u mA saved\n", settings.runMa);
    } else {
      Serial.printf("current must be %u-%u mA\n", MOTOR_MIN_MA, MOTOR_MAX_MA);
    }
  } else {
    Serial.println("unknown command - type help");
  }
}

void readSerial() {
  static String buf;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      handleCommand(buf);
      buf = "";
    } else if (buf.length() < 100) {          // long enough for "wifi key " + a 63-character key
      buf += c;
    }
  }
}

// -----------------------------------------------------------------------------
// setup
// -----------------------------------------------------------------------------
void setupWatchdog() {
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t cfg = {.timeout_ms = 5000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&cfg);
#else
  esp_task_wdt_init(5, true);
#endif
  esp_task_wdt_add(NULL);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_HALL, INPUT_PULLUP);       // + external 10k pull-up
  analogSetPinAttenuation(PIN_POT, ADC_11db);
  ringInit();
  ringWrite(0.0f);
  if (HAS_LED_STRIPS) {
    stripA.begin();
    stripB.begin();
  }
  ledsOff();
  loadSettings();
  upd::load();                           // names and passwords only: the radio stays off
  Serial.printf("\nV%d display engine, firmware %s\n", geo::N_CYL, FW_VERSION);

  // stepper: hardware step generation + a hardware counter on the STEP pin
  stepEngine.init();
  stepper = stepEngine.stepperConnectToPin(PIN_STEP);
  if (!stepper) {
    Serial.println("stepper init failed");
    while (true) {
      renderFaultCode(millis(), F_DRIVER);
      delay(20);
    }
  }
  stepper->setDirectionPin(PIN_DIR, !settings.dirInvert);
  stepper->setEnablePin(PIN_EN, true);
  stepper->setAutoEnable(false);
  stepper->setAcceleration((int32_t)rpmToStepHz(geo::ACCEL_RPM_S));
  stepper->setLinearAcceleration(geo::STEPS_PER_REV / 10);     // jerk-free start: 36 crank deg
  stepper->attachToPulseCounter(STEP_PCNT_UNIT, -(int16_t)geo::STEPS_PER_CYCLE, (int16_t)geo::STEPS_PER_CYCLE);
  motorEnable(false);

  Serial2.begin(TMC_BAUD, SERIAL_8N1, PIN_TMC_RX, PIN_TMC_TX);
  delay(200);
  bool drvOk = configureDriver();

  attachInterrupt(digitalPinToInterrupt(PIN_HALL), onHallEdge, CHANGE);
  setupWatchdog();

  // power-on gestures: hold START 3 s -> service mode; with the knob at maximum -> 48 h
  // burn-in; keep holding for 10 s (the ring flickers faster, then stays on) -> update mode.
  // Still held after 30 s: the button is stuck (1.4.0: it used to wait here for ever)
  uint32_t t0 = millis();
  bool held = digitalRead(PIN_BUTTON) == LOW;
  while (held && millis() - t0 < SERVICE_HOLD_MS) {
    ringWrite(((millis() / 150) % 2) ? 1.0f : 0.0f);
    held = digitalRead(PIN_BUTTON) == LOW;
    esp_task_wdt_reset();
    delay(10);
  }
  bool wantUpdate = false;
  if (held) {                          // past the service threshold: still holding?
    bool still = true;
    while (still && millis() - t0 < UPDATE_HOLD_MS) {
      ringWrite(((millis() / 60) % 2) ? 1.0f : 0.0f);
      still = digitalRead(PIN_BUTTON) == LOW;
      esp_task_wdt_reset();
      delay(10);
    }
    wantUpdate = still;
    if (wantUpdate) ringWrite(1.0f);   // steady: let go now
    while (digitalRead(PIN_BUTTON) == LOW && millis() - t0 < STUCK_BUTTON_MS) {   // wait for release
      esp_task_wdt_reset();
      delay(10);
    }
    btnDown = btnRaw = digitalRead(PIN_BUTTON) == LOW;
    btnLongFired = true;               // letting go now is not a press
  }
  const bool stuck = btnDown;
  ringWrite(0.0f);
  for (int i = 0; i < 20; i++) {       // settle the knob filter
    readKnob();
    delay(21);
  }
  lastInteractionMs = millis();

  if (stuck) {
    raiseFault(F_BUTTON, "START has been down since power-on: stuck or shorted");
    return;
  }
  if (wantUpdate) {                    // works on USB power alone: asked before the driver check
    startUpdateMode();
    if (mode == Mode::Update) return;
    wantUpdate = false;                // no update password set: carry on as a normal start
    held = false;
  }
  if (!drvOk) {
    raiseFault(F_DRIVER, NO_DRIVER);
    return;
  }
  if (held) {
    if (knobFilt > 0.95f) {
      startBurnIn(48.0f);
    } else {
      mode = Mode::Service;
      Serial.println("SERVICE MODE: homing to cylinder 1 TDC (press START to leave; wrong direction: type dir)");
      ledTest();
      startHoming(true);
      mode = Mode::Service;
    }
    return;
  }
  // 1.4.0: stand still until someone presses START. Up to 1.3.0 it homed here, so after every power cut the crank
  // turned by itself, with nobody near it or with a finger in it. A start finds the position within one turn.
  enterReady();
  Serial.println("ready: press START");
}

// -----------------------------------------------------------------------------
// loop
// -----------------------------------------------------------------------------
void loop() {
  uint32_t now = millis();
  if (!bootDone) loopSinceMs = now;
  bootDone = true;
  esp_task_wdt_reset();
  // 1.4.0: now and then a write to the flash has to erase a page first. That stops the whole ESP32 for 45 ms or
  // more, the step pulses run dry after 20, and at speed the motor stalls: a false "3 flashes: jammed".
  const bool flashSafe = !stepper->isRunning() || currentRpm() < FLASH_SAFE_RPM;
  if (flashSafe) upd::confirmIfHealthy(now - loopSinceMs);   // a new firmware keeps itself only after it has run a while
  readSerial();
  readKnob();
  processHall();
  trackSteps();
  pollDriver(now);
  Press press = readButton();
  // 1.4.0: look at the clock again. The calls above stamp their own, slightly newer times (last knob move, last
  // press, start of a burn-in). An older `now` minus such a stamp is -1, and as an unsigned number that is 49.7
  // days: turning the knob sent the engine to sleep, and a burn-in could pass the moment it was started.
  now = millis();
  // ... and do not count "untouched for" further than 2 days: after 49.7 it would begin again at 0, and an engine
  // with auto-sleep off would speed up by itself
  if (now - lastInteractionMs > QUIET_MAX_MS) lastInteractionMs = now - QUIET_MAX_MS;

  // run-hour counter
  static uint32_t lastLoopMs = now;
  if (stepper->isRunning()) runAccumMs += now - lastLoopMs;
  lastLoopMs = now;
  if (runAccumMs >= 60000UL) {
    settings.runMinutes += runAccumMs / 60000UL;
    runAccumMs %= 60000UL;
  }
  static uint32_t savedMinutes = settings.runMinutes;
  if (flashSafe && now - lastNvsSaveMs > NVS_SAVE_MS) {
    lastNvsSaveMs = now;
    if (settings.runMinutes != savedMinutes) {
      savedMinutes = settings.runMinutes;
      saveSettings();
    }
  }

  switch (mode) {
    case Mode::Homing:
    case Mode::Service:
      // 1.4.0: holding START sends it to sleep here too (it used to start the engine), and START leaves service
      // mode. An owner who held START while switching on could not get out of it, and the 2 s hold that the guide
      // calls "go to sleep" reversed the motor for good: that is only the console command `dir` now.
      if (press == Press::Long || (press == Press::Short && mode == Mode::Service)) {
        startStop(press == Press::Long ? Mode::Sleep : Mode::Ready);
        break;
      }
      if (press == Press::Short) startAfterHoming = true;
      if (!parking && !parked && !stepper->isRunning()) motorSetRpm(geo::RPM_HOMING);   // must be turning: a lost start order
      if (parking && !stepper->isRunning()) {
        parking = false;
        parked = true;
        stoodSinceMs = now;
        stepper->setCurrentPosition(0);          // standstill: rebase the 32-bit position
        Serial.println("parked at cylinder 1 TDC");
        if (mode == Mode::Homing) {
          enterReady();
          if (startAfterHoming) startRun();
        }
      }
      if (mode == Mode::Service && parked && now - stoodSinceMs > SERVICE_LEAVE_MS) enterReady();
      break;

    case Mode::Ready:
      if (motorOn && now - stoodSinceMs > READY_HOLD_MS) motorEnable(false);
      if (press != Press::None && burnInDone) {   // first press only clears the burn-in result
        burnInDone = false;
        break;
      }
      if (press == Press::Short) startRun();
      else if (press == Press::Long) enterSleep();
      // not while a burn-in result is showing: found in simulation, after an unattended burn-in the
      // engine went straight to sleep and the pass / fail result was never seen
      else if (settings.autoSleepMin && !burnInDone && now - lastInteractionMs > settings.autoSleepMin * 60000UL) enterSleep();
      break;

    case Mode::Run:
    case Mode::Idle: {
      uint32_t quiet = now - lastInteractionMs;
      if (press == Press::Short) {
        startStop(Mode::Ready);
        break;
      }
      if (press == Press::Long) {
        startStop(Mode::Sleep);
        break;
      }
      // 1.4.0: ... and 2 hours after the last press of START whatever the knob does. A worn or loose knob jumps
      // about by itself, which looks like a hand on it and kept the engine running day and night.
      const uint32_t sleepMs = settings.autoSleepMin * 60000UL;
      if (settings.autoSleepMin && (quiet > sleepMs || now - lastStartMs > max(sleepMs, MAX_RUN_MS))) {
        Serial.println("nobody there - going to sleep");
        startStop(Mode::Sleep);
        break;
      }
      bool autoIdle = geo::AUTO_IDLE_MIN && quiet > geo::AUTO_IDLE_MIN * 60000UL;
      mode = (autoIdle || knobAtIdle) ? Mode::Idle : Mode::Run;
      float want = mode == Mode::Idle ? geo::RPM_IDLE : knobRpm;
      if (fabsf(want - targetRpm) > 0.05f || !stepper->isRunning()) motorSetRpm(want);
      break;
    }

    case Mode::Stopping:
      // 1.4.0: START was ignored while it slowed down, up to 8 s
      if (press == Press::Short) {
        startRun();
        break;
      }
      if (press == Press::Long) afterStop = Mode::Sleep;
      if (!stepper->isRunning()) {
        stepper->setCurrentPosition(0);          // standstill: rebase the 32-bit position
        if (afterStop == Mode::Sleep) enterSleep();
        else enterReady();
        saveSettings();
      }
      break;

    case Mode::Sleep:
      if (press != Press::None) startRun();
      break;

    case Mode::Fault:
      // 1.4.0: not in the first moment. The code should be seen, and trying again pushes against a jam once more
      if (press != Press::None && now - faultSinceMs > FAULT_SHOW_MS) {
        Serial.println("fault cleared - re-homing");
        fault = F_NONE;
        startHoming(true);
      }
      break;

    case Mode::Update:
      if (upd::handle()) {                       // an upload finished and was checked
        upd::end();
        delay(100);
        ESP.restart();
        return;
      }
      if (press != Press::None) {
        leaveUpdateMode("START pressed");
        return;
      }
      // millis() again, not `now`: an upload is served inside upd::handle() and moves
      // lastActivityMs past the time this loop pass started (found in simulation: the
      // unsigned difference wrapped and update mode timed out right after any upload)
      if (!upd::st.uploading && millis() - upd::st.lastActivityMs > UPDATE_TIMEOUT_MS) {
        leaveUpdateMode("10 minutes with nothing happening");
        return;
      }
      break;

    case Mode::BurnIn:
      if (burnInDone) break;
      if (press == Press::Short) {
        Serial.println("burn-in aborted by START");
        burnInDurationMs = 0;
        startStop(Mode::Ready);
        break;
      }
      burnInStep(now);
      break;
  }

  // ---- outputs: LEDs and the START ring, 200 frames per second -------------
  now = millis();                                // setting up the driver above can take a second
  static uint32_t lastFrame = 0;
  if (now - lastFrame >= LED_FRAME_MS) {
    lastFrame = now;
    switch (mode) {
      case Mode::Run:
      case Mode::Stopping:
      case Mode::BurnIn:
      case Mode::Homing:
      case Mode::Service:
        if (!HAS_LED_STRIPS) {
          // nothing to draw
        } else if (mode == Mode::Service && parked) {
          // inspection: cylinder 1 (front, bank B = right seen from the front) lit steady - its piston must be at the top
          stripA.clear();
          stripB.clear();
          for (int k = 0; k < geo::LEDS_PER_STRIP; k++)
            if (geo::LED_CYL_A[k] == 1) stripA.setPixelColor(k, 90, 90, 90);
          stripA.show();
          stripB.show();
        } else if (synced) {
          renderFiring(1.0f);
        } else {
          ledsOff();
        }
        // Stopping: the ring dims at once, so a press is seen to have registered during the
        // soft stop (up to 8 s from full speed). Service mode, parked: evenly 1 s on, 1 s off
        // (1.4.0: it was steady on, which means "running")
        ringWrite(mode == Mode::Service && parked ? (now / 1000 % 2 ? 0.0f : 1.0f)
                  : mode == Mode::Homing || mode == Mode::Service || (mode == Mode::BurnIn && !synced) ? breathe(now, 0.6f, 0.0f, 1.0f)
                  : mode == Mode::Stopping ? 0.35f : 1.0f);
        break;
      case Mode::Idle:
        if (synced) renderFiring(IDLE_BRIGHTNESS);
        else ledsOff();
        ringWrite(1.0f);
        break;
      case Mode::Ready:
        // burn-in result, shown on the START ring now that there are no LED strips:
        // passed = ring steady on, failed = the fault code; a press clears it
        if (burnInDone) {
          if (burnInPassed) {
            renderAll(0, geo::LED_MAX_BRIGHTNESS / 3, 0);
            ringWrite(1.0f);
          } else {
            renderFaultCode(now, burnInFault ? burnInFault : (fault ? fault : F_STALL));
          }
        } else {
          ledsOff();
          ringWrite(breathe(now, 3.0f, 0.15f, 1.0f));
        }
        break;
      case Mode::Sleep:
        ringWrite(breathe(now, 6.0f, 0.0f, 0.25f));
        break;
      case Mode::Fault:
        renderFaultCode(now, fault);      // also flashes the code on the START ring
        break;
      case Mode::Update:
        ledsOff();
        ringWrite(upd::ringLevel(upd::st.net, upd::st.uploading, now));
        break;
    }
  }
}
