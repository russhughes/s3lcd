# Unix MicroPython only. The ESP32 build continues to use src/micropython.cmake.
ifeq ($(shell pkg-config --exists sdl2 && echo yes),)
$(error Install pkg-config and the SDL2 development package for the s3lcd Unix backend)
endif
SRC_USERMOD_C += $(USERMOD_DIR)/s3lcd_sdl.c
CFLAGS_USERMOD += $(shell pkg-config --cflags sdl2)
LDFLAGS_USERMOD += $(shell pkg-config --libs sdl2)
