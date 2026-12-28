#pragma once

#include <stdint.h>
#include <string.h>

// One bit per 16x16 tile, packed across row boundaries.
#define S3LCD_TILE 16

static inline unsigned tile_count(unsigned pixels) {
    return (pixels + S3LCD_TILE - 1) / S3LCD_TILE;
}

static inline size_t dirty_bytes(unsigned width, unsigned height) {
    return (tile_count(width) * tile_count(height) + 7) / 8;
}

static __attribute__((noinline)) void dirty_mark(uint8_t *bits, int width, int height, int x, int y, int w, int h) {
    if (!bits || w <= 0 || h <= 0 || x >= width || y >= height || x <= -w || y <= -h) {
        return;
    }
    int right = x + (w > width - x ? width - x : w);
    int bottom = y + (h > height - y ? height - y : h);
    if (x <= 0 && y <= 0 && right == width && bottom == height) {
        memset(bits, 0xff, dirty_bytes(width, height));
        return;
    }
    unsigned cols = tile_count(width);
    unsigned first = x < 0 ? 0 : x / S3LCD_TILE;
    unsigned last = tile_count(right);
    for (unsigned row = y < 0 ? 0 : y / S3LCD_TILE; row < tile_count(bottom); ++row) {
        for (unsigned col = first; col < last; ++col) {
            unsigned bit = row * cols + col;
            bits[bit >> 3] |= 1u << (bit & 7);
        }
    }
}

static inline int tile_dirty(const uint8_t *bits, unsigned bit) {
    return bits[bit >> 3] & (1u << (bit & 7));
}

// After VSYNC, bring the newly available drawing surface up to date.
static inline void dirty_sync(uint8_t *bits, uint16_t *dst, const uint16_t *src,
    unsigned width, unsigned height) {
    unsigned cols = tile_count(width);
    for (unsigned y = 0, base = 0; y < height; y += S3LCD_TILE, base += cols) {
        unsigned rows = height - y < S3LCD_TILE ? height - y : S3LCD_TILE;
        unsigned col = 0;
        while (col < cols) {
            if (!tile_dirty(bits, base + col)) {
                ++col;
                continue;
            }
            unsigned left = col * S3LCD_TILE;
            do {
                ++col;
            } while (col < cols && tile_dirty(bits, base + col));
            unsigned right = col == cols ? width : col * S3LCD_TILE;
            unsigned offset = y * width + left;
            if (right - left == width) {
                memcpy(dst + offset, src + offset, rows * width * sizeof(*src));
            } else {
                for (unsigned i = 0; i < rows; ++i, offset += width) {
                    memcpy(dst + offset, src + offset, (right - left) * sizeof(*src));
                }
            }
        }
    }
    memset(bits, 0, dirty_bytes(width, height));
}
