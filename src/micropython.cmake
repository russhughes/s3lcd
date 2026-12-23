# Keep the port or board manifest and freeze the s3lcd Python modules alongside it.
get_filename_component(S3LCD_MANIFEST "${CMAKE_CURRENT_LIST_DIR}/../manifest.py" ABSOLUTE)
list(APPEND MICROPY_FROZEN_MANIFEST "${S3LCD_MANIFEST}")

# Create an INTERFACE library for our C module.
add_library(usermod_s3lcd INTERFACE)

# The final ELF target also compiles the module and needs ESP-IDF's
# FreeRTOS ISR trace hooks, just like the port's component build.
target_compile_definitions(usermod_s3lcd INTERFACE ESP_PLATFORM)

# Add our source files to the lib
target_sources(usermod_s3lcd INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}/s3lcd.c
    ${CMAKE_CURRENT_LIST_DIR}/s3lcd_copy.c
    ${CMAKE_CURRENT_LIST_DIR}/s3lcd_i80_bus.c
    ${CMAKE_CURRENT_LIST_DIR}/s3lcd_spi_bus.c
    ${CMAKE_CURRENT_LIST_DIR}/s3lcd_rgb_bus.c
    ${CMAKE_CURRENT_LIST_DIR}/mpfile.c
    ${CMAKE_CURRENT_LIST_DIR}/jpg/tjpgd565.c
    ${CMAKE_CURRENT_LIST_DIR}/png/pngle.c
    ${CMAKE_CURRENT_LIST_DIR}/png/miniz.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/adler32.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/crc32.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/deflate.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/pngenc.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/trees.c
    ${CMAKE_CURRENT_LIST_DIR}/pngenc/zutil.c
    )

# Add the current directory as an include directory.
target_include_directories(usermod_s3lcd INTERFACE
    ${IDF_PATH}/components/esp_lcd/include/
    ${IDF_PATH}/components/esp_lcd/interface/
    ${IDF_PATH}/components/esp_lcd/rgb/include/
    ${CMAKE_CURRENT_LIST_DIR}
    )

# Link our INTERFACE library to the usermod target.
target_link_libraries(usermod INTERFACE usermod_s3lcd)
