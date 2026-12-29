#pragma once
// Stand-in for TMCStepper 0.7.3 and the TMC2209 behind it. Like the real library it keeps its own copy of
// each register and always sends whole registers; the chip has the registers of sim_world.h, which go back
// to their power-on values in a supply dip. Times as in the real library: a write waits 2 ms, a read takes
// about 5 ms, a read without an answer 18 ms. A lost write (W.dropWrite) is not noticed by the library.
#include <Arduino.h>
struct TMC2209Stepper {
  sim::Tmc my;                                                            // the library's copy
  TMC2209Stepper(HardwareSerial*, float, uint8_t) { my.gconf = 0x101; my.ihold_irun = 0x10000; }
  bool up() { return sim::W.driverPresent && sim::W.v12 > 4.5; }          // answers on the UART only with motor supply
  void w(uint32_t& chip, uint32_t value) {
    delay(2);
    sim::W.uartWrites++;
    if (up() && sim::W.uartWrites != sim::W.dropWrite) chip = value;
  }
  uint32_t r(uint32_t value) { bool ok = up(); delay(ok ? 5 : 18); return ok ? value : 0; }
  static uint32_t bits(uint32_t reg, int at, uint32_t mask, uint32_t v) { return (reg & ~(mask << at)) | ((v & mask) << at); }
  void gconf(int at, bool v) { my.gconf = bits(my.gconf, at, 1, v); w(sim::W.tmc.gconf, my.gconf); }
  void chop(int at, uint32_t mask, uint32_t v) { my.chopconf = bits(my.chopconf, at, mask, v); w(sim::W.tmc.chopconf, my.chopconf); }
  void pwm(int at, uint32_t mask, uint32_t v) { my.pwmconf = bits(my.pwmconf, at, mask, v); w(sim::W.tmc.pwmconf, my.pwmconf); }
  void ihir(int at, uint32_t mask, uint32_t v) { my.ihold_irun = bits(my.ihold_irun, at, mask, v); w(sim::W.tmc.ihold_irun, my.ihold_irun); }
  void none() { uint32_t x; w(x, 0); }                                    // registers the model does not need

  void begin() { gconf(6, true); mstep_reg_select(true); }
  uint8_t test_connection() { uint32_t s = DRV_STATUS(); return s == 0xFFFFFFFF ? 1 : s == 0 ? 2 : 0; }
  uint32_t DRV_STATUS() { return r(0x40080000UL | (sim::W.sg.stoppedFor > 0.09 ? 0x80000000UL : 0) | (sim::W.drvOverTemp ? 2UL : 0)); }
  uint8_t GSTAT() { return (uint8_t)r((sim::W.drvResetFlag ? 1 : 0) | (sim::W.drvUvFlag ? 4 : 0)); }
  void GSTAT(uint8_t) { uint32_t x = 1; w(x, 0); if (x == 0) { sim::W.drvResetFlag = false; sim::W.drvUvFlag = false; } }
  void I_scale_analog(bool v) { gconf(0, v); } bool I_scale_analog() { return r(sim::W.tmc.gconf) & 1; }
  void internal_Rsense(bool v) { gconf(1, v); }
  void en_spreadCycle(bool v) { gconf(2, v); }
  void mstep_reg_select(bool v) { gconf(7, v); } bool mstep_reg_select() { return r(sim::W.tmc.gconf) & 0x80; }
  void toff(uint8_t v) { chop(0, 15, v); }
  void blank_time(uint8_t v) { chop(15, 3, v == 16 ? 0 : v == 24 ? 1 : v == 36 ? 2 : 3); }
  void vsense(bool v) { chop(17, 1, v); } bool vsense() { return r(sim::W.tmc.chopconf) & 0x20000; }
  void microsteps(uint16_t ms) { int m = 0; while ((256 >> m) > ms) m++; chop(24, 15, (uint32_t)m); }
  uint16_t microsteps() { return (uint16_t)(256 >> ((r(sim::W.tmc.chopconf) >> 24) & 15)); }
  void intpol(bool v) { chop(28, 1, v); }
  void rms_current(uint16_t ma, float hold) {                             // same arithmetic as the real library
    int cs = (int)(32.0 * 1.41421 * ma / 1000.0 * 0.13 / 0.325 - 1);
    if (cs < 16) { vsense(true); cs = (int)(32.0 * 1.41421 * ma / 1000.0 * 0.13 / 0.180 - 1); } else vsense(false);
    if (cs > 31) cs = 31;
    ihir(8, 31, (uint32_t)cs); ihir(0, 31, (uint32_t)(cs * hold));
  }
  uint16_t rms_current() { return (uint16_t)((((my.ihold_irun >> 8) & 31) + 1) / 32.0 * (vsense() ? 0.180 : 0.325) / 0.13 / 1.41421 * 1000); }
  void iholddelay(uint8_t v) { ihir(16, 15, v); }
  void TPOWERDOWN(uint8_t) { none(); }
  void pwm_autoscale(bool v) { pwm(18, 1, v); } void pwm_autograd(bool v) { pwm(19, 1, v); }
  void pwm_reg(uint8_t v) { pwm(24, 15, v); } void pwm_freq(uint8_t v) { pwm(16, 3, v); }
  uint16_t SG_RESULT() { return (uint16_t)r(200); }
  void TPWMTHRS(uint32_t) { none(); } void TCOOLTHRS(uint32_t) { none(); } void SGTHRS(uint8_t) { none(); }
};
