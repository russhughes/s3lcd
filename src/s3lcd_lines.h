// Shared with the other s3lcd port. MIT license, see s3lcd.c.
#pragma once

// Include after the port-specific set_pixel() and fill_rect_pixels().
static int mod(int64_t x, int m) {
    int r = x % m;
    return r < 0 ? r + m : r;
}

// Only narrow a coordinate after clipping or wrapping it to the display.
static int screen_coord(int64_t value, int limit, bool wrap) {
    if (value >= 0 && value < limit) {
        return value;
    }
    return wrap ? mod(value, limit) : -1;
}

static void plot_pixel(s3lcd_obj_t *self, int64_t x, int64_t y, uint16_t color, uint8_t alpha) {
    int px = screen_coord(x, self->width, self->options & OPTIONS_WRAP_H);
    int py = screen_coord(y, self->height, self->options & OPTIONS_WRAP_V);
    if (px >= 0 && py >= 0) {
        set_pixel(self, px, py, color, alpha);
    }
}

// Multiple strokes can cover a pixel even across pen lifts. Track actual
// screen pixels so clipped, wrapped and closed glyphs blend only once.
typedef struct {
    uint8_t *bits;
    int x, y, stride;
} glyph_coverage_t;

static inline void cover_pixel(s3lcd_obj_t *self, glyph_coverage_t *coverage,
    int x, int y, uint16_t color, uint8_t alpha) {
    // Unfold pixels on the far side of a wrapped glyph into its local mask.
    int dx = x - coverage->x, dy = y - coverage->y;
    if (dx < 0) dx += self->width;
    if (dy < 0) dy += self->height;
    size_t bit = (size_t)dy * coverage->stride + dx;
    uint8_t *byte = &coverage->bits[bit >> 3];
    uint8_t mask = 1u << (bit & 7);
    if (!(*byte & mask)) {
        *byte |= mask;
        set_pixel(self, x, y, color, alpha);
    }
}

// Clip before adding the length. Wrapped runs are split at the panel edges.
static void draw_span(s3lcd_obj_t *self, bool vertical, int64_t start, int64_t fixed,
    int64_t length, uint16_t color, uint8_t alpha, glyph_coverage_t *coverage) {
    if (length <= 0 || !alpha) {
        return;
    }
    int limit = vertical ? self->height : self->width;
    int cross = screen_coord(fixed, vertical ? self->width : self->height,
        self->options & (vertical ? OPTIONS_WRAP_H : OPTIONS_WRAP_V));
    if (cross < 0) {
        return;
    }
    if (self->options & (vertical ? OPTIONS_WRAP_V : OPTIONS_WRAP_H)) {
        start = mod(start, limit);
        // Repainting the same color converges after at most 63 changes
        // per RGB565 channel. Opaque pixels only need one pass.
        length = MIN(length, (alpha == 255 || coverage ? 1 : 63) * limit);
    } else {
        if (start >= limit || start <= -length) {
            return;
        }
        if (start < 0) {
            length += start;
            start = 0;
        }
        length = MIN(length, limit - start);
    }

    int pos = start;
    int remaining = length;
    while (remaining) {
        int run = MIN(remaining, limit - pos);
        if (coverage) {
            for (int i = pos; i < pos + run; ++i) {
                cover_pixel(self, coverage, vertical ? cross : i, vertical ? i : cross, color, alpha);
            }
        } else if (vertical) {
            fill_rect_pixels(self, cross, pos, 1, run, color, alpha);
        } else {
            fill_rect_pixels(self, pos, cross, run, 1, color, alpha);
        }
        remaining -= run;
        pos = 0;
    }
}

static inline void horizontal_line(s3lcd_obj_t *self, int64_t x, int64_t y, int64_t w, uint16_t color, uint8_t alpha) {
    draw_span(self, false, x, y, w, color, alpha, NULL);
}

static void vertical_line(s3lcd_obj_t *self, int64_t x, int64_t y, int64_t h, uint16_t color, uint8_t alpha) {
    draw_span(self, true, y, x, h, color, alpha, NULL);
}

// Endpoints are signed 32-bit coordinates or offsets with a shared
// translation. Their difference fits uint32_t even when the sum is wide.
static uint32_t axis_distance(int64_t a, int64_t b) {
    return a < b ? (uint32_t)b - (uint32_t)a : (uint32_t)a - (uint32_t)b;
}

// Coordinates along the major axis increase from first through last.
// 'other' and 'error' track the minor coordinate and Bresenham phase.
typedef struct {
    int64_t first, last, other;
    uint32_t error;
} line_cursor_t;

static inline bool clip_line_axis(line_cursor_t *p, int limit, uint32_t major, uint32_t minor, int step) {
    if (p->last < 0 || p->first >= limit) return false;
    p->last = MIN(p->last, limit - 1);
    if (p->first >= 0) return true;

    // Preserve the original error when skipping pixels before the viewport.
    uint64_t phase = (uint64_t)axis_distance(p->first, 0) * minor + (major - 1) / 2;
    uint32_t advances = phase / major;
    p->other = step > 0 ? p->other + advances : p->other - advances;
    p->error = major - 1 - phase % major;
    p->first = 0;
    return true;
}

// Only skip a shared vertex that survived clipping. Sorting the endpoints
// may have put the original start at either end of the visible interval.
static inline bool skip_line_origin(line_cursor_t *p, int64_t origin, uint32_t major, uint32_t minor, int step) {
    if (origin != p->first && origin != p->last) return true;
    if (p->first == p->last) return false;
    if (origin == p->last) {
        --p->last;
    } else {
        ++p->first;
        if (p->error < minor) {
            p->other += step;
            p->error += major - minor;
        } else {
            p->error -= minor;
        }
    }
    return true;
}

// Visible endpoints bound every intermediate pixel, so 32-bit math is sufficient.
static void visible_line(s3lcd_obj_t *self, int x0, int y0, int x1, int y1,
    uint16_t color, uint8_t alpha, bool skip_start, glyph_coverage_t *coverage) {
    int dx = abs(x1 - x0), dy = abs(y1 - y0);
    bool steep = dy > dx;
    int major = steep ? dy : dx, minor = steep ? dx : dy;
    int first = steep ? y0 : x0, last = steep ? y1 : x1;
    int cross = steep ? x0 : y0, end = steep ? x1 : y1;
    bool reverse = first > last;
    int pos = reverse ? last : first;
    int stop = reverse ? first - skip_start : last;
    int step = (reverse ? cross > end : end > cross) ? 1 : -1;
    if (reverse) cross = end;
    int begin = pos + (skip_start && !reverse);
    int error = major / 2;
    // Glyph coverage already needs a per-pixel visit. Near-diagonal
    // lines also have little to gain from grouping one- or two-pixel runs.
    if (coverage || minor * 2 >= major) {
        for (; pos <= stop; ++pos) {
            if (pos >= begin) {
                int x = steep ? cross : pos, y = steep ? pos : cross;
                if (coverage) cover_pixel(self, coverage, x, y, color, alpha);
                else set_pixel(self, x, y, color, alpha);
            }
            error -= minor;
            if (error < 0) {
                error += major;
                cross += step;
            }
        }
        return;
    }
    // Skip straight to the last pixel before the minor coordinate changes.
    while (pos <= stop) {
        int run = minor ? MIN(error / minor, stop - pos) : stop - pos;
        pos += run;
        error -= (run + 1) * minor;
        int n = pos - begin + 1;
        int x = steep ? cross : begin, y = steep ? begin : cross;
        if (n == 1) {
            set_pixel(self, x, y, color, alpha);
        } else if (n > 1) {
            fill_rect_pixels(self, x, y, steep ? 1 : n, steep ? n : 1, color, alpha);
        }
        error += major;
        cross += step;
        begin = ++pos;
    }
}

static void line_segment(s3lcd_obj_t *self, int64_t x0, int64_t y0, int64_t x1, int64_t y1,
    uint16_t color, uint8_t alpha, bool skip_start, glyph_coverage_t *coverage) {
    if (!alpha) {
        return;
    }
    if ((uint64_t)x0 < self->width && (uint64_t)x1 < self->width &&
        (uint64_t)y0 < self->height && (uint64_t)y1 < self->height) {
        visible_line(self, x0, y0, x1, y1, color, alpha, skip_start, coverage);
        return;
    }
    uint32_t dx = axis_distance(x0, x1), dy = axis_distance(y0, y1);
    bool steep = dy > dx;
    uint32_t major = steep ? dy : dx, minor = steep ? dx : dy;
    int64_t first = steep ? y0 : x0, last = steep ? y1 : x1;
    int64_t other = steep ? x0 : y0, end = steep ? x1 : y1;
    if (first > last) {
        first = steep ? y1 : x1;
        last = steep ? y0 : x0;
        other = steep ? x1 : y1;
        end = steep ? x0 : y0;
    }

    int limit = steep ? self->height : self->width;
    int cross_limit = steep ? self->width : self->height;
    if (!(self->options & (steep ? OPTIONS_WRAP_H : OPTIONS_WRAP_V)) &&
        (MAX(other, end) < 0 || MIN(other, end) >= cross_limit)) {
        return;
    }
    int step = other < end ? 1 : -1;
    line_cursor_t cursor = {first, last, other, major / 2};
    bool wrap = self->options & (steep ? OPTIONS_WRAP_V : OPTIONS_WRAP_H);
    if (!wrap && !clip_line_axis(&cursor, limit, major, minor, step)) return;
    if (skip_start && !skip_line_origin(&cursor, steep ? y0 : x0, major, minor, step)) return;

    if (!minor) {
        int64_t length = cursor.last - cursor.first + 1;
        draw_span(self, steep, cursor.first, cursor.other, length, color, alpha, coverage);
        return;
    }

    // Test the inclusive endpoint before incrementing, even at INT64_MAX.
    int64_t start = cursor.first;
    for (int64_t pos = cursor.first; ; ++pos) {
        if (cursor.error < minor || pos == cursor.last) {
            if (start == pos && !coverage) {
                plot_pixel(self, steep ? cursor.other : pos, steep ? pos : cursor.other, color, alpha);
            } else {
                draw_span(self, steep, start, cursor.other, pos - start + 1, color, alpha, coverage);
            }
            if (pos == cursor.last) {
                break;
            }
            start = pos + 1;
            cursor.other += step;
            cursor.error += major - minor;
        } else {
            cursor.error -= minor;
        }
    }
}

static void line(s3lcd_obj_t *self, int32_t x0, int32_t y0, int32_t x1, int32_t y1,
    uint16_t color, uint8_t alpha) {
    line_segment(self, x0, y0, x1, y1, color, alpha, false, NULL);
}
