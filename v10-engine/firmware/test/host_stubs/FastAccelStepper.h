#pragma once
#include <Arduino.h>
struct FastAccelStepper {
  void setDirectionPin(uint8_t, bool = true) {} void setEnablePin(uint8_t, bool = true) {} void setAutoEnable(bool) {}
  bool attachToPulseCounter(uint8_t = 0, int16_t = 0, int16_t = 0) { return true; } int16_t readPulseCounter() { return 0; }
  void setSpeedInMilliHz(uint32_t) {} void setAcceleration(int32_t) {} void setLinearAcceleration(uint32_t) {}
  void applySpeedAcceleration() {} void runForward() {} void stopMove() {} void forceStop() {} void moveTo(int32_t) {}
  bool isRunning() { return false; } bool isRampGeneratorActive() { return false; } int32_t getCurrentPosition() { return 0; } void setCurrentPosition(int32_t) {}
  int32_t getCurrentSpeedInMilliHz(bool = true) { return 0; } void enableOutputs() {} void disableOutputs() {}
};
struct FastAccelStepperEngine { void init(uint8_t = 0) {} FastAccelStepper* stepperConnectToPin(uint8_t) { return nullptr; } };
