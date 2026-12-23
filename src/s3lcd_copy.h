#pragma once

#include <stdbool.h>
#include <stddef.h>
#include "esp_err.h"
#include "esp_idf_version.h"
#include "freertos/FreeRTOS.h"

#if CONFIG_IDF_TARGET_ESP32S3 && ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 5, 0)
#define S3LCD_GDMA 1
#include "esp_async_memcpy.h"
#include "freertos/semphr.h"
#endif

typedef struct {
#if S3LCD_GDMA
    async_memcpy_handle_t copier;
    SemaphoreHandle_t copy_done;
#endif
} s3lcd_copy_t;

bool s3lcd_copy_prepare(s3lcd_copy_t *engine, const void *src, size_t bytes);
bool s3lcd_copy(void *context, void *dst, const void *src, size_t bytes);
// Call during(arg) only after GDMA accepts the copy. It may read src but
// must not raise or touch dst. CPU fallback skips the callback.
bool s3lcd_copy_overlap(s3lcd_copy_t *engine, void *dst, const void *src, size_t bytes,
    void (*during)(void *), void *arg);
esp_err_t s3lcd_copy_deinit(s3lcd_copy_t *engine);
