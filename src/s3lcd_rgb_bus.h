#pragma once

#include "esp_idf_version.h"
#include "soc/soc_caps.h"

#if SOC_LCD_RGB_SUPPORTED && ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 3, 0)
#define S3LCD_HAS_RGB 1
#include "esp_lcd_panel_rgb.h"
#include "py/runtime.h"

typedef struct {
    mp_obj_base_t base;
    esp_lcd_rgb_panel_config_t config;
    uint32_t bounce_buffer_lines;
    bool zero_copy;
    bool dirty_tracking;
} s3lcd_rgb_bus_obj_t;

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

#include "s3lcd_copy.h"

typedef struct {
    void *fb[2];
    QueueHandle_t vsync;
    int64_t guard_us;
    int64_t safe_after_us;
    unsigned back;
} s3lcd_rgb_buffers_t;

esp_err_t s3lcd_rgb_buffers_init(s3lcd_rgb_buffers_t *buffers, esp_lcd_panel_handle_t panel,
    const esp_lcd_rgb_timing_t *timing, uint32_t bounce_lines);
void s3lcd_rgb_buffers_deinit(s3lcd_rgb_buffers_t *buffers);
esp_err_t s3lcd_rgb_present(s3lcd_rgb_buffers_t *buffers, s3lcd_copy_t *copy,
    esp_lcd_panel_handle_t panel,
    const uint16_t *pixels, int width, int height, unsigned rotation);

extern const mp_obj_type_t s3lcd_rgb_bus_type;
#endif
