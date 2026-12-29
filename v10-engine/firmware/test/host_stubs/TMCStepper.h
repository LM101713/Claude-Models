#pragma once
#include <Arduino.h>
struct TMC2209Stepper {
  TMC2209Stepper(HardwareSerial*, float, uint8_t) {}
  void begin() {} uint8_t test_connection() { return 0; } uint32_t DRV_STATUS() { return 0; }
  uint8_t GSTAT() { return 0; } void GSTAT(uint8_t) {}
  void toff(uint8_t) {} void blank_time(uint8_t) {} void I_scale_analog(bool) {} void internal_Rsense(bool) {}
  bool mstep_reg_select() { return true; } bool I_scale_analog() { return false; } uint16_t microsteps() { return 16; } uint16_t rms_current() { return 0; }
  void pwm_reg(uint8_t) {} uint16_t SG_RESULT() { return 0; } void mstep_reg_select(bool) {} void microsteps(uint16_t) {} void intpol(bool) {} void rms_current(uint16_t, float = 0.5f) {}
  void iholddelay(uint8_t) {} void TPOWERDOWN(uint8_t) {} void en_spreadCycle(bool) {} void pwm_autoscale(bool) {}
  void pwm_autograd(bool) {} void TPWMTHRS(uint32_t) {} void TCOOLTHRS(uint32_t) {} void SGTHRS(uint8_t) {}
};
