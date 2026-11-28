#pragma once
#include <Arduino.h>
struct FastAccelStepper {
  sim::StepGen& g() { return sim::W.sg; }
  void setDirectionPin(uint8_t, bool = true) {} void setEnablePin(uint8_t, bool = true) {} void setAutoEnable(bool) {}
  bool attachToPulseCounter(uint8_t = 0, int16_t = 0, int16_t high = 0) { g().pcntHigh = high; return true; }
  int16_t readPulseCounter() { return (int16_t)(g().pulses % g().pcntHigh); }
  void setSpeedInMilliHz(uint32_t mhz) { g().vset = mhz / 1000.0; }
  void setAcceleration(int32_t a) { g().accel = a; } void setLinearAcceleration(uint32_t n) { g().linSteps = (int)n; }
  void applySpeedAcceleration() {}
  void runForward() { if (g().st == sim::StepGen::STOP) g().startpos = g().pos; g().st = sim::StepGen::RUN; }
  void stopMove() { if (g().st != sim::StepGen::STOP) g().st = sim::StepGen::STOPPING; }
  void forceStop() { g().st = sim::StepGen::STOP; g().v = 0; }
  void moveTo(int32_t p) { if (g().st == sim::StepGen::STOP) g().startpos = g().pos; g().target = p + g().base; g().st = sim::StepGen::MOVE; }
  bool isRunning() { return g().st != sim::StepGen::STOP; }
  int32_t getCurrentPosition() { return (int32_t)(g().issued - g().base); }
  void setCurrentPosition(int32_t p) { g().base = g().issued - p; }
  int32_t getCurrentSpeedInMilliHz(bool = true) { return (int32_t)(g().v * 1000.0); }
  void enableOutputs() { g().enabled = true; } void disableOutputs() { g().enabled = false; }
};
struct FastAccelStepperEngine { FastAccelStepper s; void init(uint8_t = 0) {} FastAccelStepper* stepperConnectToPin(uint8_t) { return &s; } };
