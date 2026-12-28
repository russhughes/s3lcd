# Run after activating ESP-IDF and preparing the MicroPython checkout.
MICROPY_DIR ?= ../micropython
BOARD ?= ESP32_4848S040C_I
BOARD_VARIANT ?=
BUILD_ROOT ?= $(CURDIR)/build
FIRMWARE_ROOT ?= $(CURDIR)/firmware
PYTHON ?= python3

PORT := $(abspath $(MICROPY_DIR)/ports/esp32)
# Keep nested mpy-cross builds from inheriting the firmware BUILD directory.
export MICROPY_MPYCROSS ?= $(abspath $(MICROPY_DIR)/mpy-cross/build/mpy-cross)
TARGETS := $(shell $(PYTHON) utils/esp32s3_boards.py "$(PORT)")
ifeq ($(strip $(TARGETS)),)
$(error No ESP32-S3 targets found. Check MICROPY_DIR)
endif

TARGET := $(BOARD)$(if $(BOARD_VARIANT),:$(BOARD_VARIANT))
BOARD_DIR := $(if $(wildcard boards/$(BOARD)/mpconfigboard.cmake),$(CURDIR)/boards,$(PORT)/boards)/$(BOARD)
FLASH_SIZES := 4 8 16 32
ifeq ($(BOARD),ESP32_GENERIC_S3)
FLASH_SIZE ?= 4
FLASH_SUFFIX := $(FLASH_SIZE)MiB
endif
BUILD ?= $(BUILD_ROOT)/$(BOARD)$(if $(BOARD_VARIANT),-$(BOARD_VARIANT))$(if $(FLASH_SUFFIX),-$(FLASH_SUFFIX))
IMAGE := $(FIRMWARE_ROOT)/$(BOARD)/firmware$(if $(BOARD_VARIANT),_$(BOARD_VARIANT))$(if $(FLASH_SUFFIX),_$(FLASH_SUFFIX)).bin

.PHONY: firmware list-boards firmware-all firmware-generic
firmware:
ifneq ($(words $(TARGET)),1)
	$(error Specify one board or use firmware-all)
endif
ifneq ($(findstring :,$(BOARD)),)
	$(error Specify the variant separately using BOARD_VARIANT)
endif
ifeq ($(filter $(TARGETS),$(TARGET)),)
	$(error Unsupported ESP32-S3 target "$(TARGET)". Run make list-boards)
endif
ifeq ($(BOARD),ESP32_GENERIC_S3)
ifneq ($(words $(filter $(FLASH_SIZES),$(FLASH_SIZE))),1)
	$(error FLASH_SIZE must be one of $(FLASH_SIZES) in MiB)
endif
ifneq ($(words $(FLASH_SIZE)),1)
	$(error Specify only one FLASH_SIZE)
endif
	@mkdir -p "$(BUILD)"
	@if [ ! -f "$(BUILD)/sdkconfig" ]; then \
		echo 'CONFIG_ESPTOOLPY_FLASHSIZE_$(FLASH_SIZE)MB=y' > "$(BUILD)/sdkconfig"; \
	elif ! grep -qx 'CONFIG_ESPTOOLPY_FLASHSIZE_$(FLASH_SIZE)MB=y' "$(BUILD)/sdkconfig"; then \
		echo "Flash size mismatch in $(BUILD)/sdkconfig. Use a separate BUILD directory."; exit 1; \
	fi
else ifneq ($(FLASH_SIZE),)
	$(error FLASH_SIZE only applies to ESP32_GENERIC_S3)
endif
	# Cap esp.osdebug() at WARN. Keep the port's -O2 performance profile.
	@mkdir -p "$(BUILD)"
	@set -e; cfg="$(BUILD)/sdkconfig"; \
	if ! test -f "$$cfg" || ! grep -qx 'CONFIG_LOG_MAXIMUM_LEVEL_WARN=y' "$$cfg"; then \
	    { if test -f "$$cfg"; then sed '/CONFIG_LOG_MAXIMUM_/d' "$$cfg"; fi; \
	      echo 'CONFIG_LOG_MAXIMUM_LEVEL_WARN=y'; } > "$$cfg.tmp"; \
	    mv "$$cfg.tmp" "$$cfg"; \
	fi
	@test -x "$(MICROPY_MPYCROSS)" || { echo "Build mpy-cross first: make -C $(MICROPY_DIR)/mpy-cross"; exit 1; }
	$(MAKE) -C "$(PORT)" all BOARD="$(BOARD)" BOARD_VARIANT="$(BOARD_VARIANT)" \
		BOARD_DIR="$(BOARD_DIR)" USER_C_MODULES="$(CURDIR)/src/micropython.cmake" \
		BUILD="$(abspath $(BUILD))"
	@grep -qx 'CONFIG_LOG_MAXIMUM_LEVEL=2' "$(BUILD)/sdkconfig" && \
	    grep -qx 'CONFIG_COMPILER_OPTIMIZATION_PERF=y' "$(BUILD)/sdkconfig" || \
	    { echo "Expected WARN logging and -O2 in $(BUILD)/sdkconfig"; exit 1; }
ifneq ($(FLASH_SUFFIX),)
	@grep -qx 'CONFIG_ESPTOOLPY_FLASHSIZE="$(FLASH_SIZE)MB"' "$(BUILD)/sdkconfig" || \
		{ echo "Unexpected flash size in $(BUILD)/sdkconfig"; exit 1; }
endif
	mkdir -p "$(dir $(IMAGE))"
	cp "$(BUILD)/firmware.bin" "$(IMAGE)"

list-boards:
	@printf '%s\n' $(TARGETS)

# The ESP32 port shares managed components across boards. Build serially.
firmware-generic: TARGETS := $(filter ESP32_GENERIC_S3 ESP32_GENERIC_S3:%,$(TARGETS))
firmware-all firmware-generic:
ifneq ($(origin BUILD),file)
	$(error Use BUILD_ROOT instead of BUILD for batch builds)
endif
ifneq ($(origin FLASH_SIZE),file)
ifneq ($(origin FLASH_SIZE),undefined)
	$(error Use make firmware to select a single FLASH_SIZE)
endif
endif
	@set -e; for target in $(TARGETS); do \
		board=$${target%%:*}; \
		case "$$target" in *:*) variant=$${target#*:} ;; *) variant='' ;; esac; \
		echo "Building $$target"; \
		if [ "$$board" = ESP32_GENERIC_S3 ]; then \
			for size in $(FLASH_SIZES); do \
				$(MAKE) firmware BOARD="$$board" BOARD_VARIANT="$$variant" FLASH_SIZE="$$size"; \
			done; \
		else \
			$(MAKE) firmware BOARD="$$board" BOARD_VARIANT="$$variant"; \
		fi; \
	done
