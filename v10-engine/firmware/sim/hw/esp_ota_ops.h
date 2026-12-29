#pragma once
// Simulator stand-in for the ESP-IDF firmware-slot functions.
#include "sim_world.h"
#include "esp32_parts.h"
typedef enum { ESP_OTA_IMG_NEW = 0, ESP_OTA_IMG_PENDING_VERIFY = 1, ESP_OTA_IMG_VALID = 2, ESP_OTA_IMG_UNDEFINED = -1 } esp_ota_img_states_t;
struct esp_partition_t { char label[17]; };
inline const esp_partition_t* esp_ota_get_running_partition() { static esp_partition_t p = {"app0"}; return &p; }
inline esp_err_t esp_ota_get_state_partition(const esp_partition_t*, esp_ota_img_states_t* s) {
  *s = sim::W.otaState == 1 ? ESP_OTA_IMG_PENDING_VERIFY : ESP_OTA_IMG_VALID; return ESP_OK; }
inline esp_err_t esp_ota_mark_app_valid_cancel_rollback() {   // writes the slot table: always a sector erase
  if (sim::W.eraseMs > 0) sim::flashErase();
  sim::W.otaState = 0; sim::W.otaConfirmed = true; return ESP_OK; }
