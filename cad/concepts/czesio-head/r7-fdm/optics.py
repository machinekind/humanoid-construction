"""Bare DM1098OAKW and flat-backed carrier. All dimensions in the torso rail frame."""

from itertools import product

from mechanics import (
    SIDES,
    Part,
    V,
    X,
    Y,
    Z,
    bore,
    box,
    cylinder,
    joint,
    rounded,
    section,
    socket,
)

# R7 Humanoid 5959750, kinematics.py and check.optics at zero yaw, pitch and roll.
TARGET = V(29 - 10 + 46.67, 0, 64 + 39 + 21.52)
STEREO, RGB = 4.4, 6.18
# The supplier STEP represents the RGB package by a square, offset from the stereo midpoint.
OFFSET = V(0, 0.129044, 0.096778)
ORIGIN = TARGET - (STEREO + RGB) / 2 * X - OFFSET / 2
PCB, MID, EYE = ORIGIN
SEAT = PCB - 1.627
BACK = SEAT - 20.8
FACE = BACK + 6
LIP = BACK + 32
CORNERS = tuple(product((MID - 49.11, MID + 44.825), (EYE - 25.825, EYE + 4.825)))
LENSES = (
    ORIGIN + STEREO * X - 37.5 * Y,
    ORIGIN + RGB * X + OFFSET,
    ORIGIN + STEREO * X + 37.5 * Y,
)
USB = ORIGIN + V(-3.227, -51.643, -2.945)
MASK = tuple(product((-58.8, 58.8), (110.35, 138.5)))
FLANGE = tuple(product((-25, 25), (96, 108)))
CHIN = tuple(V(51, 66 * s, 100.6) for s in SIDES)


def camera_post(y, z):
    """Reuse the fixed IoT prototype's notched lands and USB corner bevel."""
    a = Part.makeCone(4.8, 3.8, 3, V(FACE, y, z), X)
    a = a.fuse(cylinder(7.6, (FACE + 3, y, z), X, 7.8))
    a = a.fuse(Part.makeCone(3.8, 2.25, 2, V(SEAT - 4, y, z), X))
    a = a.fuse(cylinder(4.5, (SEAT - 2, y, z), X, 2))
    if y < 0:
        if z < EYE:
            a = a.cut(box(FACE + 2.9, PCB, y - 5, y + 5, z + 2.55, z + 6))
            a = a.cut(box(SEAT - 1.8, PCB, y + 2, y + 5, z - 6, z + 6))
        else:
            a = a.cut(box(SEAT - 4, PCB, y - 5, y + 5, z - 6, z - 2.55))
            bevel = [(y - 6, z - 6), (y - 6, z + 2.4), (y + 2.4, z - 6)]
            a = a.cut(section(bevel, X, SEAT - 6.3, PCB))
    return a


def carrier():
    a = rounded(box(BACK, FACE, -71, 71, 90, 145), 5, X)
    a = a.cut(rounded(box(BACK - 1, FACE + 1, -39, 36, 113, 139), 4, X))
    a = a.cut(rounded(box(BACK - 1, FACE + 1, -78, -55, 115.5, 129), 3, X))
    for edge in (-51, 36):
        a = a.fuse(rounded(box(FACE, FACE + 2.6, edge, edge + 12, 94, 136), 3, X))
    for y, z in CORNERS:
        a = a.fuse(camera_post(y, z))
        a = socket(a, 2, V(BACK, y, z), X, Z, 1.4, 21, bridged=True)
    for y, z in MASK:
        a = socket(a, 3, V(BACK, y, z), X, Z, 2.2, 6, bridged=True)
    for y, z in FLANGE:
        a = bore(a, (BACK - 1, y, z), X, 3, 8)
    for p in CHIN:
        lug = box(FACE, 57, p.y - 5, p.y + 5, p.z, p.z + 5.8)
        a = a.fuse(socket(lug, 3, p + 5.8 * Z, -Z, X, 2.2, 5.8, transverse=True))
    return a.removeSplitter()


def visor():
    # A single dark panel in the R7 window, printed face down, with flared clear bores.
    rear = LIP - 5.0
    a = rounded(box(rear, LIP, -72, 72, 102, 146), 5, X)
    a = a.makeChamfer(1.6, [e for e in a.Edges if e.BoundBox.XMin > LIP - 0.01])
    for i, p in enumerate(LENSES):
        radius = 8.6 if i == 1 else 6.0
        a = a.cut(Part.makeCone(radius, radius + 5, 5, V(rear, p.y, p.z), X))
    for y, z in MASK:
        boss = cylinder(8.4, (FACE, y, z), X, rear - FACE)
        boss = boss.fuse(Part.makeCone(4.2, 5.2, 2, V(rear - 2, y, z), X))
        a = bore(a.fuse(boss), (FACE - 1, y, z), X, 3, 28)
    return a.removeSplitter()


def camera():
    """Only mounting, optical, connector and cooling envelopes. No vendor solids."""
    board = box(SEAT, PCB, MID - 51.298, MID + 47, EYE - 28, EYE + 7)
    for y, z in CORNERS:
        slot = box(SEAT - 1, PCB + 1, y, y + 5, z - 1.375, z + 1.375)
        slot.rotate(V(0, y, z), X, (45 if y > 0 else 135) * (1 if z > EYE else -1))
        board = board.cut(slot.fuse(cylinder(2.75, (SEAT - 1, y, z), X, 5)))
    sensors, lenses, flex = [], [], []
    for i, p in enumerate(LENSES):
        h, r = (5, 4.3) if i == 1 else (4.25, 2.75)
        block = box(PCB, PCB + 1.7, p.y - h, p.y + h, p.z - h, p.z + h)
        sensors.append(
            block.fuse(cylinder(2 * r, (PCB + 1.7, p.y, p.z), X, p.x - PCB - 2))
        )
        lenses.append(cylinder(2 * r - 0.8, p - 0.3 * X, X, 0.3))
        if i != 1:
            flex.append(
                box(PCB + 0.84, PCB + 0.95, p.y - 4, p.y + 4, EYE - 23.75, EYE - h)
            )
    return {
        "OakBoard": board,
        "ComputeModule": box(
            PCB - 11.427, SEAT, MID - 28.16, MID + 11.84, EYE - 27.35, EYE + 2.65
        ),
        "Radio": box(PCB, PCB + 3.3, MID + 12.9, MID + 30.9, EYE - 18.7, EYE + 6.8),
        "PowerJack": box(
            PCB - 12.677, SEAT, MID - 50.975, MID - 36.475, EYE - 22.6, EYE - 13.6
        ),
        "OakUSB": rounded(
            box(PCB - 4.827, SEAT, USB.y, USB.y + 7.9, USB.z - 4.47, USB.z + 4.47), 1, Y
        ),
        "MicroUSB": box(
            PCB, PCB + 2.7, MID - 52.496, MID - 46.926, EYE - 16.69, EYE - 8.79
        ),
        "Sensors": Part.makeCompound(sensors),
        "Lenses": Part.makeCompound(lenses),
        "Ribbons": Part.makeCompound(flex),
    }


def fasteners():
    return {
        "OakMount": [
            joint(2, 25, V(PCB, y, z), X, PCB - BACK - 1.4) for y, z in CORNERS
        ],
        "VisorMount": [joint(3, 35, V(LIP, y, z), X, 32 - 2.2) for y, z in MASK],
        "FlangeMount": [joint(3, 14, V(FACE, y, z), X, 12 - 2.2) for y, z in FLANGE],
        "JawMount": [joint(3, 20, p - 12 * Z, -Z, 12 + 5.8 - 2.2) for p in CHIN],
    }
