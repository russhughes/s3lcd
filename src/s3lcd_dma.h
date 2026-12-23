#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

typedef enum {
    S3LCD_DMA_IDLE = 0,
    S3LCD_DMA_BUSY,
    S3LCD_DMA_FAULT,
} s3lcd_dma_state_t;

typedef struct {
    SemaphoreHandle_t done;
    TickType_t timeout;
    s3lcd_dma_state_t state;
} s3lcd_dma_t;

// Allow four times the wire time of a full block plus 100 ms for scheduling.
// Use 64-bit arithmetic and never request FreeRTOS's indefinite wait.
static inline TickType_t s3lcd_dma_timeout(size_t bytes, uint32_t hz, unsigned lanes) {
    uint64_t rate = (uint64_t)hz * lanes;
    uint64_t ticks = (configTICK_RATE_HZ + 9) / 10;
    if (rate) {
        ticks += ((uint64_t)bytes * 32 * configTICK_RATE_HZ + rate - 1) / rate;
    }
    return ticks < portMAX_DELAY ? (TickType_t)ticks : portMAX_DELAY - 1;
}

// Only the calling task changes state. The ISR signals completion, including
// when it runs before draw_bitmap returns or after a timeout.
static inline bool s3lcd_dma_wait(s3lcd_dma_t *dma) {
    if (dma->state == S3LCD_DMA_BUSY) {
        dma->state = xSemaphoreTake(dma->done, dma->timeout) == pdTRUE
            ? S3LCD_DMA_IDLE : S3LCD_DMA_FAULT;
    }
    return dma->state == S3LCD_DMA_IDLE;
}

// A late completion permits teardown only. Never treat it as completion of
// a subsequent transfer or free memory on an unconfirmed timeout.
static inline void s3lcd_dma_poll_late(s3lcd_dma_t *dma) {
    if (dma->state == S3LCD_DMA_FAULT && xSemaphoreTake(dma->done, 0) == pdTRUE) {
        dma->state = S3LCD_DMA_IDLE;
    }
}

// Map physical scan lines back into the logical framebuffer. Positive turns
// are clockwise. The logical stride for a quarter turn is the native height.
static inline void s3lcd_dma_rotate(uint16_t *dst, const uint16_t *fb, int width,
    int height, int y0, int rows, unsigned turn, bool swap) {
    int step = turn == 1 ? -height : turn == 2 ? -1 : height;
    for (int y = y0; y < y0 + rows; ++y) {
        int i;
        if (turn == 1) {
            i = (width - 1) * height + y;
        } else if (turn == 2) {
            i = (height - y) * width - 1;
        } else {
            i = height - 1 - y;
        }
        for (int x = 0; x < width; ++x, i += step) {
            uint16_t pixel = fb[i];
            *dst++ = swap ? __builtin_bswap16(pixel) : pixel;
        }
    }
}
