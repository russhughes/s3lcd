"""Build the s3lcd sprite archives with Python 3 and Pillow."""
# Copyright (c) 2026 Russ Hughes. SPDX-License-Identifier: MIT
from pathlib import Path
import struct
import zlib

from PIL import Image, ImageDraw, ImageFont

from game import NAMES
from layouts import BUTTONS, DISPLAYS, T_RGB, WAVESHARE_TOUCH
from screen import GROUND
from tiles import SYMBOLS, INK, MID, EDGE, PAPER

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "fonts" / "truetype"
FELT = (GROUND >> 11 << 3, (GROUND >> 5 & 63) << 2, (GROUND & 31) << 3)
IVORY = "#fff6da"
GOLD = "#ffd887"
JADE = "#092e2b"
S = 4

# Original supersampled artwork for each control style.
SQUARE = DISPLAYS[480, 480]
COMPACT = DISPLAYS[320, 170]
DX, DY = SQUARE.dx, SQUARE.dy
W, H = SQUARE.w, SQUARE.h
BUTTON_W, BUTTON_H = SQUARE.touch_buttons[2:4]


def canvas(w, h, color=FELT):
    return Image.new("RGB", (w*S, h*S), color)


def box(x, y, w, h):
    return x*S, y*S, (x+w)*S-1, (y+h)*S-1


def label(p, x, y, text, size, color=IVORY, serif=False, bold=False):
    family = "NotoSerif" if serif else "NotoSans"
    font = ImageFont.truetype(str(FONTS / (family+"-Regular.ttf")), size*S)
    p.text((x*S, y*S), text, font=font, anchor="mm", fill=color,
           stroke_width=1 if bold else 0, stroke_fill=color)


class Motif:
    """Draw the T547's tile vectors in a per-symbol palette."""
    colors = (
        ("#a52f28", "#d07122"), ("#086045", "#73ad49"),
        ("#40377b", "#cf8c24"), ("#235379", "#d55024"),
        ("#bc354f", "#24805b"), ("#c14a18", "#137489"),
        ("#952827", "#dfa337"), ("#253b5b", "#478e9c"),
    )

    def __init__(self, pen, symbol, face):
        primary, accent = self.colors[symbol]
        self.palette = {INK: primary, MID: accent, EDGE: "#90ba57", PAPER: face}
        self.p = pen
        SYMBOLS[symbol](self, 0, 0)

    def point(self, x, y):
        return W*S//2 + 3*x, H*S//2 + 3*y

    def fill_circle(self, x, y, r, color):
        self.p.ellipse([self.point(x-r, y-r), self.point(x+r, y+r)], self.palette[color])

    def fill_rect(self, x, y, w, h, color):
        self.p.rectangle([self.point(x, y), self.point(x+w, y+h)], self.palette[color])

    def fill_triangle(self, x, y, a, b, c, d, color):
        self.p.polygon([self.point(x, y), self.point(a, b), self.point(c, d)],
                       self.palette[color])


def tile(style, symbol):
    image = canvas(DX, DY)
    p = ImageDraw.Draw(image)
    raised = style in (1, 2)
    face = ("#fff5db", "#fffdf1", "#fffdf1", "#acc8b9",
            "#62edff", "#ffce42", "#d9bcff")[style]
    edge = ("#bea56e", "#e4af4b", "#e4af4b", "#6a9285",
            "#007bad", "#bf6200", "#7944b0")[style]
    # The gold side and the inset line distinguish the two raised levels.
    p.rounded_rectangle(box(4, 7, W, H), 7*S, JADE)
    p.rounded_rectangle(box(2, 5, W, H), 7*S, edge, "#49371e" if raised else JADE, S)
    p.rounded_rectangle(box(0, 0, W, H), 7*S, face, edge, (2 if raised else 1)*S)
    if style == 2:
        p.rounded_rectangle(box(4, 4, W-8, H-8), 4*S, outline="#ae7420", width=S)
    Motif(p, symbol, face)
    if style == 5:
        # A check remains visible when the cursor is on the selected tile.
        p.ellipse(box(47, 2, 21, 21), JADE)
        p.line([(51*S, 12*S), (56*S, 17*S), (64*S, 8*S)], IVORY, 3*S)
    return image


def heading(name):
    image = canvas(*SQUARE.title[2:])
    p = ImageDraw.Draw(image)
    p.rounded_rectangle(box(0, 9, 32, 36), 5*S, "#a93b2f", GOLD, 3)
    for y, radius in ((20, 7), (26, 9), (32, 11)):
        p.polygon([(16*S, (y-5)*S), ((16-radius)*S, y*S), ((16+radius)*S, y*S)], IVORY)
        p.rectangle(box(12, y, 8, 3), IVORY)
    p.rectangle(box(15, 12, 2, 6), IVORY)
    label(p, 96, 14, "Mahjong", 26, IVORY, True, True)
    label(p, 96, 40, name, 16, GOLD)
    return image


def counter(value):
    image = canvas(*SQUARE.counter[2:])
    p = ImageDraw.Draw(image)
    if value.isdigit():
        label(p, 65, 14, value, 31, GOLD, True, True)
        label(p, 65, 42, "P A I R S", 12, IVORY, bold=True)
        for x in (10, 120):
            p.line((x*S, 11*S, x*S, 43*S), "#457466", 3)
    elif value == "No moves":
        label(p, 65, 14, "No moves", 19, GOLD, bold=True)
        label(p, 65, 38, "Try Undo", 16)
    else:
        label(p, 65, 25, value, 22, GOLD, True)
    return image


def shade(checked):
    image = canvas(*SQUARE.toggle[2:])
    p = ImageDraw.Draw(image)
    label(p, 47, 24, "Shade base", 16, IVORY, bold=True)
    p.rounded_rectangle(box(102, 13, 42, 24), 12*S, GOLD if checked else JADE,
                        GOLD if checked else "#689587", S)
    p.ellipse(box(123 if checked else 105, 16, 18, 18), JADE if checked else IVORY)
    return image


def button(name):
    image = canvas(BUTTON_W, BUTTON_H)
    p = ImageDraw.Draw(image)
    x, y = BUTTON_W//2, 16
    confirm = name.startswith("Confirm ")
    p.rounded_rectangle(box(0, 0, BUTTON_W, BUTTON_H), 9*S,
                        "#8b3427" if confirm else "#21574d",
                        GOLD if confirm else "#518376", S)
    if confirm:
        label(p, x, 14, "Confirm", 14, GOLD, bold=True)
        label(p, x, 36, name[8:], 18, IVORY, bold=True)
        return image
    label(p, x, 38, name, 17, IVORY, bold=True)

    def line(points):
        p.line([((x+a)*S, (y+b)*S) for a, b in points], GOLD, 2*S, joint="curve")

    if name == "Undo":
        line([(-6,-4), (3,-4), (7,-2), (9,2), (7,6), (3,8), (-4,8)])
        line([(-2,-9), (-8,-4), (-2,1)])
    elif name == "Hint":
        p.ellipse(box(x-7, y-9, 14, 14), outline=GOLD, width=2*S)
        for j in (6, 9):
            line([(-3, j), (3, j)])
    elif name == "Restart":
        p.arc(box(x-9, y-9, 18, 18), 175, 470, GOLD, 2*S)
        line([(-12,-7), (-9,0), (-3,-4)])
    elif name == "New Deal":
        for a in (-4, 3):
            p.rounded_rectangle(box(x+a-6, y+a-7, 13, 16), 2*S, "#21574d", GOLD, 2*S)
        p.ellipse(box(x+1, y+2, 5, 5), GOLD)
    else:
        line([(-7, -7), (7, 7)])
        line([(7, -7), (-7, 7)])
    return image


def celebration():
    """Adapt the original lake and pagoda scene to the square display."""
    image = canvas(6*DX, 4*DY)
    p = ImageDraw.Draw(image)
    p.rounded_rectangle(box(0, 0, 6*DX, 4*DY), 14*S, IVORY, GOLD, 2*S)
    label(p, 228, 39, "Well played!", 40, JADE, True, True)
    label(p, 228, 85, "All 16 pairs matched", 19, JADE)
    label(p, 228, 308, "Tap New Deal to play again", 17, JADE)
    INK, PAPER, MID = JADE, IVORY, "#367d71"
    scene = Image.new("RGB", (548, 410), IVORY)
    p = ImageDraw.Draw(scene)
    # Build the scene from the distant sun to the near shore.
    p.ellipse((301, 187, 413, 299), fill="#ee8744")
    for x, y, length in ((284,211,48), (377,224,62), (290,251,76)):
        p.line((x, y, x+length, y), fill=PAPER, width=4)
    p.polygon([(4,331),(93,249),(122,270),(214,188),(311,278),
               (359,252),(441,319),(544,290),(544,360),(4,360)], "#98c5bd")
    p.polygon([(173,227),(214,188),(257,228),(228,213),(218,222),
               (205,209)], PAPER)
    p.polygon([(4,282),(97,313),(171,266),(242,311),(291,290),
               (385,343),(544,254),(544,370),(4,370)], "#559d93")
    p.rectangle((4,355,543,409), fill="#8ccabb")
    for y, length in ((358,78),(365,55),(371,88),(377,38),(384,63),(392,32)):
        p.line((359-length//2,y,359+length//2,y),fill=PAPER,width=3)
    for x,y in ((264,215),(286,198),(252,191)):
        p.line([(x-10,y-4),(x-4,y-3),(x,y+1),(x+5,y-4),(x+11,y-5)],INK,2)
    # Three sweeping roofs echo the pagoda tile.
    for y, r in ((251,32),(278,42),(305,53)):
        p.rectangle((102,y+12,138,y+32),INK)
        for x in (109,119,129):
            p.rectangle((x,y+18,x+3,y+26),PAPER)
        p.polygon([(120,y-8),(120-r+10,y+9),(120-r,y+6),(120-r+7,y+16),
                   (120+r-7,y+16),(120+r,y+6),(120+r-10,y+9)], INK)
    p.line((120,222,120,248),INK,3)
    p.ellipse((116,226,124,234), INK)
    p.polygon([(4,321),(63,337),(111,331),(162,332),(252,360),(4,360)],INK)
    p.polygon([(543,300),(475,331),(444,343),(385,367),(543,367)],"#135455")
    for x,y,r in ((476,336,16),(500,328,22),(520,323,11),(44,335,14)):
        for j in range(3):
            t = y-4*r+j*r
            p.polygon([(x,t),(x-r-j*2,t+2*r),(x+r+j*2,t+2*r)],INK)
        p.line((x,y-r,x,y+5),INK,4)
    for x,y,l in ((32,368,123),(94,376,86),(396,375,117),(433,383,40)):
        p.line((x,y,x+l,y),MID,3)
    lake = scene.crop((4, 180, 544, 410))
    image.paste(lake.resize((450*S, 178*S), Image.Resampling.LANCZOS), (3*S, 107*S))
    return image


def sprites():
    for style in range(4):
        for i in range(len(SYMBOLS)):
            yield "tile%d%d" % (style, i), tile(style, i)
    for index, name in enumerate(NAMES):
        yield "name%d" % index, heading(name)
    for n in range(1, 17):
        yield str(n), counter(str(n))
    for status in ("No moves", "Cleared!"):
        yield status, counter(status)
    for checked in (0, 1):
        yield "shade%d" % checked, shade(checked)
    for name in BUTTONS + ("Cancel", "Confirm Restart", "Confirm New Deal"):
        yield name, button(name)
    yield "win", celebration()


def compact_sprites():
    """Keep six columns and four rows, with a button-operated sidebar."""
    import compact
    w = COMPACT.x
    for style in range(7):
        for i in range(len(SYMBOLS)):
            image = tile(style, i)
            yield "tile%d%d" % (style, i), image.resize((COMPACT.dx*S, COMPACT.dy*S))
    for i, name in enumerate(NAMES):
        im = canvas(w, 47)
        pen = ImageDraw.Draw(im)
        label(pen, 38, 12, "Mahjong", 15, IVORY, True, True)
        label(pen, 38, 33, name, 12, GOLD, bold=True)
        yield "name%d" % i, im
    for n in range(1, 17):
        im = canvas(w, 59)
        pen = ImageDraw.Draw(im)
        label(pen, 38, 18, str(n), 29, GOLD, True, True)
        label(pen, 38, 44, "P A I R S", 11, IVORY, bold=True)
        yield str(n), im
    for status, lines in (("No moves", ("No moves", "Try Undo")),
                          ("Cleared!", ("Cleared!", "16 pairs"))):
        im = canvas(w, 59)
        pen = ImageDraw.Draw(im)
        label(pen, 38, 18, lines[0], 13, GOLD, bold=True)
        label(pen, 38, 40, lines[1], 12)
        yield status, im
    im = canvas(w, 64)
    pen = ImageDraw.Draw(im)
    pen.line((10*S, S, 66*S, S), "#679989", S)
    label(pen, 38, 14, "Both", 12, GOLD, bold=True)
    label(pen, 38, 32, "Tap: pick", 12, IVORY, bold=True)
    label(pen, 38, 49, "Hold: menu", 12, IVORY, bold=True)
    yield "help", im
    im = canvas(w, 170)
    pen = ImageDraw.Draw(im)
    for i, name in enumerate(compact.MENU):
        label(pen, 38, 16+27*i, name, 13, IVORY, bold=True)
    yield "menu", im
    for name in ("Restart", "New Deal"):
        im = canvas(w, 170)
        pen = ImageDraw.Draw(im)
        label(pen, 38, 26, name, 14, GOLD, bold=True)
        label(pen, 38, 48, "deal?" if name == "Restart" else "now?", 13)
        label(pen, 38, 96, "Cancel", 13, IVORY, bold=True)
        label(pen, 38, 130, "Confirm", 13, GOLD, bold=True)
        yield "ask"+name, im
    im = celebration().resize((6*COMPACT.dx*S, 4*COMPACT.dy*S))
    pen = ImageDraw.Draw(im)
    pen.rectangle(box(3, 134, 233, 29), IVORY)
    label(pen, 120, 149, "Press both for New Deal", 14, JADE, bold=True)
    yield "win", im


def button_sprites(layout):
    """Scale from the supersampled artwork before converting to RGB565."""
    if layout.round_panel:
        # The round menu and status lines use the firmware font.
        for style in range(7):
            for i in range(len(SYMBOLS)):
                image = tile(style, i)
                yield "tile%d%d" % (style, i), image.resize(
                    (layout.dx*S, layout.dy*S), Image.Resampling.LANCZOS)
        return
    if layout is COMPACT:
        yield from compact_sprites()
        # The T-Embed shares this archive with the two-button T-Display-S3.
        prompt = canvas(230, 26, IVORY)
        label(ImageDraw.Draw(prompt), 115, 13, "Press for New Deal", 14, JADE, bold=True)
        yield "rotaryPrompt", prompt
        return
    dx, dy = layout.dx, layout.dy
    height = layout.button_menu[1]
    for name, image in compact_sprites():
        if name.startswith("tile"):
            w, h = dx, dy
        elif name == "win":
            w, h = 6*dx, 4*dy
        else:
            w = round(image.width*height/(COMPACT.button_menu[1]*S))
            h = round(image.height*height/(COMPACT.button_menu[1]*S))
        yield name, image.resize((w*S, h*S), Image.Resampling.LANCZOS)


def touch_sprites(layout):
    """Fit the original art to a touch layout with a sidebar or bottom toolbar."""
    if layout is SQUARE:
        yield from sprites()
        return
    for name, image in sprites():
        if name.startswith("tile"):
            w, h = layout.dx, layout.dy
        elif name.startswith("name"):
            w, h = layout.title[2:]
            if h < 30:
                image = canvas(w, h)
                label(ImageDraw.Draw(image), w//2, h//2, NAMES[int(name[4:])],
                      13 if w < 90 else 15, IVORY, serif=True, bold=True)
        elif name.startswith("shade"):
            w, h = layout.toggle[2:]
            if h < 30:
                checked = name == "shade1"
                image = canvas(w, h)
                pen = ImageDraw.Draw(image)
                compact = layout is WAVESHARE_TOUCH
                label(pen, (w-32)//2 if compact else 38, h//2,
                      "Shade" if compact else "Shade base", 12, bold=True)
                pen.rounded_rectangle(box(w-32, 5, 30, 16), 8*S,
                                      GOLD if checked else JADE, GOLD, S)
                pen.ellipse(box(w-16 if checked else w-30, 7, 12, 12), JADE if checked else IVORY)
        elif name == "win":
            w, h = 6*layout.dx, 4*layout.dy
        elif name in BUTTONS or name == "Cancel" or name.startswith("Confirm "):
            w, h = layout.touch_buttons[2:4]
            confirm = name.startswith("Confirm ")
            image = canvas(w, h)
            pen = ImageDraw.Draw(image)
            pen.rounded_rectangle(box(0, 0, w, h), 8*S,
                                  "#8b3427" if confirm else "#21574d",
                                  GOLD if confirm else "#518376", S)
            lines = name.split(" ", 1) if confirm or (name == "New Deal" and w < 75) else [name]
            for i, line in enumerate(lines):
                step = min(19, h//2 - 3)
                y = h//2 if len(lines) == 1 else h//2 - (step+1)//2 + step*i
                label(pen, w//2, y, line, 12 if confirm else 14,
                      GOLD if confirm and i == 0 else IVORY, bold=True)
        else:
            w, h = layout.counter[2:]
            image = canvas(w, h)
            text = name + (" pairs" if w < 80 else " pairs left") if name.isdigit() else name
            label(ImageDraw.Draw(image), w//2, h//2, text, 14, GOLD, bold=True)
        yield name, image.resize((w*S, h*S), Image.Resampling.LANCZOS)


def build(filename, images):
    data = bytearray(b"MJ01")
    for name, image in images:
        w, h = image.width//S, image.height//S
        image = image.resize((w, h), Image.Resampling.LANCZOS)
        key = name.encode()
        data.append(len(key))
        data.extend(key)
        data.extend(struct.pack("<HH", w, h))
        for r, g, b in image.getdata():
            pixel = (r >> 3) << 11 | (g >> 2) << 5 | (b >> 3)
            data.extend(struct.pack("<H", pixel))
    (HERE / filename).write_bytes(zlib.compress(data, 9))


if __name__ == "__main__":
    for layout in (*DISPLAYS.values(), T_RGB, WAVESHARE_TOUCH):
        generate = button_sprites if layout.button_menu is not None else touch_sprites
        build(layout.archive, generate(layout))
