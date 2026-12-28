// SDL2 display for Unix MicroPython. The writable buffer is native RGB565.
#include "py/runtime.h"
#include "py/mphal.h"
#include <SDL.h>

typedef struct {
    mp_obj_base_t base;
    int width, height, scale;
    mp_obj_t pixels;
    SDL_Window *window;
    SDL_Renderer *renderer;
    SDL_Texture *texture;
    SDL_GameController *pad;
    bool input, scan;
    bool closed;
} lcd_t;

// SDL has one event queue. Only one display may consume it at a time.
static bool active;

static mp_obj_t lcd_new(const mp_obj_type_t *type, size_t n, size_t kw, const mp_obj_t *args) {
    mp_arg_check_num(n, kw, 2, 3, false);
    mp_int_t w = mp_obj_get_int(args[0]), h = mp_obj_get_int(args[1]);
    mp_int_t scale = n == 3 ? mp_obj_get_int(args[2]) : 1;
    if (w < 1 || h < 1 || scale < 1 || scale > 16 || w > 8192 / scale || h > 8192 / scale) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid display size or scale"));
    }
    lcd_t *self = mp_obj_malloc_with_finaliser(lcd_t, type);
    *self = (lcd_t){ .base = { type }, .width = w, .height = h, .scale = scale };
    self->pixels = mp_call_function_1(MP_OBJ_FROM_PTR(&mp_type_bytearray), MP_OBJ_NEW_SMALL_INT(w * h * 2));
    return MP_OBJ_FROM_PTR(self);
}

static mp_int_t lcd_buffer(mp_obj_t obj, mp_buffer_info_t *buf, mp_uint_t flags) {
    lcd_t *self = MP_OBJ_TO_PTR(obj);
    return mp_get_buffer(self->pixels, buf, flags) ? 0 : 1;
}

static void release(lcd_t *self) {
    if (self->input) {
        if (self->pad) {
            SDL_GameControllerClose(self->pad);
            self->pad = NULL;
        }
        SDL_QuitSubSystem(SDL_INIT_GAMECONTROLLER);
        self->input = false;
    }
    if (self->texture) {
        SDL_DestroyTexture(self->texture);
        self->texture = NULL;
    }
    if (self->renderer) {
        SDL_DestroyRenderer(self->renderer);
        self->renderer = NULL;
    }
    if (self->window) {
        SDL_DestroyWindow(self->window);
        self->window = NULL;
    }
    SDL_QuitSubSystem(SDL_INIT_VIDEO);
    active = false;
}

static mp_obj_t lcd_deinit(mp_obj_t obj) {
    lcd_t *self = MP_OBJ_TO_PTR(obj);
    if (self->window) {
        release(self);
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_deinit_obj, lcd_deinit);

static mp_obj_t lcd_init(mp_obj_t obj) {
    lcd_t *self = MP_OBJ_TO_PTR(obj);
    if (active) {
        mp_raise_ValueError(MP_ERROR_TEXT("an SDL display is already open"));
    }
    if (SDL_InitSubSystem(SDL_INIT_VIDEO) != 0) {
        mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("SDL video: %s"), SDL_GetError());
    }
    self->window = SDL_CreateWindow("s3lcd", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        self->width * self->scale, self->height * self->scale, SDL_WINDOW_SHOWN);
    if (self->window) {
        self->renderer = SDL_CreateRenderer(self->window, -1, 0);
    }
    if (self->renderer) {
        self->texture = SDL_CreateTexture(self->renderer, SDL_PIXELFORMAT_RGB565,
            SDL_TEXTUREACCESS_STREAMING, self->width, self->height);
    }
    if (!self->texture) {
        char error[256];
        SDL_strlcpy(error, SDL_GetError(), sizeof(error));
        release(self);
        mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("SDL display: %s"), error);
    }
    self->closed = false;
    active = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_init_obj, lcd_init);

static lcd_t *opened(mp_obj_t obj) {
    lcd_t *self = MP_OBJ_TO_PTR(obj);
    if (!self->window) {
        mp_raise_ValueError(MP_ERROR_TEXT("call init() first"));
    }
    return self;
}

static mp_obj_t lcd_show(mp_obj_t obj) {
    lcd_t *self = opened(obj);
    mp_buffer_info_t buf;
    mp_get_buffer_raise(self->pixels, &buf, MP_BUFFER_READ);
    if (SDL_UpdateTexture(self->texture, NULL, buf.buf, self->width * 2) ||
        SDL_RenderCopy(self->renderer, self->texture, NULL, NULL)) {
        mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("SDL render: %s"), SDL_GetError());
    }
    SDL_RenderPresent(self->renderer);
    SDL_PumpEvents();
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_show_obj, lcd_show);

static mp_obj_t lcd_poll(mp_obj_t obj) {
    lcd_t *self = opened(obj);
    SDL_Event e;
    while (!self->closed && SDL_PollEvent(&e)) {
        if (e.type == SDL_QUIT || (e.type == SDL_WINDOWEVENT && e.window.event == SDL_WINDOWEVENT_CLOSE)) {
            self->closed = true;
        } else if (e.type == SDL_WINDOWEVENT && e.window.event == SDL_WINDOWEVENT_EXPOSED) {
            lcd_show(obj);
        } else if (e.type == SDL_KEYDOWN && !e.key.repeat) {
            return mp_obj_new_str_from_cstr(SDL_GetKeyName(e.key.keysym.sym));
        }
    }
    return self->closed ? MP_OBJ_NEW_QSTR(MP_QSTR_Quit) : mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_poll_obj, lcd_poll);

static mp_obj_t lcd_title(mp_obj_t obj, mp_obj_t text) {
    SDL_SetWindowTitle(opened(obj)->window, mp_obj_str_get_str(text));
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(lcd_title_obj, lcd_title);

static mp_obj_t lcd_width(mp_obj_t obj) {
    return MP_OBJ_NEW_SMALL_INT(((lcd_t *)MP_OBJ_TO_PTR(obj))->width);
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_width_obj, lcd_width);

static mp_obj_t lcd_height(mp_obj_t obj) {
    return MP_OBJ_NEW_SMALL_INT(((lcd_t *)MP_OBJ_TO_PTR(obj))->height);
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_height_obj, lcd_height);

// Unix drawing uses the same native-endian RGB565 pixels as framebuf.
static uint16_t *pixels(lcd_t *self) {
    mp_buffer_info_t buf;
    mp_get_buffer_raise(self->pixels, &buf, MP_BUFFER_WRITE);
    return buf.buf;
}

static uint16_t blend(uint16_t dst, uint16_t src, int a) {
    if (a == 255) {
        return src;
    }
    int b = 255 - a;
    return ((((src >> 11) * a + (dst >> 11) * b + 127) / 255) << 11)
        | (((((src >> 5) & 63) * a + ((dst >> 5) & 63) * b + 127) / 255) << 5)
        | (((src & 31) * a + (dst & 31) * b + 127) / 255);
}

// Match the ESP32 port's checked 32-bit mp_obj_get_int() on wider hosts.
static mp_int_t drawing_int(mp_obj_t arg) {
    mp_int_t value = mp_obj_get_int(arg);
    #if INTPTR_MAX > INT32_MAX
    if (value < INT32_MIN || value > INT32_MAX) {
        mp_raise_msg(&mp_type_OverflowError, MP_ERROR_TEXT("drawing argument outside signed 32-bit range"));
    }
    #endif
    return value;
}

static int opacity(mp_obj_t value) {
    mp_int_t a = mp_obj_get_int(value);
    if (a < 0 || a > 255) {
        mp_raise_ValueError(MP_ERROR_TEXT("alpha must be 0..255"));
    }
    return a;
}

static mp_obj_t rectangle(size_t n, const mp_obj_t *args, bool full) {
    lcd_t *self = MP_OBJ_TO_PTR(args[0]);
    mp_int_t x = 0, y = 0, w = self->width, h = self->height;
    if (!full) {
        x = drawing_int(args[1]);
        y = drawing_int(args[2]);
        w = drawing_int(args[3]);
        h = drawing_int(args[4]);
    }
    size_t index = full ? 1 : 5;
    uint16_t color = n > index ? mp_obj_get_int(args[index]) : (full ? 0 : 0xffff);
    int a = n > index + 1 ? opacity(args[index + 1]) : 255;
    if (w <= 0 || h <= 0 || x >= self->width || y >= self->height || x <= -w || y <= -h) {
        return mp_const_none;
    }
    if (x < 0) {
        w += x;
        x = 0;
    }
    if (y < 0) {
        h += y;
        y = 0;
    }
    w = MIN(w, self->width - x);
    h = MIN(h, self->height - y);
    uint16_t *p = pixels(self) + y * self->width + x;
    for (int row = 0; row < h; ++row) {
        for (int col = 0; col < w; ++col) {
            p[col] = blend(p[col], color, a);
        }
        if (row + 1 < h) {
            p += self->width;
        }
    }
    return mp_const_none;
}

static mp_obj_t lcd_fill(size_t n, const mp_obj_t *args) {
    return rectangle(n, args, true);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(lcd_fill_obj, 1, 3, lcd_fill);

static mp_obj_t lcd_fill_rect(size_t n, const mp_obj_t *args) {
    return rectangle(n, args, false);
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(lcd_fill_rect_obj, 5, 7, lcd_fill_rect);

static mp_obj_t lcd_text(size_t n, const mp_obj_t *args) {
    lcd_t *self = MP_OBJ_TO_PTR(args[0]);
    mp_obj_t font = args[1];
    mp_int_t w = mp_obj_get_int(mp_load_attr(font, MP_QSTR_WIDTH));
    mp_int_t h = mp_obj_get_int(mp_load_attr(font, MP_QSTR_HEIGHT));
    mp_int_t first = mp_obj_get_int(mp_load_attr(font, MP_QSTR_FIRST));
    mp_int_t last = mp_obj_get_int(mp_load_attr(font, MP_QSTR_LAST));
    if (w <= 0 || w > 65535 || w % 8 || h <= 0 || h > 65535 || first < 0 || last > 255 || first > last) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid fixed font"));
    }
    mp_buffer_info_t buf;
    mp_get_buffer_raise(mp_load_attr(font, MP_QSTR_FONT), &buf, MP_BUFFER_READ);
    size_t stride = w / 8, bytes = stride * h;
    uint8_t single;
    const uint8_t *text;
    size_t len = 1;
    if (mp_obj_is_int(args[2])) {
        single = mp_obj_get_int(args[2]);
        text = &single;
    } else {
        text = (const uint8_t *)mp_obj_str_get_data(args[2], &len);
    }
    mp_int_t x = drawing_int(args[3]), y = drawing_int(args[4]);
    mp_int_t fg = n > 5 ? mp_obj_get_int(args[5]) : 65535;
    mp_int_t bg = n > 6 ? mp_obj_get_int(args[6]) : 0;
    int alpha = n > 7 ? opacity(args[7]) : 255;
    if (y <= -h || y >= self->height) {
        return mp_const_none;
    }
    uint16_t *dst = pixels(self);
    for (size_t i = 0; i < len && x < self->width; ++i) {
        if (text[i] < first || text[i] > last) {
            continue;
        }
        size_t index = text[i] - first;
        if (index >= buf.len / bytes) {
            mp_raise_ValueError(MP_ERROR_TEXT("short glyph data"));
        }
        const uint8_t *glyph = (const uint8_t *)buf.buf + index * bytes;
        if (x > -w) {
            for (int row = MAX(0, -y); row < h && y + row < self->height; ++row) {
                for (int col = MAX(0, -x); col < w && x + col < self->width; ++col) {
                    mp_int_t color = (glyph[row * stride + col / 8] & (0x80 >> (col % 8))) ? fg : bg;
                    if (color != -1) {
                        uint16_t *p = dst + (y + row) * self->width + x + col;
                        *p = blend(*p, color, alpha);
                    }
                }
            }
        }
        x += w;
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(lcd_text_obj, 5, 8, lcd_text);

// Consume events and return one coherent snapshot, including short button taps.
static mp_obj_t lcd_controls(mp_obj_t obj) {
    lcd_t *self = opened(obj);
    if (!self->input) {
        if (SDL_InitSubSystem(SDL_INIT_GAMECONTROLLER) != 0) {
            mp_raise_msg_varg(&mp_type_RuntimeError, MP_ERROR_TEXT("SDL input: %s"), SDL_GetError());
        }
        self->input = true;
        self->scan = true;
    }
    bool close = false;
    uint32_t buttons = 0;
    uint8_t keys[SDL_NUM_SCANCODES] = {0};
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_QUIT || (e.type == SDL_WINDOWEVENT && e.window.event == SDL_WINDOWEVENT_CLOSE)) {
            close = true;
        } else if (e.type == SDL_WINDOWEVENT && e.window.event == SDL_WINDOWEVENT_EXPOSED) {
            lcd_show(obj);
        } else if (e.type == SDL_CONTROLLERDEVICEADDED) {
            self->scan = true;
        } else if (e.type == SDL_CONTROLLERBUTTONDOWN && self->pad && e.cbutton.button < 24 &&
            e.cbutton.which == SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(self->pad))) {
            buttons |= 1u << e.cbutton.button;
        } else if (e.type == SDL_KEYDOWN && !e.key.repeat && (unsigned)e.key.keysym.scancode < SDL_NUM_SCANCODES) {
            keys[e.key.keysym.scancode] = 1;
        }
    }
    if (self->pad && !SDL_GameControllerGetAttached(self->pad)) {
        SDL_GameControllerClose(self->pad);
        self->pad = NULL;
        self->scan = true;
        buttons = 0;
        // Report one disconnected sample before selecting a replacement.
    } else if (self->scan && !self->pad) {
        for (int i = 0; i < SDL_NumJoysticks() && !self->pad; ++i) {
            if (SDL_IsGameController(i)) {
                self->pad = SDL_GameControllerOpen(i);
            }
        }
        self->scan = false;
    }
    int count;
    const uint8_t *held = SDL_GetKeyboardState(&count);
    mp_obj_t names = mp_obj_new_list(0, NULL);
    for (int i = 1; i < MIN(count, SDL_NUM_SCANCODES); ++i) {
        if (keys[i] || held[i]) {
            mp_obj_list_append(names, mp_obj_new_str_from_cstr(SDL_GetScancodeName(i)));
        }
    }
    mp_obj_t sample[11];
    const char *name = self->pad ? SDL_GameControllerName(self->pad) : NULL;
    sample[0] = self->pad ? mp_obj_new_str_from_cstr(name ? name : "Gamepad") : mp_const_none;
    if (self->pad) {
        for (int i = 0; i < SDL_CONTROLLER_BUTTON_MAX && i < 24; ++i) {
            buttons |= (uint32_t)SDL_GameControllerGetButton(self->pad, i) << i;
        }
    }
    sample[1] = MP_OBJ_NEW_SMALL_INT(buttons);
    for (int i = 0; i < 6; ++i) {
        int value = self->pad ? SDL_GameControllerGetAxis(self->pad, i) : 0;
        sample[2 + i] = MP_OBJ_NEW_SMALL_INT(value);
    }
    sample[8] = names;
    sample[9] = mp_obj_new_bool(close);
    sample[10] = mp_obj_new_bool(SDL_GetWindowFlags(self->window) & SDL_WINDOW_INPUT_FOCUS);
    return mp_obj_new_tuple(MP_ARRAY_SIZE(sample), sample);
}
static MP_DEFINE_CONST_FUN_OBJ_1(lcd_controls_obj, lcd_controls);

static const mp_rom_map_elem_t methods[] = {
    { MP_ROM_QSTR(MP_QSTR_fill), MP_ROM_PTR(&lcd_fill_obj) },
    { MP_ROM_QSTR(MP_QSTR_fill_rect), MP_ROM_PTR(&lcd_fill_rect_obj) },
    { MP_ROM_QSTR(MP_QSTR_text), MP_ROM_PTR(&lcd_text_obj) },
    { MP_ROM_QSTR(MP_QSTR_controls), MP_ROM_PTR(&lcd_controls_obj) },
    { MP_ROM_QSTR(MP_QSTR_init), MP_ROM_PTR(&lcd_init_obj) },
    { MP_ROM_QSTR(MP_QSTR_deinit), MP_ROM_PTR(&lcd_deinit_obj) },
    { MP_ROM_QSTR(MP_QSTR___del__), MP_ROM_PTR(&lcd_deinit_obj) },
    { MP_ROM_QSTR(MP_QSTR_show), MP_ROM_PTR(&lcd_show_obj) },
    { MP_ROM_QSTR(MP_QSTR_poll), MP_ROM_PTR(&lcd_poll_obj) },
    { MP_ROM_QSTR(MP_QSTR_title), MP_ROM_PTR(&lcd_title_obj) },
    { MP_ROM_QSTR(MP_QSTR_width), MP_ROM_PTR(&lcd_width_obj) },
    { MP_ROM_QSTR(MP_QSTR_height), MP_ROM_PTR(&lcd_height_obj) },
};
static MP_DEFINE_CONST_DICT(lcd_methods, methods);
static MP_DEFINE_CONST_OBJ_TYPE(lcd_type, MP_QSTR_ESPLCD, MP_TYPE_FLAG_NONE,
    make_new, lcd_new, buffer, lcd_buffer, locals_dict, &lcd_methods);

static const mp_rom_map_elem_t globals[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_s3lcd) },
    { MP_ROM_QSTR(MP_QSTR_ESPLCD), MP_ROM_PTR(&lcd_type) },
};
static MP_DEFINE_CONST_DICT(lcd_globals, globals);
const mp_obj_module_t s3lcd_module = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&lcd_globals,
};
MP_REGISTER_MODULE(MP_QSTR_s3lcd, s3lcd_module);
