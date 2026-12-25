// RGB565 continuous scanout via ESP-IDF's LCD peripheral.
#include "s3lcd_rgb_bus.h"

#if S3LCD_HAS_RGB
#include "driver/gpio.h"
#include "esp_lcd_panel_ops.h"
#include "esp_attr.h"
#include "esp_timer.h"
#include <string.h>

static int output_pin(mp_obj_t obj, uint64_t *used) {
    int pin = mp_obj_get_int(obj);
    if (pin < 0 || pin >= GPIO_NUM_MAX || !GPIO_IS_VALID_OUTPUT_GPIO(pin)
        || (*used & (1ULL << pin))) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid or duplicate RGB pin"));
    }
    *used |= 1ULL << pin;
    return pin;
}

static int timing(mp_obj_t value) {
    int n = mp_obj_get_int(value);
    if (n < 1 || n > 255) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid RGB timing"));
    }
    return n;
}

static mp_obj_t rgb_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw,
    const mp_obj_t *all_args) {
    enum { ARG_data, ARG_de, ARG_pclk, ARG_hsync, ARG_vsync, ARG_freq, ARG_pclk_active_neg,
        ARG_zero_copy, ARG_double_buffer, ARG_dirty_tracking, ARG_bounce_buffer_lines };
    static const mp_arg_t allowed[] = {
        {MP_QSTR_data, MP_ARG_REQUIRED | MP_ARG_OBJ},
        {MP_QSTR_de, MP_ARG_REQUIRED | MP_ARG_KW_ONLY | MP_ARG_OBJ},
        {MP_QSTR_pclk, MP_ARG_REQUIRED | MP_ARG_KW_ONLY | MP_ARG_OBJ},
        {MP_QSTR_hsync, MP_ARG_REQUIRED | MP_ARG_KW_ONLY | MP_ARG_OBJ},
        {MP_QSTR_vsync, MP_ARG_REQUIRED | MP_ARG_KW_ONLY | MP_ARG_OBJ},
        {MP_QSTR_freq, MP_ARG_REQUIRED | MP_ARG_KW_ONLY | MP_ARG_INT},
        {MP_QSTR_pclk_active_neg, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false}},
        {MP_QSTR_zero_copy, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false}},
        {MP_QSTR_double_buffer, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false}},
        {MP_QSTR_dirty_tracking, MP_ARG_KW_ONLY | MP_ARG_BOOL, {.u_bool = false}},
        {MP_QSTR_bounce_buffer_lines, MP_ARG_KW_ONLY | MP_ARG_INT, {.u_int = 0}},
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args, MP_ARRAY_SIZE(allowed), allowed, args);

    mp_obj_t *data, *h, *v;
    mp_obj_get_array_fixed_n(args[ARG_data].u_obj, 16, &data);
    // Sync tuples contain GPIO, pulse width, back porch, front porch.
    mp_obj_get_array_fixed_n(args[ARG_hsync].u_obj, 4, &h);
    mp_obj_get_array_fixed_n(args[ARG_vsync].u_obj, 4, &v);
    if (args[ARG_freq].u_int <= 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid RGB clock"));
    }
    if (args[ARG_bounce_buffer_lines].u_int < 0) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid RGB bounce buffer lines"));
    }
    uint64_t used = 0;
    s3lcd_rgb_bus_obj_t *bus = mp_obj_malloc(s3lcd_rgb_bus_obj_t, type);
    bus->bounce_buffer_lines = args[ARG_bounce_buffer_lines].u_int;
    bus->dirty_tracking = args[ARG_dirty_tracking].u_bool;
    bus->zero_copy = args[ARG_zero_copy].u_bool || bus->dirty_tracking;
    bus->config = (esp_lcd_rgb_panel_config_t) {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .data_width = 16,
        .disp_gpio_num = -1,
        .flags.fb_in_psram = true,
        .flags.double_fb = bus->zero_copy || args[ARG_double_buffer].u_bool,
        .timings = {
            .pclk_hz = args[ARG_freq].u_int,
            .hsync_pulse_width = timing(h[1]),
            .hsync_back_porch = timing(h[2]),
            .hsync_front_porch = timing(h[3]),
            .vsync_pulse_width = timing(v[1]),
            .vsync_back_porch = timing(v[2]),
            .vsync_front_porch = timing(v[3]),
            .flags.pclk_active_neg = args[ARG_pclk_active_neg].u_bool,
        },
    };
    bus->config.de_gpio_num = output_pin(args[ARG_de].u_obj, &used);
    bus->config.pclk_gpio_num = output_pin(args[ARG_pclk].u_obj, &used);
    bus->config.hsync_gpio_num = output_pin(h[0], &used);
    bus->config.vsync_gpio_num = output_pin(v[0], &used);
    for (int i = 0; i < 16; ++i) {
        bus->config.data_gpio_nums[i] = output_pin(data[i], &used);
    }
    return MP_OBJ_FROM_PTR(bus);
}

static bool IRAM_ATTR rgb_vsync(esp_lcd_panel_handle_t panel,
    const esp_lcd_rgb_panel_event_data_t *event, void *context) {
    BaseType_t wake = pdFALSE;
    int64_t now = esp_timer_get_time();
    xQueueOverwriteFromISR((QueueHandle_t)context, &now, &wake);
    return wake == pdTRUE;
}

esp_err_t s3lcd_rgb_buffers_init(s3lcd_rgb_buffers_t *buffers, esp_lcd_panel_handle_t panel,
    const esp_lcd_rgb_timing_t *timing, uint32_t bounce_lines) {
    esp_err_t err = esp_lcd_rgb_panel_get_frame_buffer(panel, 2, &buffers->fb[0], &buffers->fb[1]);
    if (err != ESP_OK) {
        return err;
    }
    // ESP-IDF starts on fb[0]. The first write to fb[1] needs no wait.
    buffers->back = 1;
    // Estimate the late-swap window from the entire vertical blank plus
    // two 4 KiB DMA descriptors of RGB565 data, rounded up to whole lines.
    uint32_t line_clocks = timing->h_res + timing->hsync_pulse_width
        + timing->hsync_back_porch + timing->hsync_front_porch;
    uint32_t guard_lines = timing->vsync_pulse_width + timing->vsync_back_porch
        + timing->vsync_front_porch + (4096 + timing->h_res - 1) / timing->h_res;
    // IDF selects the next framebuffer when it fills the last bounce
    // buffer. Both buffers can be ahead of scanout at the handoff.
    guard_lines += 2 * bounce_lines;
    buffers->guard_us = ((int64_t)line_clocks * guard_lines * 1000000
        + timing->pclk_hz - 1) / timing->pclk_hz;
    buffers->safe_after_us = 0;
    buffers->vsync = xQueueCreate(1, sizeof(int64_t));
    if (!buffers->vsync) {
        return ESP_ERR_NO_MEM;
    }
    const esp_lcd_rgb_panel_event_callbacks_t callbacks = { .on_vsync = rgb_vsync };
    return esp_lcd_rgb_panel_register_event_callbacks(panel, &callbacks, buffers->vsync);
}

// Delete the panel first so its ISR can no longer access the queue.
void s3lcd_rgb_buffers_deinit(s3lcd_rgb_buffers_t *buffers) {
    if (buffers->vsync) {
        vQueueDelete(buffers->vsync);
    }
    *buffers = (s3lcd_rgb_buffers_t){0};
}

// Submitting a panel-owned buffer bypasses ESP-IDF's copy and rotation.
static void copy_rotated(uint16_t *dst, const uint16_t *src, int w, int h, unsigned r) {
    if (r == 2) {
        for (int i = 0; i < w * h; ++i) {
            dst[w * h - 1 - i] = src[i];
        }
    } else {
        // A quarter turn maps each source row to a destination column.
        // Choose direction once and keep the inner loop to a strided copy.
        const int x_step = r == 1 ? h : -h;
        const int y_step = r == 1 ? -1 : 1;
        const int origin = r == 1 ? h - 1 : (w - 1) * h;
        const int tile = 32;
        for (int y0 = 0; y0 < h; y0 += tile) {
            int y_end = y0 + tile < h ? y0 + tile : h;
            for (int x0 = 0; x0 < w; x0 += tile) {
                int x_end = x0 + tile < w ? x0 + tile : w;
                for (int y = y0; y < y_end; ++y) {
                    int i = origin + y * y_step + x0 * x_step;
                    for (int x = x0; x < x_end; ++x, i += x_step) {
                        dst[i] = src[y * w + x];
                    }
                }
            }
        }
    }
}

static esp_err_t wait_for_back_buffer(s3lcd_rgb_buffers_t *buffers) {
    // Use the ISR timestamp, not the time the drawing task wakes up. A
    // VSYNC too close to submission can still start a prefetched old frame.
    if (buffers->safe_after_us) {
        int64_t vsync_us;
        if (xQueueReceive(buffers->vsync, &vsync_us, pdMS_TO_TICKS(500)) != pdTRUE) {
            return ESP_ERR_TIMEOUT;
        }
        if (vsync_us < buffers->safe_after_us &&
            xQueueReceive(buffers->vsync, &vsync_us, pdMS_TO_TICKS(500)) != pdTRUE) {
            return ESP_ERR_TIMEOUT;
        }
    }
    return ESP_OK;
}

esp_err_t s3lcd_rgb_present(s3lcd_rgb_buffers_t *buffers, s3lcd_copy_t *copy,
    esp_lcd_panel_handle_t panel,
    const uint16_t *pixels, int width, int height, unsigned rotation) {
    void *back = buffers->fb[buffers->back];
    bool direct = pixels == back;
    if (!direct) {
        esp_err_t ready = wait_for_back_buffer(buffers);
        if (ready != ESP_OK) {
            return ready;
        }
        if (rotation) {
            copy_rotated(back, pixels, width, height, rotation);
        } else if (!s3lcd_copy(copy, back, pixels, (size_t)width * height * sizeof(*pixels))) {
            return ESP_ERR_TIMEOUT;
        }
    }
    int physical_w = rotation & 1 ? height : width;
    int physical_h = rotation & 1 ? width : height;
    esp_err_t err = esp_lcd_panel_draw_bitmap(panel, 0, 0, physical_w, physical_h, back);
    if (err == ESP_OK) {
        buffers->back ^= 1;
        buffers->safe_after_us = esp_timer_get_time() + buffers->guard_us;
        xQueueReset(buffers->vsync);
        // Direct drawing can resume immediately after show() returns, so the
        // previously displayed buffer must already be free at that point.
        if (direct) {
            return wait_for_back_buffer(buffers);
        }
    }
    return err;
}

MP_DEFINE_CONST_OBJ_TYPE(s3lcd_rgb_bus_type, MP_QSTR_RGB_BUS, MP_TYPE_FLAG_NONE,
    make_new, rgb_make_new);
#endif
