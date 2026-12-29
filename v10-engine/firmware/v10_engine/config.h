// Hardware configuration of the display engine controller (V8; the folder name is historical).
// Pin numbers are ESP32 GPIO numbers as printed on the ESP32-DevKitC-32E.
// See docs/ELECTRONICS.md for the wiring diagram and the full pin table.
#pragma once
#include <stdint.h>

#define FW_VERSION "1.4.0"

// --- TMC2209 stepper driver (BIGTREETECH TMC2209 V1.3, UART mode) ------------
constexpr uint8_t PIN_STEP = 26;
constexpr uint8_t PIN_DIR = 27;
constexpr uint8_t PIN_EN = 25;          // ENN, LOW = driver on (10k pull-up keeps it off at boot)
constexpr uint8_t PIN_TMC_TX = 22;      // -> 1k -> PDN_UART
constexpr uint8_t PIN_TMC_RX = 21;      // -> PDN_UART (single-wire UART)
constexpr uint8_t TMC_ADDRESS = 0;      // MS1 = MS2 = GND
constexpr float TMC_RSENSE = 0.11f;     // sense resistors on the BTT module
constexpr uint32_t TMC_BAUD = 115200;

// --- sensors and controls ------------------------------------------------------
constexpr uint8_t PIN_HALL = 33;        // DRV5033 (open drain, 10k pull-up): LOW = magnet
constexpr uint8_t PIN_POT = 32;         // 10k speed knob wiper (ADC1)
// The ESP32's second converter (ADC2: GPIO 0, 2, 4, 12-15, 25-27) stops working while WiFi is
// on. The knob is the only analog input and must stay on ADC1 (GPIO 32-39).
static_assert(PIN_POT >= 32 && PIN_POT <= 39, "the knob must be on an ADC1 pin (GPIO 32-39)");
constexpr uint8_t PIN_BUTTON = 14;      // START button to GND
constexpr uint8_t PIN_BUTTON_LED = 13;  // START ring LED, via NPN (HIGH = on), PWM

// --- cylinder LED strips: not fitted since D77 (the controller board has no LED outputs) ---
// With HAS_LED_STRIPS false the firmware never touches these pins and spends no time on
// LED frames. Set it true only for a board that has the level shifter and strip connectors.
constexpr bool HAS_LED_STRIPS = false;
constexpr uint8_t PIN_LED_A = 18;       // bank A strip data
constexpr uint8_t PIN_LED_B = 19;       // bank B strip data

// --- ESP32 pulse counter unit that counts the STEP pulses (6 and 7 are free) ----
constexpr uint8_t STEP_PCNT_UNIT = 7;

// --- timing ------------------------------------------------------------------------
constexpr uint32_t LED_FRAME_MS = 5;          // 200 frames/s: 3.6 crank deg per frame at 120 RPM
constexpr uint32_t DRIVER_POLL_MS = 100;      // TMC2209 status check while the motor is on (1.4.0: was 500, see pollDriver)
constexpr uint8_t DRIVER_POLL_FAILS = 15;     // this many checks in a row without an answer (1.5 s) -> fault 4
constexpr uint32_t BUTTON_DEBOUNCE_MS = 40;   // START counts once its level has stood still this long (1.4.0: was 30)
constexpr uint32_t LONG_PRESS_MS = 2000;
constexpr uint32_t SERVICE_HOLD_MS = 3000;    // hold START this long at power-on -> service mode
constexpr uint32_t SERVICE_LEAVE_MS = 2UL * 60UL * 1000UL;     // service mode ends by itself this long after parking
constexpr uint32_t STUCK_BUTTON_MS = 30000;   // START still down this long after power-on: it is stuck (fault 6)
constexpr uint32_t FAULT_SHOW_MS = 1500;      // START is ignored this long after a fault, so the code is seen
constexpr uint32_t READY_HOLD_MS = 2000;      // ready: the motor lets go this long after the crank has stopped
constexpr uint32_t MAX_RUN_MS = 2UL * 60UL * 60UL * 1000UL;    // asleep at the latest this long after the last START press
constexpr uint32_t QUIET_MAX_MS = 2UL * 24UL * 60UL * 60UL * 1000UL;   // "untouched for" is not counted further than 2 days

// --- firmware update over WiFi (wifi_update.h). WiFi is off unless update mode is started ---
constexpr uint32_t UPDATE_HOLD_MS = 10000;    // hold START this long at power-on -> update mode
constexpr uint32_t UPDATE_JOIN_MS = 15000;    // give a saved network this long, then make our own
constexpr uint32_t UPDATE_TIMEOUT_MS = 10UL * 60UL * 1000UL;   // nothing happening: WiFi off, restart
constexpr uint32_t UPDATE_TRIAL_MS = 15000;   // a new firmware must run this long before it is kept
constexpr uint32_t UPDATE_MIN_BYTES = 200000; // anything smaller is not this firmware (it is about 900 kB)
#define UPDATE_USER "v8"                      // user name of the upload page
#define UPDATE_HOSTNAME "v8-engine"           // http://v8-engine.local when it has joined a network
constexpr float KNOB_DEADBAND_RPM = 1.0f;     // ignore knob noise below this
constexpr float KNOB_INTERACTION_RPM = 3.0f;  // a knob move bigger than this counts as "someone is here"
constexpr float IDLE_BRIGHTNESS = 0.55f;      // LED dimming in idle mode
constexpr uint32_t NVS_SAVE_MS = 10UL * 60UL * 1000UL;   // run-hour counter save interval
constexpr float FLASH_SAFE_RPM = 40.0f;       // no writing to the flash while the crank turns faster (it can stall the motor)
constexpr uint16_t MOTOR_MIN_MA = 280;        // below this the TMC2209 cannot regulate the current in its silent mode
constexpr uint16_t MOTOR_MAX_MA = 900;
constexpr float BURNIN_MAX_SYNC_DEG = 2.0f;   // burn-in: a healthy engine stays under 1 degree, one slip is 2.4
