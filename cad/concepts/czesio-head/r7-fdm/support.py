"""Fixed support. The deck separates from the neck above the shoulder rail screws."""

from itertools import product

from mechanics import (
    SIDES,
    V,
    X,
    Y,
    Z,
    bore,
    box,
    hexagon,
    joint,
    rounded,
    section,
    socket,
)
from optics import BACK, FLANGE, FLANGE_DEPTH, FLANGE_HALF_WIDTH, NUT_RECESS

RAILS = tuple(V(x, y * s, 0) for x, y in [(62.5, 20), (-62.5, 30)] for s in SIDES)
NECK = tuple(product((-13, 17), (-22, 22)))
SIDE = tuple(product((-31, 12), SIDES))
# 33364 outer rows. The two nearest the RJ45 end are 19.5 mm in from the edge.
FEET = tuple(product((-38, 20), (-42.25, 42.75)))
UNDER, TOP = 91, 97
WIDTH = 76.3


def pedestal():
    # Clear both ends of the RBE and its upper screw tips on vertical installation.
    half = [
        (69, 28),
        (42, 28),
        (20, 44),
        (0, 62),
        (-69, 62),
        (-69, 22),
        (-58, 22),
        (-58, 56),
        (-24, 56),
    ]
    foot = section(half + [(x, -y) for x, y in reversed(half)], Z, 0, 6)
    foot = rounded(foot, 3, Z)
    for p in RAILS:
        foot = bore(foot, p - Z, Z, 4, 8)
    for x0, x1, y0, y1 in [(-16, 20, -14, 14), (37, 57, -12, 12)]:
        foot = foot.cut(rounded(box(x0, x1, y0, y1, -1, 7), 4, Z))
    # A front web and two triangular side frames, with accessible cross nuts at the top.
    front = section(
        [(-27, 6), (27, 6), (27, 57), (21, 65), (-21, 65), (-27, 57)], X, 23, 29
    )
    for sign in SIDES:
        hole = [(-12, 14), (-5, 14), (-5, 45), (-8.5, 48.5), (-12, 45)]
        front = front.cut(section([(sign * y, z) for y, z in hole], X, 22, 30))
    neck = foot.fuse(front)
    for sign in SIDES:
        outline = [
            (-24, 6),
            (48, 6),
            (29, 38),
            (24, 68),
            (24, UNDER),
            (-20, UNDER),
            (-20, 62),
        ]
        a = section(outline, Y, 16, 28)
        a = a.cut(
            section(
                [(-12, 15), (16, 15), (16, 53), (4, 65), (0, 65), (-12, 53)], Y, 15, 29
            )
        )
        neck = neck.fuse(a if sign > 0 else a.mirror(V(), Y))
    for x, y in NECK:
        nut = V(x, y, 73.6)
        access = box(x - 2.95, x + 2.95, *sorted([y, y * 1.5]), 73.6, 76.4)
        neck = neck.cut(access.fuse(hexagon(nut, Z, Y, 5.9, 2.8)))
        neck = bore(neck, (x, y, 70), Z, 3, 23)
    return neck.removeSplitter()


def deck():
    base = rounded(box(-47, BACK, -WIDTH, WIDTH, UNDER, TOP), 5, Z)
    # Air through the middle and cable drops on both sides. Leave continuous load paths.
    for y0, y1 in [(-60, -49), (-35, -29), (-14, 14), (29, 35), (49, 60)]:
        base = base.cut(
            rounded(box(-39, 26, y0, y1, 90, 98), min(4, (y1 - y0) / 2 - 0.1), Z)
        )
    for x, y in NECK:
        base = bore(base, (x, y, 90), Z, 3, 8)
    for x, y in FEET:
        # +/-0.5 mm along the two slightly different edge offsets.
        slot = rounded(box(x - 1.4, x + 1.4, y - 1.9, y + 1.9, 90, 98), 1.39, Z)
        base = base.cut(slot)
    # Rear-accessible cross nuts and transfer ribs for the camera.
    rear = BACK - FLANGE_DEPTH
    flange = box(rear, BACK, -FLANGE_HALF_WIDTH, FLANGE_HALF_WIDTH, UNDER, 114)
    for y, z in FLANGE:
        flange = socket(
            flange, 3, V(rear, y, z), X, Z, NUT_RECESS, FLANGE_DEPTH, transverse=True
        )
        if z < TOP:
            base = base.cut(box(BACK - 12, BACK + 1, y - 4, y + 4, 90, 98))
    for y in (-16, 12):
        rib = section([(16, TOP), (BACK - 5, TOP), (BACK - 5, 113)], Y, y, y + 4)
        flange = flange.fuse(rib)
    base = base.fuse(flange)
    for s in SIDES:
        # The lower OAK nuts and screw tips extend behind the carrier.
        base = base.cut(box(BACK - 5, BACK + 1, *sorted([s * 38, s * 55]), 90, 98))
    for x, s in SIDE:
        ear = box(x - 7, x + 7, *sorted([s * 67, s * WIDTH]), UNDER, 106)
        base = base.fuse(ear)
        base = socket(base, 3, V(x, 67 * s, 99), s * Y, Z, 2.2, 10, transverse=True)
        base = base.cut(box(x - 4, x + 4, *sorted([s * 62, s * 67]), 95, 108))
    return base.removeSplitter()


def fasteners():
    return {
        "NeckRail": [joint(4, 12, p + 6 * Z, Z) for p in RAILS],
        "DeckMount": [joint(3, 25, V(x, y, TOP), Z, TOP - 76.4, Y) for x, y in NECK],
        "HoodMount": [
            joint(3, 14, V(x, s * 79.5, 99), s * Y, 79.5 - 67 - 2.2) for x, s in SIDE
        ],
    }
