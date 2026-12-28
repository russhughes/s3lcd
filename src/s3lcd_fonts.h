// Shared with the other s3lcd port. MIT license, see s3lcd.c.
#pragma once

static mp_obj_dict_t *font_dict(mp_obj_t obj) {
    if (!mp_obj_is_type(obj, &mp_type_module)) {
        mp_raise_TypeError(MP_ERROR_TEXT("expected font module"));
    }
    mp_obj_module_t *font = MP_OBJ_TO_PTR(obj);
    return font->globals;
}

typedef struct {
    mp_buffer_info_t index;
    mp_buffer_info_t data;
} hershey_font_t;

static void load_hershey_font(hershey_font_t *font, mp_obj_t obj) {
    mp_obj_dict_t *dict = font_dict(obj);
    mp_get_buffer_raise(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_INDEX)), &font->index, MP_BUFFER_READ);
    mp_get_buffer_raise(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_FONT)), &font->data, MP_BUFFER_READ);
}

// Each little-endian index points to a count, two bearings and count (x, y) pairs.
static const uint8_t *hershey_glyph(const hershey_font_t *font, unsigned char c) {
    size_t entry = (c - 32) * 2;
    if (entry + 2 > font->index.len) {
        mp_raise_ValueError(MP_ERROR_TEXT("short vector font index"));
    }
    const uint8_t *index = font->index.buf;
    size_t offset = index[entry] | ((size_t)index[entry + 1] << 8);
    if (offset + 3 > font->data.len) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid vector glyph offset"));
    }
    const uint8_t *glyph = (const uint8_t *)font->data.buf + offset;
    if (offset + 3 + 2 * glyph[0] > font->data.len) {
        mp_raise_ValueError(MP_ERROR_TEXT("short vector glyph data"));
    }
    return glyph;
}

// Store a wrapped interval as one contiguous run starting at its first
// screen coordinate. A glyph spanning a whole axis visits each pixel once.
static int glyph_axis(int64_t a, int64_t b, int limit, bool wrap, int *origin) {
    int64_t lo = MIN(a, b), hi = MAX(a, b);
    if (wrap) {
        if (hi - lo >= limit - 1) {
            *origin = 0;
            return limit;
        }
        *origin = screen_coord(lo, limit, true);
    } else {
        lo = MAX(0, lo);
        hi = MIN(limit - 1, hi);
        if (lo > hi) return 0;
        *origin = lo;
    }
    return hi - lo + 1;
}

static size_t glyph_bounds(s3lcd_obj_t *self, const uint8_t *glyph, float scale,
    int64_t x, int64_t y, glyph_coverage_t *coverage) {
    int min_x = 255, max_x = 0, min_y = 255, max_y = 0;
    for (int i = 0; i < glyph[0]; ++i) {
        const uint8_t *pair = glyph + 3 + 2 * i;
        if (pair[0] == ' ') continue;
        min_x = MIN(min_x, pair[0]);
        max_x = MAX(max_x, pair[0]);
        min_y = MIN(min_y, pair[1]);
        max_y = MAX(max_y, pair[1]);
    }
    if (min_x > max_x) return 0;
    int64_t left = x + (int)roundf(scale * (min_x - glyph[1]));
    int64_t right = x + (int)roundf(scale * (max_x - glyph[1]));
    int64_t top = y + (int)roundf(scale * (min_y - 0x52));
    int64_t bottom = y + (int)roundf(scale * (max_y - 0x52));
    coverage->stride = glyph_axis(left, right, self->width, self->options & OPTIONS_WRAP_H, &coverage->x);
    int rows = glyph_axis(top, bottom, self->height, self->options & OPTIONS_WRAP_V, &coverage->y);
    return ((size_t)coverage->stride * rows + 7) / 8;
}

// A character code uses caller-owned storage. Strings remain owned by MicroPython.
static const char *vector_text(mp_obj_t text, char single[2]) {
    if (!mp_obj_is_int(text)) return mp_obj_str_get_str(text);
    single[0] = mp_obj_get_int(text) & 0xff;
    single[1] = 0;
    return single;
}

// Match ESP32-S3 precision in both glyph coordinates and pen advances.
static float vector_scale(mp_obj_t value) {
    float scale = 1;
    if (mp_obj_is_float(value)) scale = (float)mp_obj_float_get(value);
    else if (mp_obj_is_int(value)) scale = (float)mp_obj_get_int(value);
    if (!isfinite(scale)) mp_raise_ValueError(MP_ERROR_TEXT("non-finite vector scale"));
    // A glyph delta spans at most two unsigned byte values. Check once per call.
    if (fabsf(scale) > INT32_MAX / UINT8_MAX) {
        mp_raise_msg(&mp_type_OverflowError, MP_ERROR_TEXT("vector scale too large"));
    }
    return scale;
}

static float vector_advance(float advance, float scale) {
    float pixels = roundf(advance * scale);
    // INT32_MAX rounds up to 2^31 in single precision.
    if (pixels < -0x1p31f || pixels >= 0x1p31f) {
        mp_raise_msg(&mp_type_OverflowError, MP_ERROR_TEXT("vector advance too large"));
    }
    return pixels;
}

static void draw_vector_glyph(s3lcd_obj_t *self, const uint8_t *glyph, int64_t x, int64_t y,
    uint16_t color, float scale, uint8_t alpha) {
    if (!alpha) return;
    uint8_t local_bits[128];
    glyph_coverage_t coverage;
    size_t bytes = 0;
    if (alpha != 255) {
        bytes = glyph_bounds(self, glyph, scale, x, y, &coverage);
        if (!bytes) return;
        coverage.bits = bytes <= sizeof(local_bits) ? local_bits : m_new(uint8_t, bytes);
        memset(coverage.bits, 0, bytes);
    }

    bool pen_up = true;
    int64_t prev_x = x, prev_y = y;
    for (int i = 0; i < glyph[0]; ++i) {
        const uint8_t *pair = glyph + 3 + 2 * i;
        if (pair[0] == ' ') {
            pen_up = true;
            continue;
        }
        int64_t next_x = x + (int)roundf(scale * (pair[0] - glyph[1]));
        int64_t next_y = y + (int)roundf(scale * (pair[1] - 0x52));
        if (!pen_up) {
            line_segment(self, prev_x, prev_y, next_x, next_y, color, alpha, false,
                bytes ? &coverage : NULL);
        }
        prev_x = next_x;
        prev_y = next_y;
        pen_up = false;
    }
    if (bytes > sizeof(local_bits)) m_del(uint8_t, coverage.bits, bytes);
}

// Both drawing and measuring use the first matching Unicode character.
static size_t font_map_index(const byte *map, size_t length, unichar ch) {
    size_t index = 0;
    for (const byte *p = map; p < map + length; p = utf8_next_char(p)) {
        if (utf8_get_char(p) == ch) return index;
        ++index;
    }
    return SIZE_MAX;
}
