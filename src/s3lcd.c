/*
 * Modifications and additions Copyright (c) 2020-2023 Russ Hughes
 *
 * This file licensed under the MIT License and incorporates work covered by
 * the following copyright and permission notice:
 *
 * The MIT License (MIT)
 *
 * Copyright (c) 2019 Ivan Belokobylskiy
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 */

#include <stdlib.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "esp_err.h"
#include "esp_log.h"

#include "esp_lcd_panel_commands.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_vendor.h"
#include "esp_lcd_panel_ops.h"
#include "soc/soc_caps.h"
#include "driver/gpio.h"
#include "driver/dedic_gpio.h"

#include "py/nlr.h"
#include "py/obj.h"
#include "py/objstr.h"
#include "py/objmodule.h"
#include "py/runtime.h"
#include "py/mperrno.h"
#include "py/builtin.h"
#include "py/mphal.h"

// Fix for MicroPython > 1.21 https://github.com/ricksorensen
#if MICROPY_VERSION_MAJOR >= 1 && MICROPY_VERSION_MINOR > 21
#include "extmod/modmachine.h"
#else
#include "extmod/machine_spi.h"
#endif

#include "mpfile.h"
#include "extmod/vfs.h"
#include "s3lcd.h"
#include "s3lcd_pixels.h"
#if S3LCD_HAS_RGB
#include "s3lcd_dirty.h"
#define MARK_DIRTY(self, x, y, w, h) dirty_mark((self)->dirty_tiles, (self)->width, (self)->height, x, y, w, h)
#else
#define MARK_DIRTY(self, x, y, w, h) ((void)0)
#endif
#include "s3lcd_i80_bus.h"
#include "s3lcd_spi_bus.h"
#include "esp_lcd_panel_io_interface.h"

#include "jpg/tjpgd565.h"

#include "png/pngle.h"
#include "pngenc/pngenc.h"

#define TAG "S3LCD"

#define _swap_bytes(val) (((val >> 8) | (val << 8)) & 0xFFFF)
#define mp_hal_delay_ms(delay) (mp_hal_delay_us(delay * 1000))

//
// Default s3lcd display orientation tables
// can be overridden during init()
//
// typedef struct _s3lcd_rotation_t {
//     uint16_t width;     // width of the display in this rotation
//     uint16_t height;    // height of the display in this rotation
//     uint16_t x_gap;     // gap on x axis, in pixels
//     uint16_t y_gap;     // gap on y axis, in pixels
//     bool swap_xy;       // set MADCTL_MV bit 0x20
//     bool mirror_x;      // set MADCTL MX bit 0x40
//     bool mirror_y;      // set MADCTL MY bit 0x80
// } s3lcd_rotation_t;
//
// { width, height, x_gap, y_gap, swap_xy, mirror_x, mirror_y }

s3lcd_rotation_t ROTATIONS_320x480[4] = {
    {320, 480, 0, 0, false, true,  false},
    {480, 320, 0, 0, true,  false, false},
    {320, 480, 0, 0, false, false, true},
    {480, 320, 0, 0, true,  true,  true}
};

s3lcd_rotation_t ROTATIONS_240x320[4] = {
    {240, 320, 0, 0, false, false, false},
    {320, 240, 0, 0, true,  true,  false},
    {240, 320, 0, 0, false, true,  true},
    {320, 240, 0, 0, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_170x320[4] = {
    {170, 320, 35, 0, false, false, false},
    {320, 170, 0, 35, true,  true,  false},
    {170, 320, 35, 0, false, true,  true},
    {320, 170, 0, 35, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_240x240[4] = {
    {240, 240, 0, 0, false, false, false},
    {240, 240, 0, 0, true,  true,  false},
    {240, 240, 0, 80, false, true,  true},
    {240, 240, 80, 0, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_135x240[4] = {
    {135, 240, 52, 40, false, false, false},
    {240, 135, 40, 53, true,  true,  false},
    {135, 240, 53, 40, false, true,  true},
    {240, 135, 40, 52, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_128x160[4] = {
    {128, 160, 0, 0, false, false, false},
    {160, 128, 0, 0, true,  true,  false},
    {128, 160, 0, 0, false, true,  true},
    {160, 128, 0, 0, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_80x160[4] = {
    {80, 160, 26, 1, false, false, false},
    {160, 80, 1, 26, true, true, false},
    {80, 160, 26, 1, false, true,  true},
    {160, 80, 1, 26, true,  false, true}
};

s3lcd_rotation_t ROTATIONS_128x128[4] = {
    {128, 128, 2, 1, false, false, false},
    {128, 128, 1, 2, true,  true,  false},
    {128, 128, 2, 3, false, true,  true},
    {128, 128, 3, 2, true,  false, true}
};

s3lcd_rotation_t *ROTATIONS[] = {
    ROTATIONS_240x320,              // default if no match
    ROTATIONS_320x480,
    ROTATIONS_170x320,
    ROTATIONS_240x240,
    ROTATIONS_135x240,
    ROTATIONS_128x160,
    ROTATIONS_80x160,
    ROTATIONS_128x128,
    NULL
};

static void s3lcd_print(const mp_print_t *print, mp_obj_t self_in, mp_print_kind_t kind) {
    (void)kind;
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    mp_printf(print, "<s3lcd width=%u, height=%u rotation=%u color_space=%u>", self->width, self->height, self->rotation, self->color_space);
}

// static int brightness(uint16_t color) {
//     uint8_t r = (color & 0xf800) >> 10;
//     uint8_t g = (color & 0x07e0) >> 4;
//     uint8_t b = (color & 0x001f) << 1;
//     return (int)sqrtf(r * .241 + g * .691 + b * .068);
// }

static uint16_t color565(uint8_t r, uint8_t g, uint8_t b) {
    return (uint16_t) ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | ((b & 0xF8) >> 3);
}

#define OPTIONAL_ARG(arg_num, arg_type, arg_obj_get, arg_name, arg_default) \
    arg_type arg_name = arg_default;                                        \
    if (n_args > arg_num) {                                                 \
        arg_name = arg_obj_get(args[arg_num]);                              \
    }                                                                       \

static void set_pixel(s3lcd_obj_t *self, uint16_t x, uint16_t y, uint16_t color, uint8_t alpha) {
    if ((x < self->width) && (y < self->height)) {
        #if S3LCD_HAS_RGB
        if (self->dirty_tiles) {
            unsigned bit = (y / S3LCD_TILE) * tile_count(self->width) + x / S3LCD_TILE;
            self->dirty_tiles[bit >> 3] |= 1u << (bit & 7);
        }
        #endif
        uint16_t *b = self->frame_buffer + y * self->width + x;
        if (alpha < 255) {
            color = alpha_blend_565(color, *b, alpha);
        }
        *b = color;
    }
}

static void _fill(s3lcd_obj_t *self, uint16_t color) {
    MARK_DIRTY(self, 0, 0, self->width, self->height);
    uint16_t *b = self->frame_buffer;
    for (size_t i = 0; i < self->width * self->height; ++i) {
        *b++ = color;
    }
}

static void fill_rect_pixels(s3lcd_obj_t *self, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint16_t color, uint8_t alpha) {

    if (x >= self->width || (y >= self->height)) {
        return;
    }

    if (x + w > self->width) {
        w = self->width - x;
    }
    if (y + h > self->height) {
        h = self->height - y;
    }

    MARK_DIRTY(self, x, y, w, h);
    uint16_t *b = self->frame_buffer + y * self->width + x;
    if (alpha == 255) {
        while (h--) {
            for (size_t ww = w; ww; --ww) {
                *b++ = color;
            }
            b += self->width - w;
        }
    } else {
        while (h--) {
            for (size_t ww = w; ww; --ww) {
                *b = alpha_blend_565(color, *b, alpha);
                b++;
            }
            b += self->width - w;
        }
    }
}

#include "s3lcd_lines.h"

// Native modules built against the original driver use 16-bit coordinates.
void draw_pixel(s3lcd_obj_t *self, int16_t x, int16_t y, uint16_t color, uint8_t alpha) {
    plot_pixel(self, x, y, color, alpha);
}

void fast_hline(s3lcd_obj_t *self, int16_t x, int16_t y, int16_t w, uint16_t color, uint8_t alpha) {
    horizontal_line(self, x, y, w, color, alpha);
}

///
/// .reset()
/// Reset a command-bus display. RGB panels raise NotImplementedError.
///

static void require_dma_idle(s3lcd_obj_t *self) {
    if (self->dma.state != S3LCD_DMA_IDLE) {
        mp_raise_OSError(self->dma.state == S3LCD_DMA_FAULT ? MP_ETIMEDOUT : MP_EBUSY);
    }
}

// A failed direct transfer may still own the drawing buffer. Invalidate
// access until deinit() can confirm the transfer is idle and release it.
static s3lcd_obj_t *drawing_display(mp_obj_t obj) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(obj);
    if (!self->frame_buffer) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("LCD drawing buffer unavailable"));
    }
    return self;
}

static void require_command_io(s3lcd_obj_t *self) {
    require_dma_idle(self);
    if (!self->io_handle) {
        mp_raise_msg(&mp_type_NotImplementedError, MP_ERROR_TEXT("LCD command bus unavailable"));
    }
}

static mp_obj_t s3lcd_reset(mp_obj_t self_in) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_command_io(self);
    esp_lcd_panel_reset(self->panel_handle);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(s3lcd_reset_obj, s3lcd_reset);

///
/// .inversion_mode(value)
/// Set inversion mode
/// required parameters:
/// -- value: True to enable inversion mode, False to disable.
///

static mp_obj_t s3lcd_inversion_mode(mp_obj_t self_in, mp_obj_t value) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_dma_idle(self);
    self->inversion_mode = mp_obj_is_true(value);
    esp_lcd_panel_invert_color(self->panel_handle, self->inversion_mode);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(s3lcd_inversion_mode_obj, s3lcd_inversion_mode);

///
/// .idle_mode(value)
/// Send the idle-mode command. RGB panels raise NotImplementedError.
/// required parameters:
/// -- value: True to enable idle mode, False to disable it.
///

static mp_obj_t s3lcd_idle_mode(mp_obj_t self_in, mp_obj_t value) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_command_io(self);
    if(mp_obj_is_true(value))
        esp_lcd_panel_io_tx_param(self->io_handle, ST77XX_IDLEON, NULL, 0);
    else
        esp_lcd_panel_io_tx_param(self->io_handle, ST77XX_IDLEOFF, NULL, 0);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(s3lcd_idle_mode_obj, s3lcd_idle_mode);

///
/// .fill_rect(x, y, w, h{, color, alpha})
/// Fill a rectangle with the given color.
/// required parameters:
/// -- x: x coordinate of the top left corner
/// -- y: y coordinate of the top left corner
/// -- w: width of the rectangle
/// -- h: height of the rectangle
/// optional parameters:
/// -- color: rectangle color (default WHITE)
/// -- alpha: rectangle opacity (default 255)
///

static mp_obj_t s3lcd_fill_rect(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t x = mp_obj_get_int(args[1]);
    mp_int_t y = mp_obj_get_int(args[2]);
    mp_int_t w = mp_obj_get_int(args[3]);
    mp_int_t h = mp_obj_get_int(args[4]);
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, alpha, 255)

    pixel_clip_t clip;
    if (clip_pixels(&clip, self->width, self->height, x, y, w, h)) {
        fill_rect_pixels(self, clip.x, clip.y, clip.w, clip.h, color, alpha);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_fill_rect_obj, 5, 7, s3lcd_fill_rect);


///
/// .clear({value})
/// Repeat the low byte of value in both bytes of each RGB565 pixel.
/// optional parameters:
/// -- value defaults to 0x00 (black)
///

static mp_obj_t s3lcd_clear(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    OPTIONAL_ARG(1, mp_int_t, mp_obj_get_int, color, BLACK)
    MARK_DIRTY(self, 0, 0, self->width, self->height);
    memset(self->frame_buffer, color & 0xff , self->frame_buffer_size);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_clear_obj, 1, 2, s3lcd_clear);


///
/// .fill({color, alpha})
/// Fill the screen with the given color. Alpha 0 leaves pixels unchanged.
/// optional parameters:
/// -- color defaults to BLACK
/// -- alpha defaults to 255
///

static mp_obj_t s3lcd_fill(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    OPTIONAL_ARG(1, mp_int_t, mp_obj_get_int, color, BLACK)
    OPTIONAL_ARG(2, uint8_t, mp_obj_get_int, alpha, 255)

    if (alpha == 255) {
        _fill(self, color);
    } else if (alpha) {
        fill_rect_pixels(self, 0, 0, self->width, self->height, color, alpha);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_fill_obj, 1, 3, s3lcd_fill);


///
/// .pixel(x, y{, color, alpha})
/// Draw a pixel at the given coordinates.
/// required parameters:
/// -- x: x coordinate of the pixel
/// -- y: y coordinate of the pixel
/// optional parameters:
/// -- color defaults to WHITE
/// -- alpha defaults to 255
///

static mp_obj_t s3lcd_pixel(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t x = mp_obj_get_int(args[1]);
    mp_int_t y = mp_obj_get_int(args[2]);
    OPTIONAL_ARG(3, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, alpha, 255)

    plot_pixel(self, x, y, color, alpha);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_pixel_obj, 3, 5, s3lcd_pixel);

///
/// .line(x0, y0, x1, y1{, color, alpha})
/// Draw a line from (x0, y0) to (x1, y1).
/// required parameters:
/// -- x0: x coordinate of the start of the line
/// -- y0: y coordinate of the start of the line
/// -- x1: x coordinate of the end of the line
/// -- y1: y coordinate of the end of the line
/// optional parameters:
/// -- color defaults to WHITE
/// -- alpha defaults to 255
///

static mp_obj_t s3lcd_line(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t x0 = mp_obj_get_int(args[1]);
    mp_int_t y0 = mp_obj_get_int(args[2]);
    mp_int_t x1 = mp_obj_get_int(args[3]);
    mp_int_t y1 = mp_obj_get_int(args[4]);
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, alpha, 255)

    line(self, x0, y0, x1, y1, color, alpha);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_line_obj, 5, 7, s3lcd_line);

// Keep decoded JPEG blocks and ordinary non-overlapping blits on the fast path.
static void blit_pixels(uint16_t *fb, int stride, const uint8_t *src, int width,
    const pixel_clip_t *c, uint8_t alpha) {
    const uint8_t *first = src + 2 * ((size_t)c->sy * width + c->sx);
    uint16_t *dst = fb + c->y * stride + c->x;
    size_t rows = c->h - 1;
    uintptr_t d = (uintptr_t)dst, s = (uintptr_t)first;
    if (d >= s ? d - s >= 2 * (rows * width + c->w) : s - d >= 2 * (rows * stride + c->w)) {
        copy_pixels(fb, stride, src, width, c, alpha);
        return;
    }

    if (width == stride) {
        // Equal strides give every pixel the same displacement.
        for (int i = 0; i < c->h; ++i) {
            int row = (d > s ? c->h - 1 - i : i) * stride;
            const uint8_t *line = first + 2 * row;
            if (alpha == 255) {
                memmove(dst + row, line, 2 * c->w);
            } else {
                for (int j = 0; j < c->w; ++j) {
                    int x = d > s ? c->w - 1 - j : j;
                    uint16_t color;
                    memcpy(&color, line + 2 * x, sizeof(color));
                    dst[row + x] = alpha_blend_565(color, dst[row + x], alpha);
                }
            }
        }
        return;
    }

    // Different strides can require both directions. Snapshot only visible pixels.
    size_t bytes = (size_t)c->w * c->h * 2;
    uint8_t *snapshot = m_malloc(bytes);
    for (int i = 0; i < c->h; ++i) {
        memcpy(snapshot + 2 * i * c->w, first + 2 * (size_t)i * width, 2 * c->w);
    }
    pixel_clip_t packed = *c;
    packed.sx = packed.sy = 0;
    copy_pixels(fb, stride, snapshot, c->w, &packed, alpha);
    m_free(snapshot);
}

static void blit_rgb565(s3lcd_obj_t *self, const mp_buffer_info_t *buf, int x, int y,
    int width, int height, uint8_t alpha) {
    if (width <= 0 || height <= 0 || (size_t)width > buf->len / 2 / height) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid dimensions or short RGB565 buffer"));
    }
    pixel_clip_t c;
    if (alpha && clip_pixels(&c, self->width, self->height, x, y, width, height)) {
        MARK_DIRTY(self, c.x, c.y, c.w, c.h);
        if (alpha == 255 && c.w == width && c.w == self->width) {
            if (!s3lcd_copy(&self->copy, self->frame_buffer + c.y * width,
                (const uint8_t *)buf->buf + (size_t)c.sy * width * 2, (size_t)c.h * width * 2)) {
                mp_raise_OSError(MP_ETIMEDOUT);
            }
        } else {
            blit_pixels(self->frame_buffer, self->width, buf->buf, width, &c, alpha);
        }
    }
}

///
/// .blit_buffer(buffer, x, y, width, height {,alpha})
/// Clip an RGB565 image to the screen. Supply the complete source, even when clipped.
/// required parameters:
/// -- buffer: a buffer object containing the image data
/// -- x: x coordinate of the top left corner of the image
/// -- y: y coordinate of the top left corner of the image
/// -- width: width of the image
/// -- height: height of the image
/// optional parameters:
/// -- alpha defaults to 255
///

static mp_obj_t s3lcd_blit_buffer(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_buffer_info_t buf_info;
    mp_get_buffer_raise(args[1], &buf_info, MP_BUFFER_READ);
    mp_int_t x = mp_obj_get_int(args[2]);
    mp_int_t y = mp_obj_get_int(args[3]);
    mp_int_t w = mp_obj_get_int(args[4]);
    mp_int_t h = mp_obj_get_int(args[5]);
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, alpha, 255)

    blit_rgb565(self, &buf_info, x, y, w, h, alpha);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_blit_buffer_obj, 6, 7, s3lcd_blit_buffer);

#include "s3lcd_fonts.h"

///
/// .draw(font, string|int, x, y {, color, scale, alpha})
/// Draw a string or a single character.
/// required parameters:
/// -- font: a font module
/// -- string: a string or a single character
/// -- x: x coordinate of the top left corner of the string
/// -- y: y coordinate of the top left corner of the string
/// optional parameters:
/// -- color defaults to WHITE
/// -- scale defaults to 1
/// -- alpha defaults to 255
///

static mp_obj_t s3lcd_draw(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    char single[2];
    const char *text = vector_text(args[2], single);
    mp_int_t x = mp_obj_get_int(args[3]);
    mp_int_t y = mp_obj_get_int(args[4]);
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(6, float, vector_scale, scale, 1)
    OPTIONAL_ARG(7, mp_int_t, mp_obj_get_int, alpha, 255)

    hershey_font_t font;
    load_hershey_font(&font, args[1]);
    // Only round when placing a glyph so fractional advances do not drift.
    float advance = 0;
    unsigned char c;
    while ((c = *text++)) {
        if (c < 32 || c > 127) continue;
        const uint8_t *glyph = hershey_glyph(&font, c);
        int64_t pos_x = (int64_t)x + (int32_t)vector_advance(advance, scale);
        draw_vector_glyph(self, glyph, pos_x, y, color, scale, alpha);
        advance += glyph[2] - glyph[1];
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_draw_obj, 5, 8, s3lcd_draw);

///
/// .draw_len(font, string|int {, scale})
/// Returns the width of the string in pixels if drawn with the given font and scale (default 1).
/// required parameters:
/// -- font: a font module
/// -- string: a string or a single character
/// optional parameters:
/// -- scale: scale of the string (default 1)
///

static mp_obj_t s3lcd_draw_len(size_t n_args, const mp_obj_t *args) {
    char single[2];
    const char *s = vector_text(args[2], single);
    OPTIONAL_ARG(3, float, vector_scale, scale, 1)
    hershey_font_t font;
    load_hershey_font(&font, args[1]);

    float print_width = 0;
    unsigned char c;
    while ((c = *s++)) {
        if (c >= 32 && c <= 127) {
            const uint8_t *glyph = hershey_glyph(&font, c);
            print_width += glyph[2] - glyph[1];
        }
    }
    return mp_obj_new_int_from_float(vector_advance(print_width, scale));
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_draw_len_obj, 3, 4, s3lcd_draw_len);

static void draw_glyph(s3lcd_obj_t *self, int x, int y, int width, int height,
    const uint8_t *data, size_t offset, int bpp, int fg, int bg, uint8_t alpha) {
    pixel_clip_t c;
    if (alpha && clip_pixels(&c, self->width, self->height, x, y, width, height)) {
        MARK_DIRTY(self, c.x, c.y, c.w, c.h);
        glyph_pixels(self->frame_buffer, self->width, &c, data, width, offset, bpp, fg, bg, alpha);
    }
}

static mp_obj_t dict_lookup(mp_obj_t self_in, mp_obj_t index) {
    mp_obj_dict_t *self = MP_OBJ_TO_PTR(self_in);
    mp_map_elem_t *elem = mp_map_lookup(&self->map, index, MP_MAP_LOOKUP);
    if (elem) {
        return elem->value;
    }
    return mp_const_none;
}

///
/// .write_len(font, string)
/// return the width in pixels of the string or character if written with a font.
/// required parameters:
/// -- font: a font module
/// -- string: a string or a single character
///

static mp_obj_t s3lcd_write_len(size_t n_args, const mp_obj_t *args) {
    mp_obj_dict_t *dict = font_dict(args[1]);
    mp_obj_t widths_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_WIDTHS));
    mp_buffer_info_t widths_bufinfo;
    mp_get_buffer_raise(widths_data_buff, &widths_bufinfo, MP_BUFFER_READ);
    const uint8_t *widths_data = widths_bufinfo.buf;

    size_t print_width = 0;

    mp_obj_t map_obj = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_MAP));
    size_t map_len, str_len;
    const byte *map_data = (const byte *)mp_obj_str_get_data(map_obj, &map_len);
    const byte *str_data = (const byte *)mp_obj_str_get_data(args[2], &str_len);
    const byte *s = str_data, *top = str_data + str_len;

    while (s < top) {
        unichar ch = utf8_get_char(s);
        s = utf8_next_char(s);

        size_t char_index = font_map_index(map_data, map_len, ch);
        if (char_index == SIZE_MAX) continue;
        if (char_index >= widths_bufinfo.len) {
            mp_raise_ValueError(MP_ERROR_TEXT("short font widths"));
        }
        print_width += widths_data[char_index];
    }
    return mp_obj_new_int(print_width);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_write_len_obj, 3, 3, s3lcd_write_len);

///
/// .write(font, s, x, y {, fg, bg, alpha})
/// Draw clipped glyphs and return the full advance, including clipped pixels.
/// required parameters:
/// -- font: a font module
/// -- s: a string or a single character
/// -- x: the x position of the string or character
/// -- y: the y position of the string or character
/// optional parameters:
/// -- fg: the foreground color of the string or character
/// -- bg: the background color of the string or character
/// -- alpha: opacity from 0 (unchanged) to 255 (opaque)
///

static mp_obj_t s3lcd_write(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_obj_dict_t *dict = font_dict(args[1]);

    mp_int_t x = mp_obj_get_int(args[3]);
    mp_int_t y = mp_obj_get_int(args[4]);
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, fg_color, WHITE)
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, bg_color, BLACK)
    OPTIONAL_ARG(7, mp_int_t, mp_obj_get_int, alpha, 255)

    const mp_int_t bpp = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_BPP)));
    const mp_int_t height = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_HEIGHT)));
    const mp_int_t offset_width = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_OFFSET_WIDTH)));

    mp_obj_t widths_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_WIDTHS));
    mp_buffer_info_t widths_bufinfo;
    mp_get_buffer_raise(widths_data_buff, &widths_bufinfo, MP_BUFFER_READ);
    const uint8_t *widths_data = widths_bufinfo.buf;

    mp_obj_t offsets_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_OFFSETS));
    mp_buffer_info_t offsets_bufinfo;
    mp_get_buffer_raise(offsets_data_buff, &offsets_bufinfo, MP_BUFFER_READ);
    const uint8_t *offsets_data = offsets_bufinfo.buf;

    mp_obj_t bitmaps_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_BITMAPS));
    mp_buffer_info_t bitmaps_bufinfo;
    mp_get_buffer_raise(bitmaps_data_buff, &bitmaps_bufinfo, MP_BUFFER_READ);
    if (offset_width < 1 || offset_width > 3 || height <= 0 || height > UINT16_MAX || bpp < 1 || bpp > 8) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid font dimensions"));
    }

    size_t print_width = 0;
    mp_obj_t map_obj = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_MAP));
    size_t map_len, str_len;
    const byte *map_data = (const byte *)mp_obj_str_get_data(map_obj, &map_len);
    const byte *str_data = (const byte *)mp_obj_str_get_data(args[2], &str_len);
    const byte *s = str_data, *top = str_data + str_len;
    while (s < top) {
        unichar ch = utf8_get_char(s);
        s = utf8_next_char(s);

        size_t char_index = font_map_index(map_data, map_len, ch);
        if (char_index == SIZE_MAX) continue;
        if (char_index >= widths_bufinfo.len || char_index >= offsets_bufinfo.len / offset_width) {
            mp_raise_ValueError(MP_ERROR_TEXT("short font table"));
        }
        int width = widths_data[char_index];
        size_t offset = 0;
        for (int i = 0; i < offset_width; i++) {
            offset = (offset << 8) | offsets_data[char_index * offset_width + i];
        }
        if ((offset + (size_t)width * height * bpp + 7) / 8 > bitmaps_bufinfo.len) {
            mp_raise_ValueError(MP_ERROR_TEXT("short glyph data"));
        }
        if (x < self->width) {
            draw_glyph(self, x, y, width, height, bitmaps_bufinfo.buf, offset,
                bpp, (uint16_t)fg_color, bg_color, alpha);
            x += width;
        }
        print_width += width;
    }
    return mp_obj_new_int(print_width);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_write_obj, 5, 8, s3lcd_write);

///
/// .bitmap(bitmap, x, y {, alpha})
/// required parameters:
/// -- bitmap: (RGB565 buffer, width, height). Supply the full source even when clipped.
/// -- x: x position
/// -- y: y position
/// optional parameters:
/// -- alpha: alpha value (0-255)
///

static mp_obj_t s3lcd_bitmap_from_tuple(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_obj_t *bitmap_tuple = NULL;
    size_t bitmap_tuple_len = 0;
    mp_obj_tuple_get(args[1], &bitmap_tuple_len, &bitmap_tuple);
    if (bitmap_tuple_len != 3) {
        mp_raise_ValueError(MP_ERROR_TEXT("bitmap tuple must have 3 elements"));
    }

    mp_int_t x = mp_obj_get_int(args[2]);
    mp_int_t y = mp_obj_get_int(args[3]);

    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(bitmap_tuple[0], &bufinfo, MP_BUFFER_READ);

    mp_int_t width = mp_obj_get_int(bitmap_tuple[1]);
    mp_int_t height = mp_obj_get_int(bitmap_tuple[2]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, alpha, 255)

    blit_rgb565(self, &bufinfo, x, y, width, height, alpha);
    return mp_const_none;
}

///
/// .bitmap(bitmap, x, y {, index, alpha})
/// Draw a clipped indexed image. Palette bytes are swapped before blending.
/// required parameters:
/// -- x: x position
/// -- y: y position
/// optional parameters:
/// -- index: zero-based sprite index (default 0, invalid indices raise OSError)
/// -- alpha: alpha value (0-255)
///

static mp_obj_t s3lcd_bitmap_from_module(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_obj_module_t *bitmap = MP_OBJ_TO_PTR(args[1]);
    mp_int_t x = mp_obj_get_int(args[2]);
    mp_int_t y = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, idx, 0)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)

    mp_obj_dict_t *dict = MP_OBJ_TO_PTR(bitmap->globals);
    const mp_int_t height = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_HEIGHT)));
    const mp_int_t width = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_WIDTH)));
    const mp_int_t bpp = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_BPP)));
    mp_obj_t palette_arg = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_PALETTE));
    mp_obj_t *palette = NULL;
    size_t palette_len = 0;

    mp_obj_t count = dict_lookup(bitmap->globals, MP_OBJ_NEW_QSTR(MP_QSTR_BITMAPS));
    mp_int_t bitmaps = count == mp_const_none ? 1 : mp_obj_get_int(count);
    if (idx < 0 || idx >= bitmaps) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("index out of range"));
    }

    mp_obj_get_array(palette_arg, &palette_len, &palette);

    mp_obj_t *bitmap_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_BITMAP));
    mp_buffer_info_t bufinfo;

    mp_get_buffer_raise(bitmap_data_buff, &bufinfo, MP_BUFFER_READ);
    if (width <= 0 || height <= 0 || bpp < 1 || bpp > 8 ||
        (size_t)width > (SIZE_MAX - 7) / height / bpp / ((size_t)idx + 1)) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid bitmap dimensions"));
    }
    size_t bits = (size_t)width * height * bpp;
    if ((bits * (idx + 1u) + 7) / 8 > bufinfo.len) {
        mp_raise_ValueError(MP_ERROR_TEXT("short bitmap data"));
    }

    pixel_clip_t c;
    if (alpha && clip_pixels(&c, self->width, self->height, x, y, width, height)) {
        MARK_DIRTY(self, c.x, c.y, c.w, c.h);
        for (int row = 0; row < c.h; row++) {
            uint16_t *dst = self->frame_buffer + (c.y + row) * self->width + c.x;
            size_t bit = bits * idx + ((size_t)(c.sy + row) * width + c.sx) * bpp;
            for (int i = 0; i < c.w; i++, bit += bpp) {
                size_t index = packed_pixel(bufinfo.buf, bit, bpp);
                if (index >= palette_len) {
                    mp_raise_ValueError(MP_ERROR_TEXT("short bitmap palette"));
                }
                uint16_t color = mp_obj_get_int(palette[index]);
                dst[i] = alpha_blend_565(_swap_bytes(color), dst[i], alpha);
            }
        }
    }
    return mp_const_none;
}

static mp_obj_t s3lcd_bitmap(size_t n_args, const mp_obj_t *args) {

    if (mp_obj_is_type(args[1], &mp_type_tuple)) {
        mp_arg_check_num(n_args, 0, 4, 5, false);
        return s3lcd_bitmap_from_tuple(n_args, args);
    } else {
        if (mp_obj_is_type(args[1], &mp_type_module)) {
            return s3lcd_bitmap_from_module(n_args, args);
        }
    }

    mp_raise_TypeError(MP_ERROR_TEXT("bitmap requires either module or tuple."));
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_bitmap_obj, 4, 6, s3lcd_bitmap);

///
/// .text(font, text, x, y {, color, background, alpha})
/// Draw clipped fixed-width text. Alpha 0 preserves the original pixels.
/// required parameters:
/// -- font: a fixed-width bitmap font module
/// -- x: x position
/// -- y: y position
/// -- text: str, bytes or an integer character code
/// optional parameters:
/// -- color: text color
/// -- background: background color
/// -- alpha: alpha value (0-255)
///

static mp_obj_t s3lcd_text(size_t n_args, const mp_obj_t *args) {
    uint8_t single_char_s;
    const uint8_t *source = NULL;
    size_t source_len = 0;

    // extract arguments
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_obj_dict_t *dict = font_dict(args[1]);

    if (mp_obj_is_int(args[2])) {
        mp_int_t c = mp_obj_get_int(args[2]);
        single_char_s = (c & 0xff);
        source = &single_char_s;
        source_len = 1;
    } else if (mp_obj_is_str(args[2])) {
        source = (uint8_t *) mp_obj_str_get_str(args[2]);
        source_len = strlen((char *)source);
    } else if (mp_obj_is_type(args[2], &mp_type_bytes)) {
        mp_obj_t text_data_buff = args[2];
        mp_buffer_info_t text_bufinfo;
        mp_get_buffer_raise(text_data_buff, &text_bufinfo, MP_BUFFER_READ);
        source = text_bufinfo.buf;
        source_len = text_bufinfo.len;
    } else {
        mp_raise_TypeError(MP_ERROR_TEXT("text requires either int, str or bytes."));
        return mp_const_none;
    }

    mp_int_t x0 = mp_obj_get_int(args[3]);
    mp_int_t y0 = mp_obj_get_int(args[4]);

    const mp_int_t width = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_WIDTH)));
    const mp_int_t height = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_HEIGHT)));
    const uint8_t first = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_FIRST)));
    const uint8_t last = mp_obj_get_int(mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_LAST)));

    mp_obj_t font_data_buff = mp_obj_dict_get(dict, MP_OBJ_NEW_QSTR(MP_QSTR_FONT));
    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(font_data_buff, &bufinfo, MP_BUFFER_READ);
    const uint8_t *font_data = bufinfo.buf;

    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, fg_color, WHITE)
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, bg_color, BLACK)
    OPTIONAL_ARG(7, mp_int_t, mp_obj_get_int, alpha, 255)

    if (width <= 0 || width > UINT16_MAX || width % 8 || height <= 0 || height > UINT16_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid fixed font dimensions"));
    }
    size_t glyph_bytes = (size_t)(width / 8) * height;
    while (source_len-- && x0 < self->width) {
        uint8_t chr = *source++;
        if (chr >= first && chr <= last) {
            size_t index = chr - first;
            if (index >= bufinfo.len / glyph_bytes) {
                mp_raise_ValueError(MP_ERROR_TEXT("short glyph data"));
            }
            draw_glyph(self, x0, y0, width, height, font_data + index * glyph_bytes, 0,
                1, fg_color, bg_color, alpha);
            x0 += width;
        }
    }
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_text_obj, 5, 8, s3lcd_text);

static void set_rotation(s3lcd_obj_t *self) {

    s3lcd_rotation_t *rotation = &self->rotations[self->rotation % self->rotations_len];
    bool rotate_pixels = self->software_rotation;
#if S3LCD_HAS_RGB
    if (mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)) {
        rotate_pixels = self->bus_handle.rgb.vsync != NULL;
    }
#endif
    if (!rotate_pixels) {
        esp_lcd_panel_swap_xy(self->panel_handle, rotation->swap_xy);
        esp_lcd_panel_mirror(self->panel_handle, rotation->mirror_x, rotation->mirror_y);
        esp_lcd_panel_set_gap(self->panel_handle, rotation->x_gap, rotation->y_gap);
    }

    self->width = rotation->width;
    self->height = rotation->height;
}

///
/// .rotation(rotation)
/// Set the display rotation.
/// required parameters:
/// -- rotation: table index 0-3. RGB zero-copy mode requires index 0.
///

static mp_obj_t s3lcd_rotation(mp_obj_t self_in, mp_obj_t value) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_dma_idle(self);
    mp_int_t rotation = mp_obj_get_int(value) % 4;

#if S3LCD_HAS_RGB
    if (rotation && mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type) &&
        ((s3lcd_rgb_bus_obj_t *)MP_OBJ_TO_PTR(self->bus))->zero_copy) {
        mp_raise_ValueError(MP_ERROR_TEXT("zero_copy requires rotation 0"));
    }
#endif
    self->rotation = rotation;
    set_rotation(self);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(s3lcd_rotation_obj, s3lcd_rotation);

///
/// .width()
/// Returns the width of the display in pixels.
///

static mp_obj_t s3lcd_width(mp_obj_t self_in) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    return mp_obj_new_int(self->width);
}
static MP_DEFINE_CONST_FUN_OBJ_1(s3lcd_width_obj, s3lcd_width);

///
/// .height()
/// Returns the height of the display in pixels.
///

static mp_obj_t s3lcd_height(mp_obj_t self_in) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    return mp_obj_new_int(self->height);
}
static MP_DEFINE_CONST_FUN_OBJ_1(s3lcd_height_obj, s3lcd_height);

///
/// .vscrdef(tfa, vsa, bfa)
/// Set the vertical scrolling definition on a command-bus panel.
/// required parameters:
/// -- tfa: Top Fixed Area line
/// -- vsa: Vertical Scrolling Area line
/// -- bfa: Bottom Fixed Area line
///

static mp_obj_t s3lcd_vscrdef(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(args[0]);
    require_command_io(self);
    mp_int_t tfa = mp_obj_get_int(args[1]);
    mp_int_t vsa = mp_obj_get_int(args[2]);
    mp_int_t bfa = mp_obj_get_int(args[3]);

    uint8_t buf[6] = {(tfa) >> 8, (tfa) & 0xFF, (vsa) >> 8, (vsa) & 0xFF, (bfa) >> 8, (bfa) & 0xFF};
    esp_lcd_panel_io_tx_param(self->io_handle, LCD_CMD_VSCRDEF, buf, 6);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_vscrdef_obj, 4, 4, s3lcd_vscrdef);

///
/// .vscsad(vssa)
/// Set the vertical scrolling start address on a command-bus panel.
/// required parameters:
/// -- vssa: Vertical Scrolling Start Address
///

static mp_obj_t s3lcd_vscsad(mp_obj_t self_in, mp_obj_t vssa_in) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_command_io(self);
    mp_int_t vssa = mp_obj_get_int(vssa_in);

    uint8_t buf[2] = {(vssa) >> 8, (vssa) & 0xFF};
    esp_lcd_panel_io_tx_param(self->io_handle, ST77XX_VSCSAD, buf, 2);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(s3lcd_vscsad_obj, s3lcd_vscsad);

static bool lcd_panel_done(esp_lcd_panel_io_handle_t panel_io, esp_lcd_panel_io_event_data_t *edata, void *user_ctx) {
    BaseType_t wake = pdFALSE;
    xSemaphoreGiveFromISR((SemaphoreHandle_t)user_ctx, &wake);
    // ESP-IDF 5.5 SPI ignores the callback return value. Request the yield
    // here for both buses, so I80 need not request it a second time.
    if (wake == pdTRUE) {
        portYIELD_FROM_ISR();
    }
    return false;
}

///
/// .scroll(xstep, ystep{, fill})
/// Scroll the framebuffer in the given direction.
/// required parameters:
/// -- xstep: Number of pixels to scroll in the x direction. Negative values scroll left, positive values scroll right.
/// -- ystep: Number of pixels to scroll in the y direction. Negative values scroll up, positive values scroll down.
/// optional parameters:
/// -- fill: Color for exposed pixels. Omit to leave them unchanged.
///
/// Based on the MicroPython framebuffer scroll function.

static mp_obj_t s3lcd_scroll(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t xstep = mp_obj_get_int(args[1]);
    mp_int_t ystep = mp_obj_get_int(args[2]);
    OPTIONAL_ARG(3, mp_int_t, mp_obj_get_int, fill, 0)

    if (scroll_pixels(self->frame_buffer, self->width, self->height, xstep, ystep, n_args > 3, fill)) {
        MARK_DIRTY(self, 0, 0, self->width, self->height);
    }
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_scroll_obj, 3, 4, s3lcd_scroll);


//
// Keep the panel driver's DCS commands intact and frame them for the
// RM67162 at the IO boundary. Only pixel payloads use four data lines.
typedef struct {
    esp_lcd_panel_io_t base;
    esp_lcd_panel_io_handle_t spi;
} s3lcd_quad_io_t;

static esp_err_t quad_param(esp_lcd_panel_io_t *io, int cmd, const void *data, size_t len) {
    int header = cmd < 0 ? cmd : 0x02000000 | (cmd << 8);
    return esp_lcd_panel_io_tx_param(((s3lcd_quad_io_t *)io)->spi, header, data, len);
}

static esp_err_t quad_color(esp_lcd_panel_io_t *io, int cmd, const void *data, size_t len) {
    int header = cmd < 0 ? cmd : 0x32000000 | (cmd << 8);
    return esp_lcd_panel_io_tx_color(((s3lcd_quad_io_t *)io)->spi, header, data, len);
}

static esp_err_t quad_del(esp_lcd_panel_io_t *io) {
    return esp_lcd_panel_io_del(((s3lcd_quad_io_t *)io)->spi);
}

// run custom_init
//

static void custom_init(s3lcd_obj_t *self) {
    size_t init_len;
    mp_obj_t *init_list;

    mp_obj_get_array(self->custom_init, &init_len, &init_list);
    for (int idx = 0; idx < init_len; idx++) {
        size_t init_cmd_len;
        mp_obj_t *init_cmd;
        mp_obj_get_array(init_list[idx], &init_cmd_len, &init_cmd);
        mp_buffer_info_t init_cmd_data_info;
        if (mp_get_buffer(init_cmd[0], &init_cmd_data_info, MP_BUFFER_READ)) {
            uint8_t *init_cmd_data = (uint8_t *)init_cmd_data_info.buf;
            if (init_cmd_data_info.len > 1) {
                esp_lcd_panel_io_tx_param(self->io_handle, init_cmd_data[0], &init_cmd_data[1], init_cmd_data_info.len - 1);
            } else {
                esp_lcd_panel_io_tx_param(self->io_handle, init_cmd_data[0], NULL, 0);
            }
            mp_hal_delay_ms(10);
            // check for delay
            if (init_cmd_len > 1) {
                mp_int_t delay = mp_obj_get_int(init_cmd[1]);
                if (delay > 0) {
                    mp_hal_delay_ms(delay);
                }
            }
        }
    }
}


// A faulted display may still own the peripheral. Reject a second claim
// without resetting the board or disturbing its pending transfer.
static void check_bus_claim(s3lcd_obj_t *self, esp_err_t err) {
    if (err != ESP_OK) {
        vSemaphoreDelete(self->dma.done);
        self->dma.done = NULL;
        mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("LCD bus: %s"), esp_err_to_name(err));
    }
}

///
/// .init()
/// Initialize the display, This method must be called before any other methods.
///

static mp_obj_t s3lcd_init(mp_obj_t self_in) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(self_in);
    require_dma_idle(self);

#if S3LCD_HAS_RGB
    if (mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)) {
        if (self->panel_handle) {
            mp_raise_ValueError(MP_ERROR_TEXT("RGB panel already initialized"));
        }
        s3lcd_rgb_bus_obj_t *bus = MP_OBJ_TO_PTR(self->bus);
        esp_lcd_rgb_panel_config_t config = bus->config;
        config.timings.h_res = self->rotations[0].width;
        config.timings.v_res = self->rotations[0].height;
        uint32_t lines = bus->bounce_buffer_lines;
        if (lines) {
            // IDF alternates two buffers and resets its EOF count at VSYNC.
            // Leave at least two pairs per frame for the swap guard. On S3
            // the DMA restart link skips descriptor 0, so each buffer must
            // span more than one 4092-byte descriptor to retain its EOF.
            uint32_t height = config.timings.v_res;
            if (lines > height / 4 || height % (2 * lines) ||
                lines * config.timings.h_res < 2048) {
                mp_raise_ValueError(MP_ERROR_TEXT("invalid RGB bounce buffer size"));
            }
            config.bounce_buffer_size_px = lines * config.timings.h_res;
        }
        if (bus->dirty_tracking) {
            self->dirty_tiles = m_malloc0(dirty_bytes(self->width, self->height));
        }
        if (!bus->zero_copy) {
            self->frame_buffer = m_malloc0(self->frame_buffer_size);
        }
        // PNG decoding uses this scratch space even without DMA staging.
        self->dma_buffer = m_malloc(self->dma_buffer_size);
        esp_lcd_panel_handle_t panel = NULL;
        esp_err_t err = esp_lcd_new_rgb_panel(&config, &panel);
        if (err == ESP_OK && config.flags.double_fb) {
            err = s3lcd_rgb_buffers_init(&self->bus_handle.rgb, panel, &config.timings, lines);
        }
        if (err == ESP_OK) {
            err = esp_lcd_panel_reset(panel);
        }
        if (err == ESP_OK) {
            err = esp_lcd_panel_init(panel);
        }
        if (err != ESP_OK) {
            if (panel) {
                esp_lcd_panel_del(panel);
            }
            s3lcd_rgb_buffers_deinit(&self->bus_handle.rgb);
            self->dirty_tiles = NULL;
            self->frame_buffer = NULL;
            self->dma_buffer = NULL;
            mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("RGB panel: %s"), esp_err_to_name(err));
        }
        if (bus->zero_copy) {
            self->frame_buffer = self->bus_handle.rgb.fb[self->bus_handle.rgb.back];
        }
        self->panel_handle = panel;
        esp_lcd_panel_invert_color(panel, self->inversion_mode);
        set_rotation(self);
        return mp_const_none;
    }
#endif

    if (self->dma.done || !self->dma_buffer) {
        mp_raise_ValueError(MP_ERROR_TEXT("LCD already initialized or deinitialized"));
    }
    // The ISR must not reference a GC object after a failed transfer.
    self->dma.done = xSemaphoreCreateBinary();
    if (!self->dma.done) {
        mp_raise_OSError(MP_ENOMEM);
    }
    self->dma_init_core = xPortGetCoreID();
    if (mp_obj_is_type(self->bus, &s3lcd_i80_bus_type)) {
        ESP_LOGI(TAG, "Initialize Intel 8080 bus");
        s3lcd_i80_bus_obj_t *config = MP_OBJ_TO_PTR(self->bus);
        self->dma.timeout = s3lcd_dma_timeout(self->dma_buffer_size, config->pclk_hz, config->bus_width);
        self->swap_color_bytes = false;
        self->bus_handle.i80 = NULL;
        esp_lcd_i80_bus_config_t bus_config = {
            .dc_gpio_num = config->dc_gpio_num,
            .wr_gpio_num = config->wr_gpio_num,
            .clk_src = LCD_CLK_SRC_PLL160M, // same as default in IDF5 and 0 in the enum of IDF4.4
            .data_gpio_nums = {
                config->data_gpio_nums[0],
                config->data_gpio_nums[1],
                config->data_gpio_nums[2],
                config->data_gpio_nums[3],
                config->data_gpio_nums[4],
                config->data_gpio_nums[5],
                config->data_gpio_nums[6],
                config->data_gpio_nums[7],
            },
            .bus_width = config->bus_width,
            .max_transfer_bytes = self->dma_buffer_size,
        };

        check_bus_claim(self, esp_lcd_new_i80_bus(&bus_config, &self->bus_handle.i80));
        esp_lcd_panel_io_handle_t io_handle = NULL;
        esp_lcd_panel_io_i80_config_t io_config = {
            .cs_gpio_num = config->cs_gpio_num,
            .pclk_hz = config->pclk_hz,
            .trans_queue_depth = 10,
            .on_color_trans_done = lcd_panel_done,
            .user_ctx = self->dma.done,
            .dc_levels = {
                .dc_idle_level = config->dc_levels.dc_idle_level,
                .dc_cmd_level = config->dc_levels.dc_cmd_level,
                .dc_dummy_level = config->dc_levels.dc_dummy_level,
                .dc_data_level = config->dc_levels.dc_data_level,
            },
            .lcd_cmd_bits = config->lcd_cmd_bits,
            .lcd_param_bits = config->lcd_param_bits,
            .flags = {
                .cs_active_high = config->flags.cs_active_high,
                .reverse_color_bits = config->flags.reverse_color_bits,
                .swap_color_bytes = config->flags.swap_color_bytes,
                .pclk_active_neg = config->flags.pclk_active_neg,
                .pclk_idle_low = config->flags.pclk_idle_low,
            }
        };

        ESP_ERROR_CHECK(esp_lcd_new_panel_io_i80(self->bus_handle.i80, &io_config, &io_handle));
        self->io_handle = io_handle;
    } else if (mp_obj_is_type(self->bus, &s3lcd_spi_bus_type)) {
        s3lcd_spi_bus_obj_t *config = MP_OBJ_TO_PTR(self->bus);
        bool quad = config->quadwp_io_num >= 0;
        self->dma.timeout = s3lcd_dma_timeout(self->dma_buffer_size, config->pclk_hz, quad ? 4 : 1);
        self->swap_color_bytes = config->flags.swap_color_bytes;
        spi_bus_config_t buscfg = {
            .sclk_io_num = config->sclk_io_num,
            .mosi_io_num = config->mosi_io_num,
            .miso_io_num = config->miso_io_num,
            .quadwp_io_num = config->quadwp_io_num,
            .quadhd_io_num = config->quadhd_io_num,
            .max_transfer_sz = self->dma_buffer_size
        };
        check_bus_claim(self, spi_bus_initialize(config->spi_host, &buscfg, SPI_DMA_CH_AUTO));
        esp_lcd_panel_io_handle_t io_handle = NULL;
        esp_lcd_panel_io_spi_config_t io_config = {
            .dc_gpio_num = config->dc_gpio_num,
            .cs_gpio_num = config->cs_gpio_num,
            .pclk_hz = config->pclk_hz,
            .spi_mode = 0,
            .trans_queue_depth = 10,
            .lcd_cmd_bits = config->lcd_cmd_bits,
            .lcd_param_bits = config->lcd_param_bits,
            .on_color_trans_done = lcd_panel_done,
            .user_ctx = self->dma.done,
#if ESP_IDF_VERSION < ESP_IDF_VERSION_VAL(5, 0, 0)
            .flags.dc_as_cmd_phase = config->flags.dc_as_cmd_phase,
#endif
            .flags.dc_low_on_data = config->flags.dc_low_on_data,
            .flags.quad_mode = quad,
            .flags.octal_mode = config->flags.octal_mode,
            .flags.lsb_first = config->flags.lsb_first
        };

        ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)config->spi_host, &io_config, &io_handle));
        if (quad) {
            s3lcd_quad_io_t *adapter = m_new_obj(s3lcd_quad_io_t);
            *adapter = (s3lcd_quad_io_t) {
                .base = {.tx_param = quad_param, .tx_color = quad_color, .del = quad_del},
                .spi = io_handle,
            };
            io_handle = &adapter->base;
        }
        self->io_handle = io_handle;
    }

    esp_lcd_panel_handle_t panel_handle = NULL;
    esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = self->rst,
        .color_space = self->color_space,
        .bits_per_pixel = 16,
    };

    ESP_ERROR_CHECK(esp_lcd_new_panel_st7789(self->io_handle, &panel_config, &panel_handle));
    self->panel_handle = panel_handle;

    // The panels share reset, commands and the SPI data line. Broadcast
    // controller commands to both, selecting individual panels only in show().
    if (self->dual_cs[0] >= 0) {
        for (int i = 0; i < 2; ++i) {
            gpio_reset_pin(self->dual_cs[i]);
            gpio_set_level(self->dual_cs[i], 0);
            gpio_set_direction(self->dual_cs[i], GPIO_MODE_OUTPUT);
        }
    }
    esp_lcd_panel_reset(panel_handle);
    if (self->custom_init == MP_OBJ_NULL) {
        esp_lcd_panel_init(panel_handle);
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
        esp_lcd_panel_disp_on_off(panel_handle,true); //switch lcd on, not longer a part of init
#endif
    } else {
        custom_init(self);
    }
    esp_lcd_panel_invert_color(panel_handle, self->inversion_mode);
    set_rotation(self);

    self->frame_buffer = m_malloc(self->frame_buffer_size);
    memset(self->frame_buffer, 0, self->frame_buffer_size);

    // Allocate after the bus and panel so an optional buffer cannot crowd them out.
    // SPI and I80 share the same staging path. A failed allocation leaves
    // dma_buffer_alt NULL, so dma_show_rows waits before reusing one buffer.
    if (self->dma_rows < MAX(self->width, self->height)) {
        self->dma_buffer_alt = heap_caps_malloc(self->dma_buffer_size, MALLOC_CAP_DMA);
    }

    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(s3lcd_init_obj, s3lcd_init);

///
/// .hline(x, y, w {, color, alpha})
/// Draw a horizontal line.
/// required parameters:
/// -- x: x coordinate
/// -- y: y coordinate
/// -- w: width
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
///

static mp_obj_t s3lcd_hline(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t x = mp_obj_get_int(args[1]);
    mp_int_t y = mp_obj_get_int(args[2]);
    mp_int_t w = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)

    horizontal_line(self, x, y, w, color, alpha);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_hline_obj, 4, 6, s3lcd_hline);

///
/// .vline(x, y, height {, color, alpha})
/// Draw a vertical line.
/// required parameters:
/// -- x: x coordinate
/// -- y: y coordinate
/// -- height: number of pixels
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
///

static mp_obj_t s3lcd_vline(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t x = mp_obj_get_int(args[1]);
    mp_int_t y = mp_obj_get_int(args[2]);
    mp_int_t w = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)

    vertical_line(self, x, y, w, color, alpha);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_vline_obj, 4, 6, s3lcd_vline);

// Circle/Fill_Circle by https://github.com/c-logic
// https://github.com/russhughes/s3lcd_mpy/pull/46
// https://github.com/c-logic/s3lcd_mpy.git patch-1

///
/// .circle(xm, ym, r {, color, alpha})
/// Draw a circle.
/// required parameters:
/// -- xm: x coordinate
/// -- ym: y coordinate
/// -- r: radius
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
///

static mp_obj_t s3lcd_circle(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t xm = mp_obj_get_int(args[1]);
    mp_int_t ym = mp_obj_get_int(args[2]);
    mp_int_t r = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)

    if (r < 0) {
        return mp_const_none;
    }
    plot_pixel(self, xm, ym + r, color, alpha);
    if (r == 0) {
        return mp_const_none;
    }
    plot_pixel(self, xm, ym - r, color, alpha);
    plot_pixel(self, xm + r, ym, color, alpha);
    plot_pixel(self, xm - r, ym, color, alpha);

    mp_int_t f = 1 - r;
    mp_int_t y = r;
    for (mp_int_t x = 1; x <= y; ++x) {
        if (f >= 0) {
            --y;
            f -= 2 * y;
        }
        if (x > y) {
            break;
        }
        f += 2 * x + 1;
        plot_pixel(self, xm + x, ym + y, color, alpha);
        plot_pixel(self, xm - x, ym + y, color, alpha);
        plot_pixel(self, xm + x, ym - y, color, alpha);
        plot_pixel(self, xm - x, ym - y, color, alpha);
        if (x == y) {
            break;
        }
        plot_pixel(self, xm + y, ym + x, color, alpha);
        plot_pixel(self, xm - y, ym + x, color, alpha);
        plot_pixel(self, xm + y, ym - x, color, alpha);
        plot_pixel(self, xm - y, ym - x, color, alpha);
    }
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_circle_obj, 4, 6, s3lcd_circle);

// Circle/Fill_Circle by https://github.com/c-logic
// https://github.com/russhughes/s3lcd_mpy/pull/46
// https://github.com/c-logic/s3lcd_mpy.git patch-1

///
/// .fill_circle(xm, ym, r {,color, alpha})
/// Draw a filled circle.
/// required parameters:
/// -- xm: x coordinate
/// -- ym: y coordinate
/// -- r: radius
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
///

static mp_obj_t s3lcd_fill_circle(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    mp_int_t xm = mp_obj_get_int(args[1]);
    mp_int_t ym = mp_obj_get_int(args[2]);
    mp_int_t r = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)

    if (r < 0) {
        return mp_const_none;
    }
    mp_int_t f = 1 - r;
    mp_int_t y = r;
    for (mp_int_t x = 0; x <= y; ++x) {
        vertical_line(self, xm + x, ym - y, 2 * y + 1, color, alpha);
        if (x != 0) {
            vertical_line(self, xm - x, ym - y, 2 * y + 1, color, alpha);
        }
        if (x == y) {
            break;
        }
        // Emit the outer columns only when their final height is known.
        if (f >= 0) {
            vertical_line(self, xm + y, ym - x, 2 * x + 1, color, alpha);
            vertical_line(self, xm - y, ym - x, 2 * x + 1, color, alpha);
            --y;
            f -= 2 * y;
        }
        f += 2 * x + 3;
    }
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_fill_circle_obj, 4, 6, s3lcd_fill_circle);

///
/// .rect(x, y, w, h {, color, alpha})
/// Draw a rectangle.
/// required parameters:
/// -- x: x coordinate
/// -- y: y coordinate
/// -- w: width
/// -- h: height
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
///

static mp_obj_t s3lcd_rect(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    int32_t x = mp_obj_get_int(args[1]);
    int32_t y = mp_obj_get_int(args[2]);
    int32_t w = mp_obj_get_int(args[3]);
    int32_t h = mp_obj_get_int(args[4]);
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(6, mp_int_t, mp_obj_get_int, alpha, 255)

    if (w <= 0 || h <= 0) {
        return mp_const_none;
    }
    // A wrapped origin can be reduced before computing the opposite edge.
    if (self->options & OPTIONS_WRAP_H) x = mod(x, self->width);
    if (self->options & OPTIONS_WRAP_V) y = mod(y, self->height);
    if (x >= self->width || y >= self->height || x <= -w || y <= -h) {
        return mp_const_none;
    }
    if (w == 1) {
        vertical_line(self, x, y, h, color, alpha);
        return mp_const_none;
    }
    horizontal_line(self, x, y, w, color, alpha);
    if (h > 1) {
        int64_t bottom = (int64_t)y + h - 1;
        horizontal_line(self, x, bottom, w, color, alpha);
    }
    if (h > 2) {
        int64_t right = (int64_t)x + w - 1;
        vertical_line(self, x, y + 1, h - 2, color, alpha);
        vertical_line(self, right, y + 1, h - 2, color, alpha);
    }
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_rect_obj, 5, 7, s3lcd_rect);

///
/// s3lcd.color565(r, g, b)
/// Convert RGB888 to RGB565.
/// required parameters:
/// -- r: red
/// -- g: green
/// -- b: blue
///

static mp_obj_t s3lcd_color565(mp_obj_t r, mp_obj_t g, mp_obj_t b) {
    return MP_OBJ_NEW_SMALL_INT(color565(
        (uint8_t)mp_obj_get_int(r),
        (uint8_t)mp_obj_get_int(g),
        (uint8_t)mp_obj_get_int(b)));
}
static MP_DEFINE_CONST_FUN_OBJ_3(s3lcd_color565_obj, s3lcd_color565);

static void map_bitarray_to_rgb565(uint8_t const *bitarray, uint8_t *buffer, size_t length, int width,
    uint16_t color, uint16_t bg_color) {
    int row_pos = 0;
    for (size_t i = 0; i < length; i++) {
        uint8_t byte = bitarray[i];
        for (int bi = 7; bi >= 0; bi--) {
            uint8_t b = byte & (1 << bi);
            uint16_t cur_color = b ? color : bg_color;
            memcpy(buffer, &cur_color, sizeof(cur_color));
            buffer += sizeof(cur_color);
            row_pos++;
            if (row_pos >= width) {
                row_pos = 0;
                break;
            }
        }
    }
}

///
/// .map_bitarray_to_rgb565(bitarray, buffer, width {, color, bg_color})
/// Map byte-aligned rows to a writable RGB565 buffer. Width must be positive.
/// The module form takes the display as the first argument.
/// required parameters:
/// -- bitarray: bitarray
/// -- buffer: buffer
/// -- width: width
/// optional parameters:
/// -- color: color
/// -- bg_color: background color
///

static mp_obj_t s3lcd_map_bitarray_to_rgb565(size_t n_args, const mp_obj_t *args) {
    mp_buffer_info_t bitarray_info;
    mp_buffer_info_t buffer_info;

    mp_get_buffer_raise(args[1], &bitarray_info, MP_BUFFER_READ);
    mp_get_buffer_raise(args[2], &buffer_info, MP_BUFFER_WRITE);
    mp_int_t width = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, bg_color, BLACK)

    if (!bitarray_fits(bitarray_info.len, width, buffer_info.len)) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid width or short RGB565 output buffer"));
    }
    map_bitarray_to_rgb565(bitarray_info.buf, buffer_info.buf, bitarray_info.len, width, color, bg_color);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_map_bitarray_to_rgb565_obj, 4, 6, s3lcd_map_bitarray_to_rgb565);

//
// jpg routines
//

// Per-call state. The NLR callback receives the address of the first member.
typedef struct {
    nlr_jump_callback_node_t cleanup;
    void *pool;
    mp_file_t *fp;                      // File pointer for input function
    uint8_t *fbuf;                      // Pointer to the frame buffer for output function
    int dst_x, dst_y;                  // Visible image origin, possibly negative
    uint16_t left;                      // jpg crop left column
    uint16_t top;                       // jpg crop top row
    uint16_t right;                     // jpg crop right column
    uint16_t bottom;                    // jpg crop bottom row

    s3lcd_obj_t *self;                  // display object

    uint8_t *data;                      // Pointer to the input data
    uint32_t dataIdx;                   // Index of the input data
    uint32_t dataLen;                   // Length of the input data

} IODEV;

//
// buffer input function
//

static unsigned int buffer_in_func(     // Returns number of bytes read (zero on error)
    JDEC *jd,                           // Decompression object
    uint8_t *buff,                      // Pointer to the read buffer (null to remove data)
    unsigned int nbyte) {               // Number of bytes to read/remove
    IODEV *dev = (IODEV *)jd->device;

    if (dev->dataIdx + nbyte > dev->dataLen) {
        nbyte = dev->dataLen - dev->dataIdx;
    }

    if (buff && nbyte) {
        memcpy(buff, (uint8_t *)(dev->data + dev->dataIdx), nbyte);
    }

    dev->dataIdx += nbyte;
    return nbyte;
}


//
// file input function
//

static unsigned int file_in_func(           // Returns number of bytes read (zero on error)
    JDEC *jd,                               // Decompression object
    uint8_t *buff,                          // Pointer to the read buffer (null to remove data)
    unsigned int nbyte) {                   // Number of bytes to read/remove
    IODEV *dev = (IODEV *)jd->device;       // Device identifier for the session (5th argument of jd_prepare function)
    unsigned int nread;

    if (buff) {                             // Read data from input stream
        nread = (unsigned int)mp_readinto(dev->fp, buff, nbyte);
        return nread;
    }

    // Remove data from input stream if buff was NULL
    mp_seek(dev->fp, nbyte, SEEK_CUR);
    return 0;
}

//
// jpg output function
//

static int jpg_out(                                         // 1:Ok, 0:Aborted
    JDEC *jd,                                               // Decompression object
    void *bitmap,                                           // Bitmap data to be output
    JRECT *rect) {                                          // Rectangular region of output image
    IODEV *dev = (IODEV *)jd->device;
    if (!dev->fbuf) {
        return 1;  // Decode offscreen images normally, including error reporting.
    }
    int width = rect->right - rect->left + 1;
    int height = rect->bottom - rect->top + 1;
    pixel_clip_t clip;
    if (clip_pixels(&clip, dev->self->width, dev->self->height,
        dev->dst_x + rect->left, dev->dst_y + rect->top, width, height)) {
        // A decoded block can be wider than the display. Keep its source stride.
        copy_pixels((uint16_t *)dev->fbuf, dev->self->width, bitmap, width, &clip, 255);
    }
    return 1;
}

//
// output function for jpg_decode
//

static int out_crop(                                // 1:Ok, 0:Aborted
    JDEC *jd,                                       // Decompression object
    void *bitmap,                                   // Bitmap data to be output
    JRECT *rect) {                                  // Rectangular region of output image
    IODEV *dev = (IODEV *)jd->device;

    if (dev->left <= rect->right &&
        dev->right >= rect->left &&
        dev->top <= rect->bottom &&
        dev->bottom >= rect->top) {
        uint16_t left = MAX(dev->left, rect->left);
        uint16_t top = MAX(dev->top, rect->top);
        uint16_t right = MIN(dev->right, rect->right);
        uint16_t bottom = MIN(dev->bottom, rect->bottom);
        uint16_t dev_width = dev->right - dev->left + 1;
        uint16_t rect_width = rect->right - rect->left + 1;
        uint16_t width = (right - left + 1) * 2;
        uint16_t row;

        for (row = top; row <= bottom; row++) {
            memcpy(
                (uint16_t *)dev->fbuf + ((row - dev->top) * dev_width) + left - dev->left,
                (uint16_t *)bitmap + ((row - rect->top) * rect_width) + left - rect->left,
                width);
        }
    }
    return 1;   // Continue to decompress
}

static const char *jpeg_result_description(JRESULT result) {
    switch (result) {
        case JDR_INTR:
            return "Interrupted by the output callback (JDR_INTR)";
        case JDR_INP:
            return "Could not read the JPEG or the input ended early (JDR_INP)";
        case JDR_MEM1:
            return "JPEG decoder work pool too small (JDR_MEM1)";
        case JDR_MEM2:
            return "JPEG segment exceeds the decoder input buffer (JDR_MEM2)";
        case JDR_PAR:
            return "Invalid JPEG decoder parameter (JDR_PAR)";
        case JDR_FMT1:
            return "Invalid or damaged JPEG data (JDR_FMT1)";
        case JDR_FMT2:
            return "Unsupported JPEG feature (JDR_FMT2)";
        case JDR_FMT3:
            return "Unsupported JPEG format (JDR_FMT3)";
        default:
            return "Unknown JPEG decoder result";
    }
}

static bool jpeg_detailed_errors(mp_map_t *kw_args) {
    static const mp_arg_t allowed_args[] = {
        {MP_QSTR_detailed_errors, MP_ARG_BOOL | MP_ARG_KW_ONLY, {.u_bool = true}},
    };
    mp_arg_val_t parsed;
    mp_arg_parse_all(0, NULL, kw_args, MP_ARRAY_SIZE(allowed_args), allowed_args, &parsed);
    return parsed.u_bool;
}

static MP_NORETURN void raise_jpeg_error(bool detailed, bool preparing, JRESULT result) {
    const char *stage = preparing ? "prepare" : "decompress";
    if (detailed) {
        mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("jpg %s failed. %s, code %d."),
            stage, jpeg_result_description(result), (int)result);
    }
    mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("jpg %s failed: %d."), stage, (int)result);
}

// Also runs when a MicroPython file operation or allocation raises.
static void jpeg_cleanup(void *context) {
    IODEV *dev = context;
    m_free(dev->pool);
    if (!dev->self) {
        // Only jpg_decode allocates an output buffer. The display owns its framebuffer.
        m_free(dev->fbuf);
    }
    if (dev->fp) {
        mp_close(dev->fp);
    }
}

// A NULL display requests a new RGB565 bytearray instead of direct drawing.
static mp_obj_t jpeg_process(s3lcd_obj_t *display, mp_obj_t source, mp_int_t x, mp_int_t y,
    mp_int_t width, mp_int_t height, bool detailed) {
    IODEV dev = {.self = display};
    JDEC decoder = {0};
    const size_t pool_size = 3100;
    nlr_push_jump_callback(&dev.cleanup, jpeg_cleanup);
    dev.pool = m_malloc(pool_size);
    if (mp_obj_is_type(source, &mp_type_bytes)) {
        mp_buffer_info_t buf;
        mp_get_buffer_raise(source, &buf, MP_BUFFER_READ);
        dev.data = buf.buf;
        dev.dataLen = buf.len;
    } else {
        dev.fp = mp_open(mp_obj_str_get_str(source), "rb");
    }

    JRESULT result = jd_prepare(&decoder, dev.fp ? file_in_func : buffer_in_func,
        dev.pool, pool_size, &dev);
    if (result != JDR_OK) {
        nlr_pop_jump_callback(true);
        raise_jpeg_error(detailed, true, result);
    }

    size_t size = 0;
    if (display) {
        // Check full-width coordinates before narrowing. Intersecting origins
        // are bounded by the 16-bit image and display dimensions.
        if (x > -(mp_int_t)decoder.width && x < display->width &&
            y > -(mp_int_t)decoder.height && y < display->height) {
            dev.dst_x = x;
            dev.dst_y = y;
            dev.fbuf = (uint8_t *)display->frame_buffer;
            MARK_DIRTY(display, dev.dst_x, dev.dst_y, decoder.width, decoder.height);
        }
    } else {
        if (width == -1) {
            width = decoder.width;
        }
        if (height == -1) {
            height = decoder.height;
        }
        // Crop coordinates are 16-bit, and the allocation must not wrap.
        if (width <= 0 || height <= 0 || x < 0 || y < 0 ||
            width > UINT16_MAX - x || height > UINT16_MAX - y ||
            (size_t)width > SIZE_MAX / 2 / height) {
            mp_raise_ValueError(MP_ERROR_TEXT("invalid JPEG crop"));
        }
        dev.left = x;
        dev.top = y;
        dev.right = x + width - 1;
        dev.bottom = y + height - 1;
        size = 2 * (size_t)width * height;
        dev.fbuf = m_malloc0(size);
    }

    result = jd_decomp(&decoder, display ? jpg_out : out_crop, 0);
    if (result != JDR_OK) {
        nlr_pop_jump_callback(true);
        raise_jpeg_error(detailed, false, result);
    }

    mp_obj_t output = mp_const_none;
    if (!display) {
        mp_obj_t items[] = {
            mp_obj_new_bytearray_by_ref(size, dev.fbuf), mp_obj_new_int(width), mp_obj_new_int(height)
        };
        output = mp_obj_new_tuple(3, items);
        dev.fbuf = NULL;  // The returned bytearray now owns the GC allocation.
    }
    nlr_pop_jump_callback(true);
    return output;
}

///
/// .jpg(filename, x, y, *, detailed_errors=True)
/// Draw JPEG data at x, y.
/// required parameters:
/// -- filename: str path or encoded JPEG bytes
/// -- x: x
/// -- y: y
/// optional parameters:
/// -- detailed_errors: keyword-only. Pass False for legacy numeric RuntimeError messages.

static mp_obj_t s3lcd_jpg(size_t n_args, const mp_obj_t *args, mp_map_t *kw_args) {
    // Preserve the previously accepted (ignored) fourth positional argument.
    mp_arg_check_num(n_args, kw_args->used, 4, 5, true);
    s3lcd_obj_t *self = drawing_display(args[0]);
    return jpeg_process(self, args[1], mp_obj_get_int(args[2]), mp_obj_get_int(args[3]),
        0, 0, jpeg_detailed_errors(kw_args));
}
static MP_DEFINE_CONST_FUN_OBJ_KW(s3lcd_jpg_obj, 4, s3lcd_jpg);

///
/// .jpg_decode(filename, *, detailed_errors=True)
/// Decode the entire JPEG and return (RGB565 bytearray, width, height).
/// required parameters:
/// -- filename: str path or encoded JPEG bytes
/// optional parameters:
/// -- detailed_errors: keyword-only. Pass False for legacy numeric RuntimeError messages.
///
/// .jpg_decode(filename, x, y, width, height, *, detailed_errors=True)
/// Decode a source rectangle and return (RGB565 bytearray, width, height).
/// required parameters:
/// -- filename: str path or encoded JPEG bytes
/// -- x, y: top-left pixel of the source rectangle
/// -- width, height: dimensions of the source rectangle in pixels
/// optional parameters:
/// -- detailed_errors: keyword-only. Pass False for legacy numeric RuntimeError messages.
///

static mp_obj_t s3lcd_jpg_decode(size_t n_args, const mp_obj_t *args, mp_map_t *kw_args) {
    if (n_args != 2 && n_args != 6) {
        mp_raise_TypeError(MP_ERROR_TEXT("jpg_decode requires either 1 or 5 arguments"));
    }
    bool detailed = jpeg_detailed_errors(kw_args);
    if (n_args == 2) {
        return jpeg_process(NULL, args[1], 0, 0, -1, -1, detailed);
    }
    return jpeg_process(NULL, args[1], mp_obj_get_int(args[2]), mp_obj_get_int(args[3]),
        mp_obj_get_int(args[4]), mp_obj_get_int(args[5]), detailed);
}
static MP_DEFINE_CONST_FUN_OBJ_KW(s3lcd_jpg_decode_obj, 2, s3lcd_jpg_decode);

//
// PNG Routines using the pngle library from https://github.com/kikuchan/pngle
// licensed under the MIT License
//

typedef struct {
    nlr_jump_callback_node_t cleanup;
    s3lcd_obj_t *self;
    pngle_t *decoder;
    mp_file_t *file;
    int32_t top, left;
    uint64_t pixels;
    bool done;
} png_decode_t;

static void png_cleanup(void *context) {
    png_decode_t *data = context;
    pngle_destroy(data->decoder);
    data->self->work = NULL;
    if (data->file) {
        mp_close(data->file);
    }
}

static void png_done(pngle_t *decoder) {
    png_decode_t *data = pngle_get_user_data(decoder);
    data->done = true;
}

static void pngle_on_draw(pngle_t *pngle, uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint8_t rgba[4]) {
    png_decode_t *data = pngle_get_user_data(pngle);
    s3lcd_obj_t *self = data->self;
    // Adam7 preview rectangles overlap. Composite each actual sample once.
    (void)w;
    (void)h;
    data->pixels++;
    x += data->left;
    y += data->top;
    if (x < self->width && y < self->height) {
        set_pixel(self, x, y, color565(rgba[0], rgba[1], rgba[2]), rgba[3]);
    }
}

///
/// .png(filename, x, y)
/// Draw a PNG image on the display
/// required parameters:
/// -- filename: str path or encoded PNG bytes
/// -- x: the x coordinate to draw the image
/// -- y: the y coordinate to draw the image
///

static mp_obj_t s3lcd_png(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    require_dma_idle(self);

    mp_int_t x = mp_obj_get_int(args[2]);
    mp_int_t y = mp_obj_get_int(args[3]);

    png_decode_t data = {.self = self, .top = y, .left = x, .decoder = pngle_new(self)};
    self->work = data.decoder;
    nlr_push_jump_callback(&data.cleanup, png_cleanup);
    pngle_set_user_data(data.decoder, &data);
    pngle_set_draw_callback(data.decoder, pngle_on_draw);
    pngle_set_done_callback(data.decoder, png_done);

    if (mp_obj_is_type(args[1], &mp_type_bytes)) {
        mp_buffer_info_t bufinfo;
        mp_get_buffer_raise(args[1], &bufinfo, MP_BUFFER_READ);
        if (pngle_feed(data.decoder, bufinfo.buf, bufinfo.len) < 0) {
            mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("png decompress failed: %s"), pngle_error(data.decoder));
        }
    } else {
        const char *filename = mp_obj_str_get_str(args[1]);
        data.file = mp_open(filename, "rb");
        // Reuse the DMA staging area once the hardware is idle.
        char *buf = (char *)self->dma_buffer;
        size_t remain = 0;
        mp_int_t len;
        while ((len = mp_readinto(data.file, buf + remain, self->dma_buffer_size - remain)) > 0) {
            int fed = pngle_feed(data.decoder, buf, remain + len);
            if (fed < 0) {
                mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("png decompress failed: %s"), pngle_error(data.decoder));
            }
            remain = remain + len - fed;
            if (remain) {
                memmove(buf, buf + fed, remain);
            }
        }
    }
    uint64_t expected = (uint64_t)pngle_get_width(data.decoder) * pngle_get_height(data.decoder);
    if (!data.done || !expected || data.pixels != expected) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("incomplete PNG image"));
    }
    nlr_pop_jump_callback(true);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_png_obj, 4, 4, s3lcd_png);

// Keep the stream in the per-call encoder from the moment open succeeds.
// Resolve methods lazily so even a missing stream method reaches cleanup.
static void *png_output_open(const char *filename) {
    mp_obj_t args[] = {mp_obj_new_str(filename, strlen(filename)), mp_obj_new_str("w+b", 3)};
    return MP_OBJ_TO_PTR(mp_vfs_open(2, args, (mp_map_t *)&mp_const_empty_map));
}

static void png_output_close(PNGFILE *file) {
    mp_obj_t stream = MP_OBJ_FROM_PTR(file->fHandle);
    file->fHandle = NULL;  // A failing close must not be retried during unwinding.
    mp_obj_t args[2];
    mp_load_method(stream, MP_QSTR_close, args);
    mp_call_method_n_kw(0, 0, args);
}

static int32_t png_output_write(PNGFILE *file, uint8_t *buffer, int32_t length) {
    mp_obj_t args[3];
    mp_load_method(MP_OBJ_FROM_PTR(file->fHandle), MP_QSTR_write, args);
    args[2] = mp_obj_new_bytes(buffer, length);
    mp_obj_t result = mp_call_method_n_kw(1, 0, args);
    if (result == mp_const_none || mp_obj_get_int(result) != length) {
        mp_raise_OSError(MP_EIO);
    }
    return length;
}

static int32_t png_output_read(PNGFILE *file, uint8_t *buffer, int32_t length) {
    // PNGenc reads the compressed data back to compute the IDAT checksum.
    mp_obj_t args[3];
    mp_load_method(MP_OBJ_FROM_PTR(file->fHandle), MP_QSTR_readinto, args);
    args[2] = mp_call_function_1(MP_OBJ_FROM_PTR(&mp_type_bytearray), MP_OBJ_NEW_SMALL_INT(length));
    mp_obj_t result = mp_call_method_n_kw(1, 0, args);
    mp_buffer_info_t data;
    mp_get_buffer_raise(args[2], &data, MP_BUFFER_READ);
    if (result == mp_const_none || mp_obj_get_int(result) != length || data.len < (size_t)length) {
        mp_raise_OSError(MP_EIO);
    }
    memcpy(buffer, data.buf, length);
    return length;
}

static int32_t png_output_seek(PNGFILE *file, int32_t position) {
    mp_obj_t args[4];
    mp_load_method(MP_OBJ_FROM_PTR(file->fHandle), MP_QSTR_seek, args);
    args[2] = mp_obj_new_int(position);
    args[3] = MP_OBJ_NEW_SMALL_INT(SEEK_SET);
    if (mp_obj_get_int(mp_call_method_n_kw(2, 0, args)) != position) {
        mp_raise_OSError(MP_EIO);
    }
    return position;
}

typedef struct {
    nlr_jump_callback_node_t cleanup;
    PNGIMAGE *encoder;
    size_t size_bytes;
} png_output_t;

static void png_output_cleanup(void *context) {
    png_output_t *output = context;
    PNGFILE file = output->encoder->PNGFile;
    m_del(uint8_t, output->encoder, output->size_bytes);
    if (file.fHandle) {
        // Only an earlier exception leaves an open handle here. Preserve it
        // even if the stream also raises while being closed.
        nlr_buf_t nlr;
        if (nlr_push(&nlr) == 0) {
            png_output_close(&file);
            nlr_pop();
        }
    }
}

///
/// .png_write(filename {, x, y, width, height})
/// Save the entire framebuffer or the specified rectangle as a PNG file.
/// Return the file size in bytes, or zero for an empty or out-of-bounds rectangle.
///

static mp_obj_t s3lcd_png_write(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    const char *filename = mp_obj_str_get_str(args[1]);
    if (n_args != 2 && n_args != 6) {
        mp_raise_TypeError(MP_ERROR_TEXT("png_write requires either 1 or 5 arguments"));
    }
    OPTIONAL_ARG(2, mp_int_t, mp_obj_get_int, x, 0)
    OPTIONAL_ARG(3, mp_int_t, mp_obj_get_int, y, 0)
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, width, self->width)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, height, self->height)

    if (width <= 0 || height <= 0 || x < 0 || y < 0 ||
        width > self->width - x || height > self->height - y) {
        return MP_OBJ_NEW_SMALL_INT(0);
    }
    // PNGenc stores a filter byte followed by three bytes per pixel.
    if (width > (PNG_MAX_BUFFERED_PIXELS - 1) / 3) {
        mp_raise_ValueError(MP_ERROR_TEXT("PNG row too wide"));
    }

    // Allocate the encoder and its RGB888 scratch row together.
    size_t size_bytes = sizeof(PNGIMAGE) + 3 * width;
    PNGIMAGE *png = m_malloc(size_bytes);
    png_output_t output = {.encoder = png, .size_bytes = size_bytes};
    nlr_push_jump_callback(&output.cleanup, png_output_cleanup);
    // PNG_openFile zeroes the encoder before calling the open callback.
    if (PNG_openFile(png, filename, png_output_open, png_output_close, png_output_read,
        png_output_write, png_output_seek) != PNG_SUCCESS) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Error opening output file"));
    }
    int rc = PNG_encodeBegin(png, width, height, PNG_PIXEL_TRUECOLOR, 24, NULL, 9);
    for (int row = 0; row < height && rc == PNG_SUCCESS; ++row) {
        uint16_t *pixels = self->frame_buffer + (y + row) * self->width + x;
        rc = PNG_addRGB565Line(png, pixels, png + 1, row);
    }
    if (rc != PNG_SUCCESS || png->iError != PNG_SUCCESS) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("PNG encoding failed"));
    }
    int data_size = PNG_close(png);
    nlr_pop_jump_callback(true);
    return mp_obj_new_int(data_size);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_png_write_obj, 2, 6, s3lcd_png_write);

// Floor division rounds negative fractions down. Divide magnitudes first
// to preserve polygon_center's truncation toward zero.
static mp_obj_t centroid_quotient(mp_obj_t moment, mp_obj_t divisor) {
    mp_obj_t zero = MP_OBJ_NEW_SMALL_INT(0);
    bool negative = mp_binary_op(MP_BINARY_OP_LESS, moment, zero) !=
                    mp_binary_op(MP_BINARY_OP_LESS, divisor, zero);
    mp_obj_t quotient = mp_binary_op(MP_BINARY_OP_FLOOR_DIVIDE,
        mp_unary_op(MP_UNARY_OP_ABS, moment), mp_unary_op(MP_UNARY_OP_ABS, divisor));
    return negative ? mp_unary_op(MP_UNARY_OP_NEGATIVE, quotient) : quotient;
}

static mp_obj_t centroid_moment(mp_obj_t sum, mp_obj_t a, mp_obj_t b, mp_obj_t cross) {
    mp_obj_t term = mp_binary_op(MP_BINARY_OP_MULTIPLY, mp_binary_op(MP_BINARY_OP_ADD, a, b), cross);
    return mp_binary_op(MP_BINARY_OP_ADD, sum, term);
}

///
/// .polygon_center(polygon)
/// Return the center of a polygon as an (x, y) tuple
/// required parameters:
/// -- polygon: a list of (x, y) tuples
///

static mp_obj_t s3lcd_polygon_center(size_t n_args, const mp_obj_t *args) {
    size_t poly_len;
    mp_obj_t *polygon;
    mp_obj_get_array(args[1], &poly_len, &polygon);

    if (!poly_len) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Polygon data error"));
    }

    // Keep the shoelace sums exact. Even a triangle's first moment can
    // exceed 2^53. MicroPython promotes small integers when needed.
    mp_obj_t twice_area = MP_OBJ_NEW_SMALL_INT(0);
    mp_obj_t moment_x = twice_area, moment_y = twice_area;
    mp_obj_t prev_x = twice_area, prev_y = twice_area;
    for (size_t i = 0; i <= poly_len; i++) {
        size_t count;
        mp_obj_t *point;
        mp_obj_get_array(polygon[i == poly_len ? 0 : i], &count, &point);
        if (count < 2) {
            mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Polygon data error"));
        }

        mp_obj_t x = mp_obj_is_int(point[0]) ? point[0] : mp_obj_new_int(mp_obj_get_int(point[0]));
        mp_obj_t y = mp_obj_is_int(point[1]) ? point[1] : mp_obj_new_int(mp_obj_get_int(point[1]));
        if (i != 0) {
            mp_obj_t cross = mp_binary_op(MP_BINARY_OP_SUBTRACT,
                mp_binary_op(MP_BINARY_OP_MULTIPLY, prev_x, y),
                mp_binary_op(MP_BINARY_OP_MULTIPLY, prev_y, x));
            twice_area = mp_binary_op(MP_BINARY_OP_ADD, twice_area, cross);
            moment_x = centroid_moment(moment_x, prev_x, x, cross);
            moment_y = centroid_moment(moment_y, prev_y, y, cross);
        }
        prev_x = x;
        prev_y = y;
    }

    if (!mp_obj_is_true(twice_area)) {
        mp_raise_ValueError(MP_ERROR_TEXT("polygon has zero area"));
    }
    mp_obj_t divisor = mp_binary_op(MP_BINARY_OP_MULTIPLY, MP_OBJ_NEW_SMALL_INT(3), twice_area);
    mp_obj_t center[2] = {
        centroid_quotient(moment_x, divisor),
        centroid_quotient(moment_y, divisor),
    };
    return mp_obj_new_tuple(2, center);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_polygon_center_obj, 2, 2, s3lcd_polygon_center);

#include "s3lcd_polygon.h"

typedef struct {
    nlr_jump_callback_node_t cleanup;
    polygon_t polygon;
} polygon_work_t;

static void polygon_cleanup(void *context) {
    polygon_work_t *work = context;
    m_del(point_t, work->polygon.points, work->polygon.length);
}

static mp_obj_t render_polygon(size_t n_args, const mp_obj_t *args, bool filled) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    size_t count;
    mp_obj_t *vertices;
    mp_obj_get_array(args[1], &count, &vertices);
    if (!count || count > INT_MAX || count > SIZE_MAX / sizeof(point_t)) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Polygon data error"));
    }
    mp_int_t x = mp_obj_get_int(args[2]);
    mp_int_t y = mp_obj_get_int(args[3]);
    OPTIONAL_ARG(4, mp_int_t, mp_obj_get_int, color, WHITE)
    OPTIONAL_ARG(5, mp_int_t, mp_obj_get_int, alpha, 255)
    mp_float_t angle = 0;
    if (n_args > 6) {
        if (mp_obj_is_float(args[6])) {
            angle = mp_obj_float_get(args[6]);
        } else if (mp_obj_is_int(args[6])) {
            angle = (mp_float_t)mp_obj_get_int(args[6]);
        }
    }
    OPTIONAL_ARG(7, mp_int_t, mp_obj_get_int, cx, 0)
    OPTIONAL_ARG(8, mp_int_t, mp_obj_get_int, cy, 0)

    point_t *points = m_new(point_t, count);
    polygon_work_t work = {.polygon = {count, points}};
    nlr_push_jump_callback(&work.cleanup, polygon_cleanup);
    for (size_t i = 0; i < count; ++i) {
        size_t fields;
        mp_obj_t *vertex;
        mp_obj_get_array(vertices[i], &fields, &vertex);
        if (fields < 2) {
            mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Polygon data error"));
        }
        points[i].x = polygon_coordinate(mp_obj_get_int(vertex[0]));
        points[i].y = polygon_coordinate(mp_obj_get_int(vertex[1]));
    }
    // Rounding a rotated line can create a spurious triangle.
    if (filled && !has_noncollinear_points(points, count)) {
        nlr_pop_jump_callback(true);
        return mp_const_none;
    }
    if (angle != 0) {
        rotate_polygon(&work.polygon, (point_t){polygon_coordinate(cx), polygon_coordinate(cy)}, angle);
        if (filled && !has_noncollinear_points(points, count)) {
            nlr_pop_jump_callback(true);
            return mp_const_none;
        }
    }
    // Reduce wrapped origins before adding signed vertex coordinates.
    if (self->options & OPTIONS_WRAP_H) x = mod(x, self->width);
    if (self->options & OPTIONS_WRAP_V) y = mod(y, self->height);
    if (filled) {
        polygon_fill(self, &work.polygon, x, y, color, alpha);
    } else {
        polygon_outline(self, points, count, x, y, color, alpha);
    }
    nlr_pop_jump_callback(true);
    return mp_const_none;
}

///
/// .polygon(polygon, x, y {, color, alpha, angle, cx, cy})
/// Draw a polygon.
/// required parameters:
/// -- polygon: a list of points [(x1, y1), (x2, y2), ...]
/// -- x: x coordinate
/// -- y: y coordinate
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
/// -- angle: signed angle in radians
/// -- cx: x coordinate of the center of rotation
/// -- cy: y coordinate of the center of rotation
///

static mp_obj_t s3lcd_polygon(size_t n_args, const mp_obj_t *args) {
    return render_polygon(n_args, args, false);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_polygon_obj, 4, 9, s3lcd_polygon);

//
//  filled convex polygon
//

///
/// .fill_polygon(polygon, x, y {, color, alpha, angle, cx, cy})
/// Draw a filled polygon.
/// required parameters:
/// -- polygon: a list of points [(x1, y1), (x2, y2), ...]
/// -- x: x coordinate
/// -- y: y coordinate
/// optional parameters:
/// -- color: color
/// -- alpha: alpha
/// -- angle: signed angle in radians
/// -- cx: x coordinate of the center of rotation
/// -- cy: y coordinate of the center of rotation
///

static mp_obj_t s3lcd_fill_polygon(size_t n_args, const mp_obj_t *args) {
    return render_polygon(n_args, args, true);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_fill_polygon_obj, 4, 9, s3lcd_fill_polygon);

unsigned char reverse(unsigned char b) {
   b = (b & 0xF0) >> 4 | (b & 0x0F) << 4;
   b = (b & 0xCC) >> 2 | (b & 0x33) << 2;
   b = (b & 0xAA) >> 1 | (b & 0x55) << 1;
   return b;
}

///
/// .dma_buffers({count})
/// Return the active SPI or I80 staging buffer count after initialization.
/// Optional parameters:
/// -- count: Select 1 or 2 staging buffers between transfers. Omit to query.
///
// Query or select staging buffers between frames. The pipeline owns both
// pointers until its last transfer drains, even while Python is drawing.
static mp_obj_t s3lcd_dma_buffers(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(args[0]);
    if (!mp_obj_is_type(self->bus, &s3lcd_i80_bus_type)
        && !mp_obj_is_type(self->bus, &s3lcd_spi_bus_type)) {
        mp_raise_msg(&mp_type_NotImplementedError, MP_ERROR_TEXT("requires SPI or I80"));
    }
    if (!self->panel_handle || !self->dma.done || !self->dma_buffer) {
        mp_raise_OSError(MP_ENODEV);
    }
    if (n_args == 2) {
        require_dma_idle(self);
        mp_int_t count = mp_obj_get_int(args[1]);
        if (count == 2) {
            if (!self->dma_buffer_alt) {
                self->dma_buffer_alt = heap_caps_malloc(self->dma_buffer_size, MALLOC_CAP_DMA);
                if (!self->dma_buffer_alt) {
                    mp_raise_OSError(MP_ENOMEM);
                }
            }
        } else if (count == 1) {
            free(self->dma_buffer_alt);
            self->dma_buffer_alt = NULL;
        } else {
            mp_raise_ValueError(MP_ERROR_TEXT("expected one or two DMA buffers"));
        }
    }
    return MP_OBJ_NEW_SMALL_INT(self->dma_buffer_alt ? 2 : 1);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_dma_buffers_obj, 1, 2, s3lcd_dma_buffers);

// Keep panel errors as status codes until any concurrent PSRAM copy has
// drained. A MicroPython exception here could leave GDMA writing to memory.
static esp_err_t dma_show_rows(s3lcd_obj_t *self, int width, int height, unsigned turn,
    int y0, int count) {
    const uint16_t *src = self->frame_buffer + (size_t)y0 * width;
    uint16_t *dst = self->dma_buffer;
    for (int y = 0; y < count; y += self->dma_rows) {
        int rows = MIN(self->dma_rows, count - y);
        size_t pixels = (size_t)rows * width;
        // With two buffers the previous transfer runs during this copy.
        if (turn) {
            s3lcd_dma_rotate(dst, self->frame_buffer, width, height, y0 + y, rows, turn, self->swap_color_bytes);
        } else if (self->swap_color_bytes) {
            for (size_t i = 0; i < pixels; ++i) {
                dst[i] = _swap_bytes(src[i]);
            }
        } else {
            memcpy(dst, src, pixels * sizeof(*dst));
        }
        src += pixels;

        if (!s3lcd_dma_wait(&self->dma)) {
            return ESP_ERR_TIMEOUT;
        }
        self->dma.state = S3LCD_DMA_BUSY;
        esp_err_t err = esp_lcd_panel_draw_bitmap(self->panel_handle, 0, y, width, y + rows, dst);
        if (err != ESP_OK) {
            // A failed submission is not proof that no DMA was queued.
            self->dma.state = S3LCD_DMA_FAULT;
            return err;
        }
        if (self->dma_buffer_alt) {
            dst = dst == self->dma_buffer ? self->dma_buffer_alt : self->dma_buffer;
        } else if (!s3lcd_dma_wait(&self->dma)) {
            // Single staging buffer: finish before reusing its storage.
            return ESP_ERR_TIMEOUT;
        }
    }
    return s3lcd_dma_wait(&self->dma) ? ESP_OK : ESP_ERR_TIMEOUT;
}

static esp_err_t dma_show(s3lcd_obj_t *self) {
    unsigned turn = self->software_rotation ? self->rotation % 4 : 0;
    int width = (turn & 1) ? self->height : self->width;
    int height = (turn & 1) ? self->width : self->height;
    if (self->dual_cs[0] < 0) {
        return dma_show_rows(self, width, height, turn, 0, height);
    }

    // The first panel is mounted upside down. Rotating the whole frame
    // another 180 degrees puts its half at the same offset as panel two.
    // Each call waits for the final DMA completion before CS can change.
    int half = height / 2;
    gpio_set_level(self->dual_cs[1], 1);
    esp_err_t err = dma_show_rows(self, width, height, turn ^ 2, half, half);
    if (err != ESP_OK) {
        return err;
    }
    gpio_set_level(self->dual_cs[0], 1);
    gpio_set_level(self->dual_cs[1], 0);
    err = dma_show_rows(self, width, height, turn, half, half);
    if (err != ESP_OK) {
        return err;
    }
    gpio_set_level(self->dual_cs[0], 0);
    return ESP_OK;
}

static void check_show(esp_err_t err) {
    if (err == ESP_ERR_TIMEOUT) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    if (err != ESP_OK) {
        mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("LCD show: %s"), esp_err_to_name(err));
    }
}

// Full redraws only. Worker owns a private descriptor and never calls Python.
typedef struct {
    s3lcd_obj_t panel;
    SemaphoreHandle_t start, done;
    esp_err_t status;
} pipeline_job_t;

static void pipeline_sender(void *arg) {
    pipeline_job_t *job = arg;
    for (;;) {
        xSemaphoreTake(job->start, portMAX_DELAY);
        if (!job->panel.frame_buffer) {
            xSemaphoreGive(job->done);
            vTaskDelete(NULL);
            return;
        }
        job->status = dma_show(&job->panel);
        xSemaphoreGive(job->done);
    }
}

// Keep the NLR frame local. Even an exception in draw must drain the
// pending transfer before releasing the staging buffers or the worker.
static void *pipeline_draw_next(mp_obj_t draw) {
    nlr_buf_t nlr;
    if (nlr_push(&nlr) == 0) {
        mp_call_function_0(draw);
        nlr_pop();
        return NULL;
    }
    return nlr.ret_val;
}

///
/// .pipeline(draw, count)
/// Overlap full-frame drawing with SPI or I80 DMA on one panel.
/// Required parameters:
/// -- draw: Zero-argument callback that redraws the entire frame without calling show().
/// -- count: Positive number of frames. The last transfer finishes before return.
///
static mp_obj_t s3lcd_pipeline(mp_obj_t obj, mp_obj_t draw, mp_obj_t count) {
    s3lcd_obj_t *d = drawing_display(obj);
    int n = mp_obj_get_int(count);
    require_dma_idle(d);
    bool supported = mp_obj_is_type(d->bus, &s3lcd_spi_bus_type)
        || mp_obj_is_type(d->bus, &s3lcd_i80_bus_type);
    if (n < 1 || !supported ||
        !d->panel_handle || !d->dma.done || d->dual_cs[0] >= 0 || d->software_rotation) {
        mp_raise_ValueError(MP_ERROR_TEXT("expected initialized single SPI or I80 display and positive count"));
    }
    if (!mp_obj_is_callable(draw)) {
        mp_raise_TypeError(MP_ERROR_TEXT("expected draw callback"));
    }
    pipeline_job_t *job = m_new_obj(pipeline_job_t);
    job->panel = *d;
    job->panel.frame_buffer = m_malloc(d->frame_buffer_size);
    job->start = xSemaphoreCreateBinary();
    job->done = xSemaphoreCreateBinary();
    // SPI post_cb gives the semaphore before the ISR retires its transaction.
    // Stay on the bus init core: a higher-priority sender runs after ISR exit
    // and sleeps between DMA chunks, letting the VM render in those gaps.
    if (!job->start || !job->done || xTaskCreatePinnedToCore(pipeline_sender, "s3lcdDMA",
            4096, job, 5, NULL, d->dma_init_core) != pdPASS) {
        if (job->start) {
            vSemaphoreDelete(job->start);
        }
        if (job->done) {
            vSemaphoreDelete(job->done);
        }
        m_free(job->panel.frame_buffer);
        m_del_obj(pipeline_job_t, job);
        mp_raise_OSError(MP_ENOMEM);
    }
    d->dma.state = S3LCD_DMA_BUSY;
    void *error = pipeline_draw_next(draw);
    esp_err_t status = ESP_OK;
    for (int i = 0; !error && i < n; ++i) {
        uint16_t *tmp = job->panel.frame_buffer;
        job->panel.frame_buffer = d->frame_buffer;
        d->frame_buffer = tmp;
        xSemaphoreGive(job->start);
        if (i + 1 < n) {
            error = pipeline_draw_next(draw);
        }
        xSemaphoreTake(job->done, portMAX_DELAY);
        status = job->status;
        if (status != ESP_OK) {
            break;
        }
    }
    uint16_t *unused = job->panel.frame_buffer;
    job->panel.frame_buffer = NULL;
    xSemaphoreGive(job->start);
    xSemaphoreTake(job->done, portMAX_DELAY);
    vSemaphoreDelete(job->start);
    vSemaphoreDelete(job->done);
    d->dma.state = job->panel.dma.state;
    if (!error && status == ESP_OK) {
        uint16_t *tmp = d->frame_buffer;
        d->frame_buffer = unused;
        unused = tmp;
    }
    m_free(unused);
    m_del_obj(pipeline_job_t, job);
    if (error) {
        nlr_jump(error);
    }
    check_show(status);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(s3lcd_pipeline_obj, s3lcd_pipeline);

///
/// .show()
/// Show the framebuffer.
///

static mp_obj_t s3lcd_show(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    require_dma_idle(self);
#if S3LCD_HAS_RGB
    if (mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)) {
        if (!self->panel_handle) {
            mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("RGB panel not ready"));
        }
        esp_err_t err;
        if (self->bus_handle.rgb.vsync) {
            err = s3lcd_rgb_present(&self->bus_handle.rgb, &self->copy, self->panel_handle,
                self->frame_buffer, self->width, self->height, self->rotation % 4);
            s3lcd_rgb_bus_obj_t *bus = MP_OBJ_TO_PTR(self->bus);
            if (bus->zero_copy) {
                uint16_t *presented = self->frame_buffer;
                self->frame_buffer = err == ESP_OK ? self->bus_handle.rgb.fb[self->bus_handle.rgb.back] : NULL;
                if (err == ESP_OK && self->dirty_tiles) {
                    dirty_sync(self->dirty_tiles, self->frame_buffer, presented, self->width, self->height);
                }
            }
        } else {
            err = esp_lcd_panel_draw_bitmap(self->panel_handle,
                0, 0, self->width, self->height, self->frame_buffer);
        }
        if (err != ESP_OK) {
            mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("RGB show: %s"), esp_err_to_name(err));
        }
        return mp_const_none;
    }
#endif
    if (!self->panel_handle || !self->dma.done) {
        mp_raise_OSError(MP_ENODEV);
    }
    check_show(dma_show(self));
    return mp_const_none;
}

static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_show_obj, 1, 1, s3lcd_show);

#if S3LCD_HAS_RGB
typedef struct {
    s3lcd_obj_t *display;
    esp_err_t status;
    bool started;
} scroll_present_t;

static void present_during_copy(void *arg) {
    scroll_present_t *panel = arg;
    panel->started = true;
    panel->status = dma_show(panel->display);
}

static bool copy_and_show(void *arg, void *dst, const void *src, size_t bytes) {
    scroll_present_t *panel = arg;
    return s3lcd_copy_overlap(&panel->display->copy, dst, src, bytes, present_during_copy, panel);
}

static mp_obj_t scroll_dma_impl(size_t n_args, const mp_obj_t *args, bool present) {
    s3lcd_obj_t *self = drawing_display(args[0]);
    if (self->dma.state == S3LCD_DMA_BUSY) {
        mp_raise_OSError(MP_EBUSY);
    }
    int dx = mp_obj_get_int(args[1]);
    int dy = mp_obj_get_int(args[2]);
    OPTIONAL_ARG(3, int, mp_obj_get_int, fill, 0)
    int w = self->width, h = self->height;
    s3lcd_rgb_bus_obj_t *rgb = mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)
        ? MP_OBJ_TO_PTR(self->bus) : NULL;
    if (rgb && rgb->zero_copy) {
        if (rgb->dirty_tracking || self->rotation) {
            mp_raise_ValueError(MP_ERROR_TEXT("direct scroll_dma requires rotation 0 without dirty_tracking"));
        }
        if (present) {
            s3lcd_show(1, args);
        }
        s3lcd_rgb_buffers_t *buffers = &self->bus_handle.rgb;
        if (!buffers->safe_after_us) {
            mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("scroll_dma requires a displayed frame"));
        }
        if (!scroll_from_front(self->frame_buffer, buffers->fb[buffers->back ^ 1],
            w, h, dx, dy, n_args > 3, fill, s3lcd_copy, &self->copy)) {
            self->frame_buffer = NULL;
            mp_raise_OSError(MP_ETIMEDOUT);
        }
        return mp_const_none;
    }

    // RGB presentation can use this same copier, so serialize it.
    if (present && rgb) {
        s3lcd_show(1, args);
        present = false;
    }
    if (present) {
        require_dma_idle(self);
        if (!self->panel_handle || !self->dma.done) {
            mp_raise_OSError(MP_ENODEV);
        }
    }

    bool eligible = (dx || dy) && dx > -w && dx < w && dy > -h && dy < h
        && s3lcd_copy_prepare(&self->copy, self->frame_buffer, (size_t)w * (h - abs(dy)) * 2);
    if (eligible && !self->scroll_buffer) {
        self->scroll_buffer = m_malloc_maybe(self->frame_buffer_size);
    }
    if (!eligible || !self->scroll_buffer) {
        if (present) {
            s3lcd_show(1, args);
        }
        return s3lcd_scroll(n_args, args);
    }

    scroll_present_t panel = { .display = self, .status = ESP_OK };
    bool ok = scroll_from_front(self->scroll_buffer, self->frame_buffer, w, h, dx, dy,
        n_args > 3, fill, present ? copy_and_show : s3lcd_copy,
        present ? (void *)&panel : (void *)&self->copy);
    check_show(panel.status);
    if (!ok) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    // A CPU copy skipped the callback. The current frame is still intact.
    if (present && !panel.started) {
        check_show(dma_show(self));
    }
    uint16_t *old = self->frame_buffer;
    self->frame_buffer = self->scroll_buffer;
    self->scroll_buffer = old;
    return mp_const_none;
}

///
/// .scroll_dma(xstep, ystep {, fill})
/// Shift the drawing buffer using a reusable second surface when available.
/// On zero-copy RGB, shift the last displayed frame instead. Draw new content
/// after this call, then call show(). Omit fill to preserve exposed pixels.
///
static mp_obj_t s3lcd_scroll_dma(size_t n_args, const mp_obj_t *args) {
    return scroll_dma_impl(n_args, args, false);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_scroll_dma_obj, 3, 4, s3lcd_scroll_dma);

///
/// .show_scroll_dma(xstep, ystep {, fill})
/// Show the current frame and prepare the shifted drawing buffer for the next
/// frame. Equivalent to show() followed by scroll_dma(). On SPI, QSPI and I80
/// the transfer can overlap the shift. RGB runs both operations sequentially.
/// Omit fill to preserve exposed pixels. Both operations finish before return.
/// Draw the new edge after this call and use show() to present the last frame.
///
static mp_obj_t s3lcd_show_scroll_dma(size_t n_args, const mp_obj_t *args) {
    return scroll_dma_impl(n_args, args, true);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_show_scroll_dma_obj, 3, 4, s3lcd_show_scroll_dma);
#endif

///
/// .deinit()
/// Deinitialize the display and free allocated memory.
///

static mp_obj_t s3lcd_deinit(size_t n_args, const mp_obj_t *args) {
    s3lcd_obj_t *self = MP_OBJ_TO_PTR(args[0]);
    if (self->dma.state == S3LCD_DMA_BUSY) {
        mp_raise_OSError(MP_EBUSY);
    }

    if (s3lcd_copy_deinit(&self->copy) != ESP_OK) {
        mp_raise_OSError(MP_EBUSY);
    }
    m_free(self->scroll_buffer);
    self->scroll_buffer = NULL;
#if S3LCD_HAS_RGB
    if (mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)) {
        if (self->panel_handle) {
            esp_lcd_panel_del(self->panel_handle);
            self->panel_handle = NULL;
        }
        s3lcd_rgb_buffers_deinit(&self->bus_handle.rgb);
        self->dirty_tiles = NULL;
        // Panel deletion releases direct buffers. The GC owns any other buffers.
        self->frame_buffer = NULL;
        self->dma_buffer = NULL;
        return mp_const_none;
    }
#endif
    if (!self->dma.done) {
        // Constructed but never initialized, or already deinitialized.
        free(self->dma_buffer);
        self->dma_buffer = NULL;
        return mp_const_none;
    }
    s3lcd_dma_poll_late(&self->dma);
    require_dma_idle(self);
    if (self->panel_handle) {
        esp_lcd_panel_del(self->panel_handle);
        self->panel_handle = NULL;
    }
    if (self->io_handle) {
        // IDF drains completed transactions before detaching the ISR.
        if (esp_lcd_panel_io_del(self->io_handle) != ESP_OK) {
            mp_raise_OSError(MP_EIO);
        }
        self->io_handle = NULL;
    }
    vSemaphoreDelete(self->dma.done);
    self->dma.done = NULL;

    if (mp_obj_is_type(self->bus, &s3lcd_i80_bus_type)) {
        esp_lcd_del_i80_bus(self->bus_handle.i80);
        self->bus_handle.i80 = NULL;
    } else if (mp_obj_is_type(self->bus, &s3lcd_spi_bus_type)) {
        s3lcd_spi_bus_obj_t *config = MP_OBJ_TO_PTR(self->bus);
        if (self->dual_cs[0] >= 0) {
            for (int i = 0; i < 2; ++i) {
                gpio_set_level(self->dual_cs[i], 1);
                gpio_reset_pin(self->dual_cs[i]);
            }
        }
        spi_bus_free(config->spi_host);
        self->bus_handle.spi = 0;
    }

    m_free(self->work);
    self->work = NULL;

    m_free(self->frame_buffer);
    self->frame_buffer = NULL;
    self->frame_buffer_size = 0;

    free(self->dma_buffer_alt);
    self->dma_buffer_alt = NULL;
    free(self->dma_buffer);
    self->dma_buffer = NULL;
    self->dma_buffer_size = 0;
    self->dma_rows = 0;

    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(s3lcd_deinit_obj, 1, 1, s3lcd_deinit);

static const mp_rom_map_elem_t s3lcd_locals_dict_table[] = {
    {MP_ROM_QSTR(MP_QSTR_write), MP_ROM_PTR(&s3lcd_write_obj)},
    {MP_ROM_QSTR(MP_QSTR_write_len), MP_ROM_PTR(&s3lcd_write_len_obj)},
    {MP_ROM_QSTR(MP_QSTR_reset), MP_ROM_PTR(&s3lcd_reset_obj)},
    {MP_ROM_QSTR(MP_QSTR_inversion_mode), MP_ROM_PTR(&s3lcd_inversion_mode_obj)},
    {MP_ROM_QSTR(MP_QSTR_idle_mode), MP_ROM_PTR(&s3lcd_idle_mode_obj)},
    {MP_ROM_QSTR(MP_QSTR_map_bitarray_to_rgb565), MP_ROM_PTR(&s3lcd_map_bitarray_to_rgb565_obj)},
    {MP_ROM_QSTR(MP_QSTR_init), MP_ROM_PTR(&s3lcd_init_obj)},
    {MP_ROM_QSTR(MP_QSTR_pixel), MP_ROM_PTR(&s3lcd_pixel_obj)},
    {MP_ROM_QSTR(MP_QSTR_line), MP_ROM_PTR(&s3lcd_line_obj)},
    {MP_ROM_QSTR(MP_QSTR_blit_buffer), MP_ROM_PTR(&s3lcd_blit_buffer_obj)},
    {MP_ROM_QSTR(MP_QSTR_draw), MP_ROM_PTR(&s3lcd_draw_obj)},
    {MP_ROM_QSTR(MP_QSTR_draw_len), MP_ROM_PTR(&s3lcd_draw_len_obj)},
    {MP_ROM_QSTR(MP_QSTR_bitmap), MP_ROM_PTR(&s3lcd_bitmap_obj)},
    {MP_ROM_QSTR(MP_QSTR_fill_rect), MP_ROM_PTR(&s3lcd_fill_rect_obj)},
    {MP_ROM_QSTR(MP_QSTR_clear), MP_ROM_PTR(&s3lcd_clear_obj)},
    {MP_ROM_QSTR(MP_QSTR_fill), MP_ROM_PTR(&s3lcd_fill_obj)},
    {MP_ROM_QSTR(MP_QSTR_hline), MP_ROM_PTR(&s3lcd_hline_obj)},
    {MP_ROM_QSTR(MP_QSTR_vline), MP_ROM_PTR(&s3lcd_vline_obj)},
    {MP_ROM_QSTR(MP_QSTR_fill_circle), MP_ROM_PTR(&s3lcd_fill_circle_obj)},
    {MP_ROM_QSTR(MP_QSTR_circle), MP_ROM_PTR(&s3lcd_circle_obj)},
    {MP_ROM_QSTR(MP_QSTR_rect), MP_ROM_PTR(&s3lcd_rect_obj)},
    {MP_ROM_QSTR(MP_QSTR_text), MP_ROM_PTR(&s3lcd_text_obj)},
    {MP_ROM_QSTR(MP_QSTR_rotation), MP_ROM_PTR(&s3lcd_rotation_obj)},
    {MP_ROM_QSTR(MP_QSTR_width), MP_ROM_PTR(&s3lcd_width_obj)},
    {MP_ROM_QSTR(MP_QSTR_height), MP_ROM_PTR(&s3lcd_height_obj)},
    {MP_ROM_QSTR(MP_QSTR_vscrdef), MP_ROM_PTR(&s3lcd_vscrdef_obj)},
    {MP_ROM_QSTR(MP_QSTR_vscsad), MP_ROM_PTR(&s3lcd_vscsad_obj)},
    {MP_ROM_QSTR(MP_QSTR_scroll), MP_ROM_PTR(&s3lcd_scroll_obj)},
#if S3LCD_HAS_RGB
    {MP_ROM_QSTR(MP_QSTR_show_scroll_dma), MP_ROM_PTR(&s3lcd_show_scroll_dma_obj)},
    {MP_ROM_QSTR(MP_QSTR_scroll_dma), MP_ROM_PTR(&s3lcd_scroll_dma_obj)},
#endif
    {MP_ROM_QSTR(MP_QSTR_jpg), MP_ROM_PTR(&s3lcd_jpg_obj)},
    {MP_ROM_QSTR(MP_QSTR_jpg_decode), MP_ROM_PTR(&s3lcd_jpg_decode_obj)},
    {MP_ROM_QSTR(MP_QSTR_png), MP_ROM_PTR(&s3lcd_png_obj)},
    {MP_ROM_QSTR(MP_QSTR_png_write), MP_ROM_PTR(&s3lcd_png_write_obj)},
    {MP_ROM_QSTR(MP_QSTR_polygon_center), MP_ROM_PTR(&s3lcd_polygon_center_obj)},
    {MP_ROM_QSTR(MP_QSTR_polygon), MP_ROM_PTR(&s3lcd_polygon_obj)},
    {MP_ROM_QSTR(MP_QSTR_fill_polygon), MP_ROM_PTR(&s3lcd_fill_polygon_obj)},
    {MP_ROM_QSTR(MP_QSTR_dma_buffers), MP_ROM_PTR(&s3lcd_dma_buffers_obj)},
    {MP_ROM_QSTR(MP_QSTR_pipeline), MP_ROM_PTR(&s3lcd_pipeline_obj)},
    {MP_ROM_QSTR(MP_QSTR_show), MP_ROM_PTR(&s3lcd_show_obj)},
#if S3LCD_HAS_RGB
    {MP_ROM_QSTR(MP_QSTR___del__), MP_ROM_PTR(&s3lcd_deinit_obj)},
#endif
    {MP_ROM_QSTR(MP_QSTR_deinit), MP_ROM_PTR(&s3lcd_deinit_obj)},
};
static MP_DEFINE_CONST_DICT(s3lcd_locals_dict, s3lcd_locals_dict_table);
/* methods end */

#if MICROPY_OBJ_TYPE_REPR == MICROPY_OBJ_TYPE_REPR_SLOT_INDEX

MP_DEFINE_CONST_OBJ_TYPE(
    s3lcd_type,
    MP_QSTR_ESPLCD,
    MP_TYPE_FLAG_NONE,
    print, s3lcd_print,
    make_new, s3lcd_make_new,
    locals_dict, &s3lcd_locals_dict);

#else

const mp_obj_type_t s3lcd_type = {
    {&mp_type_type},
    .name = MP_QSTR_ESPLCD,
    .print = s3lcd_print,
    .make_new = s3lcd_make_new,
    .locals_dict = (mp_obj_dict_t *)&s3lcd_locals_dict,
};

#endif

//
// Find the Rotation table for the given width and height
// return the first rotation table if no match is found.
//

s3lcd_rotation_t *set_rotations(uint16_t width, uint16_t height) {;
    for (int i=0; i < MP_ARRAY_SIZE(ROTATIONS); i++) {
        s3lcd_rotation_t *rotation;
        if ((rotation = ROTATIONS[i]) != NULL) {
            if (rotation->width == width && rotation->height == height) {
                return rotation;
            }
        }
    }
    return ROTATIONS[0];
}

///
/// ESPLCD(bus, width, height, *, reset=-1, rotations=..., rotation=0,
///        custom_init=..., color_space=RGB, inversion_mode=True, idle_mode=True,
///        dual_cs=None, software_rotation=False, dma_rows=16, options=0)
/// Omit rotations and custom_init to use built-in tables.
/// The constructor accepts idle_mode but does not apply it.
///

mp_obj_t s3lcd_make_new(const mp_obj_type_t *type,
    size_t n_args,
    size_t n_kw,
    const mp_obj_t *all_args) {
    enum {
        ARG_bus,
        ARG_width,
        ARG_height,
        ARG_reset,
        ARG_rotations,
        ARG_rotation,
        ARG_custom_init,
        ARG_color_space,
        ARG_inversion_mode,
        ARG_idle_mode,
        ARG_dual_cs,
        ARG_software_rotation,
        ARG_dma_rows,
        ARG_options,
        ARG_count,
    };

    static const mp_arg_t allowed_args[] = {
        {MP_QSTR_bus, MP_ARG_OBJ | MP_ARG_REQUIRED, {.u_obj = MP_OBJ_NULL}},
        {MP_QSTR_width, MP_ARG_INT | MP_ARG_REQUIRED, {.u_int = TFT_WIDTH}},
        {MP_QSTR_height, MP_ARG_INT | MP_ARG_REQUIRED, {.u_int = TFT_HEIGHT}},
        {MP_QSTR_reset, MP_ARG_INT | MP_ARG_KW_ONLY, {.u_int = -1}},
        {MP_QSTR_rotations, MP_ARG_OBJ | MP_ARG_KW_ONLY, {.u_obj = MP_OBJ_NULL}},
        {MP_QSTR_rotation, MP_ARG_INT | MP_ARG_KW_ONLY, {.u_int = 0}},
        {MP_QSTR_custom_init, MP_ARG_KW_ONLY | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL}},
        {MP_QSTR_color_space, MP_ARG_INT | MP_ARG_KW_ONLY, {.u_int = ESP_LCD_COLOR_SPACE_RGB}},
        {MP_QSTR_inversion_mode, MP_ARG_BOOL | MP_ARG_KW_ONLY, {.u_bool = true}},
        {MP_QSTR_idle_mode, MP_ARG_BOOL | MP_ARG_KW_ONLY, {.u_bool = true}},
        {MP_QSTR_dual_cs, MP_ARG_OBJ | MP_ARG_KW_ONLY, {.u_obj = mp_const_none}},
        {MP_QSTR_software_rotation, MP_ARG_BOOL | MP_ARG_KW_ONLY, {.u_bool = false}},
        {MP_QSTR_dma_rows, MP_ARG_INT | MP_ARG_KW_ONLY, {.u_int = 16}},
        {MP_QSTR_options, MP_ARG_INT | MP_ARG_KW_ONLY, {.u_int = 0}},
    };

    _Static_assert(ARG_count == MP_ARRAY_SIZE(allowed_args), "ESPLCD argument table mismatch");
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed_args)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args, MP_ARRAY_SIZE(allowed_args), allowed_args, args);

    if (args[ARG_dma_rows].u_int < 1 || args[ARG_dma_rows].u_int > UINT16_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid dma_rows"));
    }

    bool software_rotation = args[ARG_software_rotation].u_bool;
    if (software_rotation && (!mp_obj_is_type(args[ARG_bus].u_obj, &s3lcd_spi_bus_type) ||
        args[ARG_rotations].u_obj != MP_OBJ_NULL || args[ARG_width].u_int < 1 ||
        args[ARG_width].u_int > 4096 || args[ARG_height].u_int < 1 || args[ARG_height].u_int > 4096)) {
        mp_raise_ValueError(MP_ERROR_TEXT("software_rotation requires SPI and native dimensions without rotations"));
    }

    // create new object
#if S3LCD_HAS_RGB
    s3lcd_obj_t *self = mp_obj_malloc_with_finaliser(s3lcd_obj_t, type);
#else
    s3lcd_obj_t *self = m_new_obj(s3lcd_obj_t);
#endif
    memset(self, 0, sizeof(*self));
    self->base.type = &s3lcd_type;
    self->bus = args[ARG_bus].u_obj;

    // set s3lcd parameters
    self->software_rotation = software_rotation;
    self->dual_cs[0] = self->dual_cs[1] = -1;
    if (args[ARG_dual_cs].u_obj != mp_const_none) {
        if (!software_rotation || (args[ARG_height].u_int & 1)) {
            mp_raise_ValueError(MP_ERROR_TEXT("dual_cs requires software_rotation and even height"));
        }
        s3lcd_spi_bus_obj_t *spi = MP_OBJ_TO_PTR(self->bus);
        if (spi->cs_gpio_num != -1 || spi->quadwp_io_num >= 0 || spi->flags.octal_mode) {
            mp_raise_ValueError(MP_ERROR_TEXT("dual_cs requires SPI without hardware CS"));
        }
        mp_obj_t *pins;
        mp_obj_get_array_fixed_n(args[ARG_dual_cs].u_obj, 2, &pins);
        for (int i = 0; i < 2; ++i) {
            int pin = mp_obj_get_int(pins[i]);
            if (pin < 0 || pin >= GPIO_NUM_MAX || !GPIO_IS_VALID_OUTPUT_GPIO(pin) ||
                pin == spi->sclk_io_num || pin == spi->mosi_io_num || pin == spi->dc_gpio_num ||
                pin == args[ARG_reset].u_int || pin == self->dual_cs[0]) {
                mp_raise_ValueError(MP_ERROR_TEXT("invalid dual_cs pin"));
            }
            self->dual_cs[i] = pin;
        }
    }
    self->rst = args[ARG_reset].u_int;
    self->width = args[ARG_width].u_int;
    self->height = args[ARG_height].u_int;

    uint16_t longest_axis = ((self->width > self->height) ? self->width : self->height);
    self->dma_rows = args[ARG_dma_rows].u_int;
    self->dma_buffer_size = (size_t)self->dma_rows * (software_rotation ? self->width : longest_axis) * 2;
#if S3LCD_HAS_RGB
    if (mp_obj_is_type(self->bus, &s3lcd_rgb_bus_type)) {
        int w = args[ARG_width].u_int, h = args[ARG_height].u_int;
        if (w < 1 || w > 4096 || h < 1 || h > 4096 ||
            args[ARG_dma_rows].u_int < 1 || args[ARG_dma_rows].u_int > 4096 ||
            args[ARG_rotations].u_obj != MP_OBJ_NULL || args[ARG_custom_init].u_obj != MP_OBJ_NULL ||
            args[ARG_reset].u_int != -1 || args[ARG_color_space].u_int != ESP_LCD_COLOR_SPACE_RGB) {
            mp_raise_ValueError(MP_ERROR_TEXT("invalid RGB display configuration"));
        }
        s3lcd_rgb_bus_obj_t *bus = MP_OBJ_TO_PTR(self->bus);
        if (bus->zero_copy && args[ARG_rotation].u_int % 4) {
            mp_raise_ValueError(MP_ERROR_TEXT("zero_copy requires rotation 0"));
        }
    } else
#endif
    {
        self->dma_buffer = heap_caps_malloc(self->dma_buffer_size, MALLOC_CAP_DMA);
        if (self->dma_buffer == NULL) {
            mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("Failed to allocate DMA buffer"));
        }
        memset(self->dma_buffer, 0, self->dma_buffer_size);
        if (!software_rotation) {
            self->rotations = set_rotations(self->width, self->height);
        }
    }
    if (!self->rotations) {
        int w = self->width, h = self->height;
        // Generate native and transposed dimensions for SPI software rotation and RGB.
        self->rotations = m_new(s3lcd_rotation_t, 4);
        for (int r = 0; r < 4; ++r) {
            bool swap = r & 1;
            self->rotations[r] = (s3lcd_rotation_t) {
                .width = swap ? h : w, .height = swap ? w : h,
                .swap_xy = swap, .mirror_x = r == 1 || r == 2, .mirror_y = r >= 2,
            };
        }
    }
    self->rotations_len = 4;

    if (args[ARG_rotations].u_obj != MP_OBJ_NULL) {
        size_t len;
        mp_obj_t *rotations_array = MP_OBJ_NULL;
        mp_obj_get_array(args[ARG_rotations].u_obj, &len, &rotations_array);
        self->rotations_len = len;
        self->rotations = m_new(s3lcd_rotation_t, self->rotations_len);
        for (int i = 0; i < self->rotations_len; i++) {
            mp_obj_t *rotation_tuple = NULL;
            size_t rotation_tuple_len = 0;

            mp_obj_tuple_get(rotations_array[i], &rotation_tuple_len, &rotation_tuple);
            if (rotation_tuple_len != 7) {
                mp_raise_ValueError(MP_ERROR_TEXT("rotations tuple must have 7 elements"));
            }
            self->rotations[i].width = mp_obj_get_int(rotation_tuple[0]);
            self->rotations[i].height = mp_obj_get_int(rotation_tuple[1]);
            self->rotations[i].x_gap = mp_obj_get_int(rotation_tuple[2]);
            self->rotations[i].y_gap = mp_obj_get_int(rotation_tuple[3]);
            self->rotations[i].swap_xy = mp_obj_is_true(rotation_tuple[4]);
            self->rotations[i].mirror_x = mp_obj_is_true(rotation_tuple[5]);
            self->rotations[i].mirror_y = mp_obj_is_true(rotation_tuple[6]);
        }
    }

    self->rotation = args[ARG_rotation].u_int % self->rotations_len;
    self->custom_init = args[ARG_custom_init].u_obj;
    self->color_space = args[ARG_color_space].u_int;
    self->inversion_mode = args[ARG_inversion_mode].u_bool;
    self->options = args[ARG_options].u_int & 0xff;
    self->frame_buffer_size = self->width * self->height * 2;
    self->frame_buffer = NULL;
    return MP_OBJ_FROM_PTR(self);
}

static const mp_map_elem_t s3lcd_module_globals_table[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_OBJ_NEW_QSTR(MP_QSTR_s3lcd)},
    {MP_ROM_QSTR(MP_QSTR_color565), (mp_obj_t)&s3lcd_color565_obj},
    {MP_ROM_QSTR(MP_QSTR_map_bitarray_to_rgb565), (mp_obj_t)&s3lcd_map_bitarray_to_rgb565_obj},
    {MP_ROM_QSTR(MP_QSTR_ESPLCD), (mp_obj_t)&s3lcd_type},
    {MP_ROM_QSTR(MP_QSTR_I80_BUS), (mp_obj_t)&s3lcd_i80_bus_type},
#if S3LCD_HAS_RGB
    {MP_ROM_QSTR(MP_QSTR_RGB_BUS), (mp_obj_t)&s3lcd_rgb_bus_type},
#endif
    {MP_ROM_QSTR(MP_QSTR_SPI_BUS), (mp_obj_t)&s3lcd_spi_bus_type},

    {MP_ROM_QSTR(MP_QSTR_RGB), MP_ROM_INT(ESP_LCD_COLOR_SPACE_RGB)},
    {MP_ROM_QSTR(MP_QSTR_BGR), MP_ROM_INT(ESP_LCD_COLOR_SPACE_BGR)},

    {MP_ROM_QSTR(MP_QSTR_BLACK), MP_ROM_INT(BLACK)},
    {MP_ROM_QSTR(MP_QSTR_BLUE), MP_ROM_INT(BLUE)},
    {MP_ROM_QSTR(MP_QSTR_RED), MP_ROM_INT(RED)},
    {MP_ROM_QSTR(MP_QSTR_GREEN), MP_ROM_INT(GREEN)},
    {MP_ROM_QSTR(MP_QSTR_CYAN), MP_ROM_INT(CYAN)},
    {MP_ROM_QSTR(MP_QSTR_MAGENTA), MP_ROM_INT(MAGENTA)},
    {MP_ROM_QSTR(MP_QSTR_YELLOW), MP_ROM_INT(YELLOW)},
    {MP_ROM_QSTR(MP_QSTR_WHITE), MP_ROM_INT(WHITE)},
    {MP_ROM_QSTR(MP_QSTR_TRANSPARENT), MP_ROM_INT(-1)},
    {MP_ROM_QSTR(MP_QSTR_WRAP), MP_ROM_INT(OPTIONS_WRAP)},
    {MP_ROM_QSTR(MP_QSTR_WRAP_H), MP_ROM_INT(OPTIONS_WRAP_H)},
    {MP_ROM_QSTR(MP_QSTR_WRAP_V), MP_ROM_INT(OPTIONS_WRAP_V)}
};

static MP_DEFINE_CONST_DICT(mp_module_s3lcd_globals, s3lcd_module_globals_table);

const mp_obj_module_t mp_module_s3lcd = {
    .base = {&mp_type_module},
    .globals = (mp_obj_dict_t *)&mp_module_s3lcd_globals,
};

// use the following for older versions of MicroPython

#if MICROPY_VERSION >= 0x011300                     // MicroPython 1.19 or later
MP_REGISTER_MODULE(MP_QSTR_s3lcd, mp_module_s3lcd);
#else
MP_REGISTER_MODULE(MP_QSTR_s3lcd, mp_module_s3lcd, MODULE_ESPLCD_ENABLE);
#endif
