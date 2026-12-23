// Synchronous PSRAM copies. Panel transmission uses a separate DMA path.
#include "s3lcd_copy.h"
#include "esp_memory_utils.h"
#include "esp_attr.h"
#include <stdint.h>
#include <string.h>

#if S3LCD_GDMA
static bool IRAM_ATTR copy_done(async_memcpy_handle_t handle, async_memcpy_event_t *event, void *arg) {
    BaseType_t wake = pdFALSE;
    xSemaphoreGiveFromISR((SemaphoreHandle_t)arg, &wake);
    return wake == pdTRUE;
}

static bool copy_init(s3lcd_copy_t *engine) {
    if (engine->copier) {
        return true;
    }
    SemaphoreHandle_t done = xSemaphoreCreateBinary();
    if (!done) {
        return false;
    }
    async_memcpy_config_t config = { .backlog = 1, .dma_burst_size = 64 };
    async_memcpy_handle_t copier;
    if (esp_async_memcpy_install_gdma_ahb(&config, &copier) != ESP_OK) {
        vSemaphoreDelete(done);
        return false;
    }
    engine->copy_done = done;
    engine->copier = copier;
    return true;
}
#endif

esp_err_t s3lcd_copy_deinit(s3lcd_copy_t *engine) {
#if S3LCD_GDMA
    if (engine->copier) {
        esp_err_t err = esp_async_memcpy_uninstall(engine->copier);
        if (err != ESP_OK) {
            return err;
        }
        engine->copier = NULL;
        vSemaphoreDelete(engine->copy_done);
        engine->copy_done = NULL;
    }
#endif
    return ESP_OK;
}

bool s3lcd_copy_prepare(s3lcd_copy_t *engine, const void *src, size_t bytes) {
#if S3LCD_GDMA
    return bytes >= 16384 && esp_ptr_external_ram(src)
        && esp_ptr_external_ram((const uint8_t *)src + bytes - 1) && copy_init(engine);
#else
    return false;
#endif
}

bool s3lcd_copy(void *context, void *dst, const void *src, size_t bytes) {
    return s3lcd_copy_overlap(context, dst, src, bytes, NULL, NULL);
}

bool s3lcd_copy_overlap(s3lcd_copy_t *engine, void *dst, const void *src, size_t bytes,
    void (*during)(void *), void *arg) {
    uintptr_t d = (uintptr_t)dst, s = (uintptr_t)src;
    if ((d > s ? d - s : s - d) < bytes) {
        memmove(dst, src, bytes);
        return true;
    }
#if S3LCD_GDMA
    if (bytes && esp_ptr_external_ram(dst) && esp_ptr_external_ram((uint8_t *)dst + bytes - 1)
        && s3lcd_copy_prepare(engine, src, bytes)) {
        // GDMA accepts unaligned sources. Only invalidate complete destination
        // cache lines. Write the two CPU fragments after completion.
        size_t head = -d & 63;
        size_t bulk = (bytes - head) & ~(size_t)63;
        esp_err_t err = esp_async_memcpy(engine->copier, (uint8_t *)dst + head,
            (uint8_t *)src + head, bulk, copy_done, engine->copy_done);
        if (err == ESP_OK && during) {
            during(arg);
        }
        if (err == ESP_OK && xSemaphoreTake(engine->copy_done, pdMS_TO_TICKS(1500))) {
            memcpy(dst, src, head);
            size_t end = head + bulk;
            memcpy((uint8_t *)dst + end, (const uint8_t *)src + end, bytes - end);
            return true;
        }
        if (err != ESP_ERR_INVALID_ARG && err != ESP_ERR_NO_MEM) {
            // A Python buffer may be borrowed. Keep it rooted and the GIL
            // held until the ISR acknowledges or IDF confirms an idle channel.
            while (s3lcd_copy_deinit(engine) != ESP_OK) {
                if (xSemaphoreTake(engine->copy_done, pdMS_TO_TICKS(100))) {
                    break;
                }
            }
            return false;
        }
    }
#endif
    memcpy(dst, src, bytes);
    return true;
}
