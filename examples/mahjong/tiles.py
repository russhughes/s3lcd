"""Original Mini Mahjong vector motifs for the desktop artwork generator."""
# Copyright (c) 2026 Russ Hughes. SPDX-License-Identifier: MIT
INK, MID, EDGE, PAPER = 0, 102, 170, 255


def tri(d, x, y, a, b, c, color=INK):
    """Translate three local vertices to absolute display coordinates."""
    d.fill_triangle(x+a[0], y+a[1], x+b[0], y+b[1], x+c[0], y+c[1], color)


def dots(d, x, y, face=PAPER):
    for i, j in ((-17,-22), (17,-22), (0,0), (-17,22), (17,22)):
        d.fill_circle(x+i, y+j, 11, INK)
        d.fill_circle(x+i, y+j, 7, face)
        d.fill_circle(x+i, y+j, 4, INK)


def bamboo(d, x, y, face=PAPER):
    for i, j in ((-12,-18), (5,-30)):
        for k in range(3):
            top = y+j+18*k
            d.fill_rect(x+i, top, 9, 16, INK)
            d.fill_rect(x+i-2, top, 13, 4, INK)
            d.fill_rect(x+i+2, top+5, 2, 10, EDGE)
    tri(d,x,y,(-10,-20),(-21,-22),(-28,-34))
    tri(d,x,y,(-8,-20),(-8,-29),(0,-37))
    tri(d,x,y,(13,-10),(18,-22),(30,-27))
    tri(d,x,y,(14,-9),(25,-9),(30,4))
    tri(d,x,y,(-12,14),(-24,8),(-29,-4))


def moon(d, x, y, face=PAPER):
    d.fill_circle(x-2, y+1, 28, INK)
    # An offset disk in the face color cuts a crescent out of the moon.
    d.fill_circle(x+10, y-8, 24, face)
    for i,j,r in ((14,-13,12), (3,1,6), (24,6,5)):
        tri(d,x+i,y+j,(0,-r),(-r//3,0),(r//3,0))
        tri(d,x+i,y+j,(0,r),(-r//3,0),(r//3,0))
        tri(d,x+i,y+j,(-r,0),(0,-r//3),(0,r//3))
        tri(d,x+i,y+j,(r,0),(0,-r//3),(0,r//3))


def peaks(d, x, y, face=PAPER):
    d.fill_circle(x+15, y-20, 9, MID)
    tri(d,x,y,(-31,19),(-7,-25),(18,19))
    tri(d,x,y,(5,19),(19,-7),(32,19))
    tri(d,x,y,(-17,2),(-7,-16),(3,2),face)
    tri(d,x,y,(-19,3),(-10,-4),(-5,3))
    tri(d,x,y,(-6,3),(-1,-2),(5,3))
    d.fill_rect(x-21,y+24,42,4,INK)


def lotus(d, x, y, face=PAPER):
    tri(d,x,y,(0,-31),(-10,-9),(10,-9))
    tri(d,x,y,(0,14),(-10,-9),(10,-9))
    # Reflect the petals across the center by changing the sign of x.
    for s in (-1,1):
        tri(d,x,y,(s*24,-17),(s*14,-10),(s*19,2))
        tri(d,x,y,(s*14,-10),(s*4,14),(s*19,2))
        tri(d,x,y,(s*32,-1),(s*24,2),(s*22,14))
        tri(d,x,y,(s*24,2),(s*6,17),(s*22,14))
        tri(d,x,y,(s*31,19),(s*10,21),(s*16,27),MID)
    d.fill_rect(x-8,y+21,16,5,INK)


def fish(d, x, y, face=PAPER):
    tri(d,x,y,(-20,0),(-8,-18),(11,-12))
    tri(d,x,y,(-20,0),(11,-12),(17,4))
    tri(d,x,y,(-20,0),(17,4),(4,17))
    tri(d,x,y,(10,0),(30,-16),(26,0))
    tri(d,x,y,(10,0),(30,16),(26,0))
    d.fill_circle(x-13,y-2,10,INK)
    d.fill_circle(x-14,y-3,4,face)
    tri(d,x,y,(-6,0),(7,-7),(5,4),face)
    d.fill_circle(x-26,y-21,4,INK)
    d.fill_circle(x-19,y-32,3,MID)
    d.fill_rect(x-22,y+23,29,4,MID)
    d.fill_rect(x-4,y+31,23,3,INK)


def pagoda(d, x, y, face=PAPER):
    d.fill_rect(x-2,y-36,5,13,INK)
    for j,r in ((-27,21),(-8,26),(11,31)):
        tri(d,x,y,(0,j),(-r,j+12),(r,j+12))
        d.fill_rect(x-r,y+j+11,2*r+1,4,INK)
        for i in (-12,7):
            d.fill_rect(x+i,y+j+14,6,8,INK)
    d.fill_rect(x-21,y+32,43,4,INK)


def crane(d, x, y, face=PAPER):
    tri(d,x,y,(-10,6),(-19,-30),(9,-1))
    tri(d,x,y,(-6,9),(29,-22),(11,10),MID)
    tri(d,x,y,(-16,11),(30,2),(-2,24))
    tri(d,x,y,(-20,-11),(-6,10),(-16,13))
    tri(d,x,y,(-29,-3),(-20,-11),(-17,-6))


SYMBOLS = (dots, bamboo, moon, peaks, lotus, fish, pagoda, crane)
