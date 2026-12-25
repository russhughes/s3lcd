"""Print glyph bitmaps from the bundled Noto Sans font in the terminal."""

import NotoSans_32 as font

text = "s3lcd"


def get_bitmap_offset(index):
    """Decode a glyph's starting position in the packed bitmap.

    Args:
        index: Glyph index in the font's character map.

    Returns:
        Bit offset of the glyph's first pixel.
    """
    offset_first = index * font.OFFSET_WIDTH
    offset = 0
    for offset_byte in range(font.OFFSET_WIDTH):
        offset = (offset << 8) + font.OFFSETS[offset_first + offset_byte]
    return offset


def get_pixel_color(bit):
    """Read one pixel from the packed bitmap.

    Args:
        bit: Starting bit offset of the pixel.

    Returns:
        The unsigned pixel value stored in font.BPP bits.
    """
    pixel_color = 0
    for _ in range(font.BPP):
        pixel_color = (pixel_color << 1) | font.BITMAPS[bit // 8] & 1 << (7 - (bit % 8))
        bit += 1

    return pixel_color


# Draw the string `text` one glyph at a time
for glyph in text:
    print(glyph)
    glyph_index = font.MAP.index(glyph)
    glyph_width = font.WIDTHS[glyph_index]
    glyph_bitmap_data = get_bitmap_offset(glyph_index)
    for _ in range(font.HEIGHT):
        for _ in range(glyph_width):
            color = get_pixel_color(glyph_bitmap_data)
            print("#" if color else " ", end="")
            glyph_bitmap_data += font.BPP
        print()
    print("\n")
