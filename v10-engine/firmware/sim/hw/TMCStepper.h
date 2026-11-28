#pragma once
#include <Arduino.h>
struct TMC2209Stepper {
  TMC2209Stepper(HardwareSerial*, float, uint8_t) {}
  bool up() { return sim::W.driverPresent && sim::W.v12 > 4.5; }       // answers on the UART only with motor supply
  void begin() {}
  uint8_t test_connection() { return up() ? 0 : 2; }
  uint32_t DRV_STATUS() { if (!up()) return 0; return 0x40080000UL | (sim::W.sg.st == sim::StepGen::STOP ? 0x80000000UL : 0) | (sim::W.drvOverTemp ? 2UL : 0); }
  uint8_t GSTAT() { if (!up()) return 0; return (uint8_t)((sim::W.drvResetFlag ? 1 : 0) | (sim::W.drvUvFlag ? 4 : 0)); }
  void GSTAT(uint8_t) { if (up()) { sim::W.drvResetFlag = false; sim::W.drvUvFlag = false; } }
  void toff(uint8_t) {} void blank_time(uint8_t) {} void I_scale_analog(bool) {} void internal_Rsense(bool) {}
  void mstep_reg_select(bool) {} void microsteps(uint16_t) {} void intpol(bool) {}
  void rms_current(uint16_t ma, float hold = 0.5f) { if (up()) { sim::W.runMa = ma; sim::W.holdFrac = hold; } }
  void iholddelay(uint8_t) {} void TPOWERDOWN(uint8_t) {} void en_spreadCycle(bool) {} void pwm_autoscale(bool) {}
  void pwm_autograd(bool) {} void TPWMTHRS(uint32_t) {} void TCOOLTHRS(uint32_t) {} void SGTHRS(uint8_t) {}
};
