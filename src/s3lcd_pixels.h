// Shared with the other s3lcd port. MIT license, see s3lcd.c.
#pragma once

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

static inline uint8_t blend_channel(uint8_t fg, uint8_t bg, uint8_t alpha) {
    // Exact round-to-nearest division by 255 for channel sums up to 63 * 255.
    unsigned weighted = fg * alpha + bg * (255 - alpha) + 128;
    return (weighted + (weighted >> 8)) >> 8;
}

static uint16_t alpha_blend_565(uint16_t fg, uint16_t bg, uint8_t alpha) {
    if (alpha == 0) {
        return bg;
    }

    if (alpha == 255) {
        return fg;
    }

    uint8_t r = blend_channel(fg >> 11, bg >> 11, alpha);
    uint8_t g = blend_channel((fg >> 5) & 0x3f, (bg >> 5) & 0x3f, alpha);
    uint8_t b = blend_channel(fg & 0x1f, bg & 0x1f, alpha);
    return (r << 11) | (g << 5) | b;
}

// Destination rectangle and corresponding offsets into the original source.
typedef struct {
    int x, y, w, h, sx, sy;
} pixel_clip_t;

static bool clip_pixels(pixel_clip_t *c, int width, int height, int x, int y, int w, int h) {
    // Reject disjoint rectangles before adding dimensions or negating an origin.
    if (w <= 0 || h <= 0 || x >= width || y >= height || x <= -w || y <= -h) {
        return false;
    }
    c->sx = x < 0 ? -x : 0;
    c->sy = y < 0 ? -y : 0;
    c->x = x + c->sx;
    c->y = y + c->sy;
    w -= c->sx;
    h -= c->sy;
    c->w = w < width - c->x ? w : width - c->x;
    c->h = h < height - c->y ? h : height - c->y;
    return true;
}

static void copy_pixels(uint16_t *fb, int stride, const uint8_t *src, int width,
    const pixel_clip_t *c, uint8_t alpha) {
    for (int row = 0; row < c->h; row++) {
        uint16_t *dst = fb + (c->y + row) * stride + c->x;
        const uint8_t *line = src + 2 * ((size_t)(c->sy + row) * width + c->sx);
        if (alpha == 255) {
            memcpy(dst, line, c->w * sizeof(*dst));
        } else {
            for (int i = 0; i < c->w; i++) {
                uint16_t color;
                memcpy(&color, line + 2 * i, sizeof(color));
                dst[i] = alpha_blend_565(color, dst[i], alpha);
            }
        }
    }
}

static bool bitarray_fits(size_t bytes, int width, size_t capacity) {
    if (width <= 0) {
        return false;
    }
    size_t stride = ((size_t)width + 7) / 8;
    size_t rows = bytes / stride;
    size_t pixels = capacity / 2;
    // A partial last row contributes eight pixels for every remaining byte.
    return rows <= pixels / width && (bytes % stride) <= (pixels - rows * width) / 8;
}

static bool scroll_pixels(uint16_t *fb, int width, int height, int dx, int dy,
    bool paint, uint16_t fill) {
    if (!dx && !dy) {
        return false;
    }
    pixel_clip_t c;
    if (!clip_pixels(&c, width, height, dx, dy, width, height)) {
        if (!paint) {
            return false;
        }
        for (size_t i = 0; i < (size_t)width * height; i++) {
            fb[i] = fill;
        }
        return true;
    }
    // Copy bottom-up when moving down. On the S3, aligned RGB565 loads
    // and stores in PSRAM are faster than a ROM memmove per row.
    for (int i = 0; i < c.h; i++) {
        int row = dy > 0 ? c.h - 1 - i : i;
        uint16_t *dst = fb + (c.y + row) * width;
        const uint16_t *src = fb + (c.sy + row) * width + c.sx;
        // Moving right can overwrite unread pixels in the same row.
        if (dx > 0) {
            for (int x = c.w - 1; x >= 0; x--) {
                dst[c.x + x] = src[x];
            }
        } else {
            for (int x = 0; x < c.w; x++) {
                dst[x] = src[x];
            }
        }
        if (paint) {
            int start = dx > 0 ? 0 : c.w;
            for (int x = start; x < start + width - c.w; x++) {
                dst[x] = fill;
            }
        }
    }
    if (paint) {
        uint16_t *strip = fb + (dy > 0 ? 0 : c.h * width);
        for (size_t i = 0; i < (size_t)(height - c.h) * width; i++) {
            strip[i] = fill;
        }
    }
    return true;
}

// The two surfaces must be distinct. The callback must complete the copy
// before returning true. On timeout, leave the destination untouched by the CPU.
typedef bool (*scroll_copy_fn)(void *context, void *dst, const void *src, size_t bytes);

static inline void scroll_edge(uint16_t *dst, const uint16_t *front, size_t count,
    bool paint, uint16_t fill) {
    if (paint) {
        for (size_t i = 0; i < count; i++) {
            dst[i] = fill;
        }
    } else {
        memcpy(dst, front, count * sizeof(*dst));
    }
}

static inline bool scroll_from_front(uint16_t *dst, const uint16_t *front,
    int width, int height, int dx, int dy, bool paint, uint16_t fill,
    scroll_copy_fn copy, void *context) {
    pixel_clip_t c;
    size_t size = (size_t)width * height;
    if (!clip_pixels(&c, width, height, dx, dy, width, height)) {
        scroll_edge(dst, front, size, paint, fill);
        return true;
    }

    // One linear translation covers all overlapping rows. The exposed
    // columns between rows contain wrapped pixels until the edge pass.
    size_t first = c.y * width + c.x;
    size_t from = c.sy * width + c.sx;
    size_t count = (c.h - 1) * width + c.w;
    if (!copy(context, dst + first, front + from, count * sizeof(*dst))) {
        return false;
    }

    if (dy) {
        size_t start = dy > 0 ? 0 : (size_t)c.h * width;
        scroll_edge(dst + start, front + start, size - (size_t)c.h * width, paint, fill);
    }
    if (dx) {
        size_t start = c.y * width + (dx > 0 ? 0 : c.w);
        for (int row = 0; row < c.h; row++, start += width) {
            scroll_edge(dst + start, front + start, width - c.w, paint, fill);
        }
    }
    return true;
}

// Font and sprite data are packed MSB first, without row padding.
static inline uint8_t packed_pixel(const uint8_t *data, size_t bit, int bpp) {
    uint8_t value = 0;
    for (int i = 0; i < bpp; i++, bit++) {
        value = (value << 1) | ((data[bit / 8] >> (7 - bit % 8)) & 1);
    }
    return value;
}

static void glyph_pixels(uint16_t *fb, int stride, const pixel_clip_t *c, const uint8_t *data,
    int width, size_t offset, int bpp, int fg, int bg, uint8_t alpha) {
    for (int row = 0; row < c->h; row++) {
        uint16_t *dst = fb + (c->y + row) * stride + c->x;
        size_t bit = offset + ((size_t)(c->sy + row) * width + c->sx) * bpp;
        for (int i = 0; i < c->w; i++, bit += bpp) {
            int color = packed_pixel(data, bit, bpp) ? fg : bg;
            if (color != -1) {
                dst[i] = alpha_blend_565(color, dst[i], alpha);
            }
        }
    }
}
