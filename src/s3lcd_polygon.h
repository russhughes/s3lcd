// Shared with the other s3lcd port. MIT license, see s3lcd.c.
#pragma once

#include <float.h>
#include <math.h>

// The rasterizer uses exact integer vertices independently of the public Point type.
typedef struct {
    int32_t x, y;
} point_t;

typedef struct {
    int length;
    point_t *points;
} polygon_t;

static int32_t polygon_coordinate(mp_int_t value) {
    #if INTPTR_MAX > INT32_MAX
    if (value < INT32_MIN || value > INT32_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("polygon coordinate out of range"));
    }
    #endif
    return value;
}

static int32_t rotated_coordinate(int32_t center, int64_t offset) {
    int64_t value = center + offset;
    if (value < INT32_MIN || value > INT32_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("rotated vertex out of range"));
    }
    return value;
}

// Split pi/2 so the first two products are exact in float. Splitting
// the count into 12-bit parts keeps that true even after many turns.
static float quarter_residual(float angle, int turns) {
    float high = turns & ~4095;
    float low = turns & 4095;
    const float head = 1.5703125f;
    const float middle = 0.0004837512969970703125f;
    const float tail = 7.549789954891882e-8f;
    return angle - high * head - low * head - high * middle - low * middle - turns * tail;
}

// Accept pi/2 rounded before or after multiplication. A fixed tolerance
// would incorrectly snap angles adjacent to a quarter turn.
static bool quarter_turns(float radians, unsigned *quadrant) {
    const float quarter = 1.57079632679489661923f;
    float angle = fabsf(radians);
    if (angle < quarter || angle >= 0x1p24f) return false;

    int turns = (int)roundf(angle / quarter);
    if (angle != turns * quarter || angle >= 0x1p22f) {
        float error = quarter_residual(angle, turns);
        // For very large angles, division can round to the next turn.
        if (fabsf(error) > quarter * 0.5f) {
            turns += error > 0 ? 1 : -1;
            error = quarter_residual(angle, turns);
        }
        if (angle != turns * quarter && angle != angle - error) return false;
    }
    *quadrant = (unsigned)(radians < 0 ? -turns : turns) & 3;
    return true;
}

static void rotate_quadrant(polygon_t *polygon, point_t center, unsigned quadrant) {
    if (!quadrant) return;
    for (int i = 0; i < polygon->length; ++i) {
        point_t *v = &polygon->points[i];
        int64_t dx = (int64_t)v->x - center.x, dy = (int64_t)v->y - center.y;
        switch (quadrant) {
            case 1:
                v->x = rotated_coordinate(center.x, -dy);
                v->y = rotated_coordinate(center.y, dx);
                break;
            case 2:
                v->x = rotated_coordinate(center.x, -dx);
                v->y = rotated_coordinate(center.y, -dy);
                break;
            case 3:
                v->x = rotated_coordinate(center.x, dy);
                v->y = rotated_coordinate(center.y, -dx);
                break;
        }
    }
}

static void rotate_polygon(polygon_t *polygon, point_t center, mp_float_t angle) {
    // Use the ESP32 angle representation on every port.
    if (!isfinite(angle) || angle > (mp_float_t)FLT_MAX || angle < -(mp_float_t)FLT_MAX) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid polygon rotation"));
    }
    float radians = (float)angle;
    unsigned quadrant;
    if (quarter_turns(radians, &quadrant)) {
        rotate_quadrant(polygon, center, quadrant);
        return;
    }

    float cosine = cosf(radians), sine = sinf(radians);
    for (int i = 0; i < polygon->length; ++i) {
        point_t *v = &polygon->points[i];
        // Subtract before converting so nearby points keep their separation
        // even when the rotation center is far from the origin.
        float dx = (float)((int64_t)v->x - center.x);
        float dy = (float)((int64_t)v->y - center.y);
        v->x = rotated_coordinate(center.x, (int64_t)roundf(dx * cosine - dy * sine));
        v->y = rotated_coordinate(center.y, (int64_t)roundf(dx * sine + dy * cosine));
    }
}

// A non-collinear triple is enough. Signed area can cancel for a
// self-intersecting path that still has visible even-odd fill regions.
static bool has_noncollinear_points(const point_t *points, size_t count) {
    if (count < 3) return false;
    size_t i = 1;
    while (i < count && points[i].x == points[0].x && points[i].y == points[0].y) ++i;
    if (i == count) return false;

    // Compare cross products modulo 2^64. Twice the triangle area is
    // bounded by the enclosing square's area, at most (2^32 - 1)^2.
    uint64_t dx = (int64_t)points[i].x - points[0].x;
    uint64_t dy = (int64_t)points[i].y - points[0].y;
    for (++i; i < count; ++i) {
        uint64_t x = (int64_t)points[i].x - points[0].x;
        uint64_t y = (int64_t)points[i].y - points[0].y;
        if (dx * y != dy * x) return true;
    }
    return false;
}

// Measure from the left endpoint so integer division always rounds down.
// Each distance fits uint32_t even for edges crossing the full signed range.
static int edge_intersection(point_t a, point_t b, int y) {
    if (a.x > b.x) {
        point_t tmp = a;
        a = b;
        b = tmp;
    }
    uint32_t dx = (uint32_t)b.x - (uint32_t)a.x;
    if (!dx) return a.x;
    uint32_t dy = a.y < b.y ? (uint32_t)b.y - a.y : (uint32_t)a.y - b.y;
    uint32_t row = a.y < b.y ? (uint32_t)y - a.y : (uint32_t)a.y - y;
    // Keep typical display-sized edges on the 32-bit division path.
    uint32_t step = (dx | row) <= UINT16_MAX ? dx * row / dy : (uint64_t)dx * row / dy;
    // The intersection lies between two signed 32-bit endpoints.
    return (int32_t)((uint32_t)a.x + step);
}

//
// public-domain code by Darel Rex Finley, 2007
// https://alienryderflex.com/polygon_fill/
//

#define MAX_POLY_CORNERS 32
static void polygon_fill(s3lcd_obj_t *self, polygon_t *polygon, int64_t x, int64_t y, uint16_t color, uint8_t alpha) {
    int nodes, node_x[MAX_POLY_CORNERS], pixel_y, i, j, swap;

    int min_x = INT_MAX, max_x = INT_MIN;
    int min_y = INT_MAX, max_y = INT_MIN;
    for (int i = 0; i < polygon->length; ++i) {
        min_x = MIN(min_x, polygon->points[i].x);
        max_x = MAX(max_x, polygon->points[i].x);
        min_y = MIN(min_y, polygon->points[i].y);
        max_y = MAX(max_y, polygon->points[i].y);
    }

    if (min_x == max_x) return;
    // With vertical wrapping the scan can span many screen heights.
    if (!(self->options & OPTIONS_WRAP_H) &&
        (x >= (int64_t)self->width - min_x || x < -(int64_t)max_x)) return;
    if (!(self->options & OPTIONS_WRAP_V)) {
        if (y >= (int64_t)self->height - min_y || y <= -(int64_t)max_y) return;
        min_y = MAX(min_y, -y);
        max_y = MIN(max_y, self->height - y);
    }
    // Count edges on [min_y, max_y) so shared vertices intersect once.
    for (pixel_y = min_y; pixel_y < max_y; pixel_y++) {
        // Build a list of nodes.
        nodes = 0;
        j = polygon->length - 1;
        for (i = 0; i < polygon->length; i++) {
            if ((polygon->points[i].y <= pixel_y && polygon->points[j].y > pixel_y) ||
                (polygon->points[j].y <= pixel_y && polygon->points[i].y > pixel_y)) {
                if (nodes < MAX_POLY_CORNERS) {
                    node_x[nodes++] = edge_intersection(polygon->points[i], polygon->points[j], pixel_y);
                } else {
                    mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("Polygon too complex increase MAX_POLY_CORNERS."));
                }
            }
            j = i;
        }

        // Sort the nodes, via a simple “Bubble” sort.
        i = 0;
        while (i < nodes - 1) {
            if (node_x[i] > node_x[i + 1]) {
                swap = node_x[i];
                node_x[i] = node_x[i + 1];
                node_x[i + 1] = swap;
                if (i) {
                    i--;
                }
            } else {
                i++;
            }
        }

        // Fill the pixels between node pairs.
        for (i = 0; i < nodes; i += 2) {
            // Touching inclusive spans share a pixel. Blend it only once.
            while (i + 3 < nodes && node_x[i + 1] == node_x[i + 2]) {
                node_x[i + 2] = node_x[i];
                i += 2;
            }
            // Intersections already lie inside the polygon bounds. Equal
            // endpoints still cover one pixel, including at either extreme.
            horizontal_line(self, x + node_x[i], y + pixel_y,
                (int64_t)node_x[i + 1] - node_x[i] + 1, color, alpha);
        }
    }
}

static void polygon_outline(s3lcd_obj_t *self, const point_t *points, size_t count,
    int32_t x, int32_t y, uint16_t color, uint8_t alpha) {
    // A closed path draws its first vertex at the end of the last edge.
    bool closed = points[0].x == points[count - 1].x && points[0].y == points[count - 1].y;
    bool drawn = false;
    for (size_t i = 1; i < count; ++i) {
        if (points[i - 1].x == points[i].x && points[i - 1].y == points[i].y) {
            continue;
        }
        line_segment(self, (int64_t)points[i - 1].x + x, (int64_t)points[i - 1].y + y,
            (int64_t)points[i].x + x, (int64_t)points[i].y + y, color, alpha, closed || drawn, NULL);
        drawn = true;
    }
    if (!drawn && count > 1) {
        plot_pixel(self, (int64_t)points[0].x + x, (int64_t)points[0].y + y, color, alpha);
    }
}
