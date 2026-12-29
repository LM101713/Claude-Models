#pragma once
#include "sim_world.h"
inline void esp_task_wdt_init(int, bool) {}
inline void esp_task_wdt_add(void*) { sim::W.wdtOn = true; sim::W.lastWdtUs = sim::W.us; }
inline void esp_task_wdt_reset() {     // more than 5 s without this call and the chip restarts (sim.cpp)
  sim::spend(1000);
  if (sim::W.wdtOn) { double g = (sim::W.us - sim::W.lastWdtUs) / 1e6; if (g > sim::W.maxWdtGapS) sim::W.maxWdtGapS = g; }
  sim::W.lastWdtUs = sim::W.us;
}
