#include <stdbool.h>

#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// The pin of the light. Many ESP32 boards have a blue one on GPIO 2.
#define LIGHT_PIN GPIO_NUM_2
// How long the light is on, and then off.
#define HALF_PERIOD_MS 500

void app_main(void) {
  gpio_reset_pin(LIGHT_PIN);
  gpio_set_direction(LIGHT_PIN, GPIO_MODE_OUTPUT);
  for (bool on = true;; on = !on) {
    gpio_set_level(LIGHT_PIN, on);
    vTaskDelay(pdMS_TO_TICKS(HALF_PERIOD_MS));
  }
}
