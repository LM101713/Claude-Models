#pragma once
// The few ESP-IDF 4.4 things the REAL FastAccelStepper 1.3.4 (../lib) asks for, so that its ESP32
// code compiles on a PC. simulate_engine.py makes the header names the library includes
// (driver/pcnt.h, soc/mcpwm_reg.h ...) and points them all here. What the pulse hardware does
// with the library's queue is modelled in sim.cpp.
#include <stdint.h>
#include <stddef.h>

typedef int esp_err_t;
#define ESP_OK 0

// ---- pins ----
typedef int gpio_num_t;
typedef int gpio_drive_cap_t;
struct gpio_dev_t { int level[40]; };
extern gpio_dev_t GPIO;
void simPin(int pin, int level);
inline void gpio_ll_set_level(gpio_dev_t*, gpio_num_t pin, uint32_t level) { simPin(pin, (int)level); }
inline int gpio_ll_get_level(gpio_dev_t*, gpio_num_t pin) { return GPIO.level[pin]; }
inline esp_err_t gpio_get_drive_capability(gpio_num_t, gpio_drive_cap_t*) { return ESP_OK; }
inline void gpio_matrix_in(uint32_t, uint32_t, bool) {}
inline void gpio_iomux_in(uint32_t, uint32_t) {}
inline void gpio_matrix_out(uint32_t, uint32_t, bool, bool) {}

// ---- pulse counter: unit 7 counts the STEP pulses, forwards and backwards, and starts again at 0 at its limits ----
typedef enum { PCNT_UNIT_0, PCNT_UNIT_1, PCNT_UNIT_2, PCNT_UNIT_3, PCNT_UNIT_4, PCNT_UNIT_5, PCNT_UNIT_6, PCNT_UNIT_7 } pcnt_unit_t;
enum { PCNT_CHANNEL_0 = 0 };
enum { PCNT_MODE_KEEP = 0, PCNT_MODE_REVERSE = 1 };
enum { PCNT_COUNT_DIS = 0, PCNT_COUNT_INC = 1 };
#define PCNT_PIN_NOT_USED (-1)
enum { PCNT_SIG_CH0_IN0_IDX, PCNT_SIG_CH0_IN1_IDX, PCNT_SIG_CH0_IN2_IDX, PCNT_SIG_CH0_IN3_IDX, PCNT_SIG_CH0_IN4_IDX, PCNT_SIG_CH0_IN5_IDX,
       PCNT_SIG_CH0_IN6_IDX, PCNT_SIG_CH0_IN7_IDX, PCNT_CTRL_CH0_IN0_IDX, PCNT_CTRL_CH0_IN1_IDX, PCNT_CTRL_CH0_IN2_IDX, PCNT_CTRL_CH0_IN3_IDX,
       PCNT_CTRL_CH0_IN4_IDX, PCNT_CTRL_CH0_IN5_IDX, PCNT_CTRL_CH0_IN6_IDX, PCNT_CTRL_CH0_IN7_IDX };
struct pcnt_config_t {
  int pulse_gpio_num, ctrl_gpio_num, lctrl_mode, hctrl_mode, pos_mode, neg_mode;
  int16_t counter_h_lim, counter_l_lim;
  pcnt_unit_t unit;
  int channel;
};
struct pcnt_dev_t {
  struct { struct { int thr_h_lim_en, thr_l_lim_en; } conf0; struct { int cnt_h_lim, cnt_l_lim; } conf2; int ctrlPin, lctrl, hctrl; } conf_unit[8];
  struct { int16_t cnt_val; } cnt_unit[8];
};
extern pcnt_dev_t PCNT;
inline esp_err_t pcnt_unit_config(const pcnt_config_t* c) {
  auto& u = PCNT.conf_unit[c->unit];
  u.conf2.cnt_h_lim = c->counter_h_lim; u.conf2.cnt_l_lim = c->counter_l_lim;
  u.ctrlPin = c->ctrl_gpio_num; u.lctrl = c->lctrl_mode; u.hctrl = c->hctrl_mode;
  return ESP_OK;
}
inline esp_err_t pcnt_counter_clear(pcnt_unit_t u) { PCNT.cnt_unit[u].cnt_val = 0; return ESP_OK; }
inline esp_err_t pcnt_counter_resume(pcnt_unit_t) { return ESP_OK; }

// ---- other hardware the library could use but this firmware does not ----
typedef int rmt_channel_t;

// ---- its task: "every 4 ms, refill the queue". The simulator calls it (sim.cpp) ----
typedef uint32_t TickType_t;
#define portTICK_PERIOD_MS 1
#define configMAX_PRIORITIES 25
void simStartTask(void* engine);
inline int xTaskCreate(void (*)(void*), const char*, uint32_t, void* arg, unsigned, void*) { simStartTask(arg); return 1; }
inline int xTaskCreatePinnedToCore(void (*)(void*), const char*, uint32_t, void* arg, unsigned, void*, int) { simStartTask(arg); return 1; }
inline void vTaskDelay(TickType_t) {}
