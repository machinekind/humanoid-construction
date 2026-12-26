"""Split the open R7 Humanoid face at the visor. Both pieces print upside down."""

from mechanics import SIDES, Part, V, X, Y, Z, bore, box, cylinder, rounded, section
from optics import CHIN
from support import SIDE

# Global height, front, half breadth, cheek control X, tangent X and rear.
# The R7 front curves stay forward of the IoT plugs. Extend the rear around the Pi.
HOOD = [
    (90, 71, 79.5, 70, 58, -63),
    (147, 71, 79.5, 70, 58, -63),
    (154, 69, 78.5, 65, 53, -61),
    (163, 62, 73, 59, 46, -56),
    (171, 55, 66, 52, 39, -49),
    (177, 50, 61, 47, 34, -44),
]
JAW = [
    (73.5, 75, 56.5, 75, 48, 38),
    (78, 75.6, 61, 73, 48, 38),
    (84, 74.5, 67, 70, 49, 38),
    (90, 72.5, 74, 66, 48, 38),
    (97, 72, 79.5, 67, 55, 38),
    (100.6, 71.28, 79.5, 69.16, 57.16, 38),
]


def outline(row, inset=0):
    z, x, y, b, p, d = row
    x -= inset
    y -= inset
    b -= 0.8 * inset
    p -= 0.5 * inset
    d -= inset

    def cheek(sign):
        c = Part.BezierCurve()
        c.setPoles(
            [V(x, 0, z), V(x, sign * 0.6 * y, z), V(b, sign * y, z), V(p, sign * y, z)]
        )
        return c.toShape()

    back = [V(p, y, z), V(d, y, z), V(d, -y, z), V(p, -y, z)]
    return Part.Wire([cheek(1), *Part.makePolygon(back).Edges, cheek(-1).reversed()])


def skin(rows, roof=0):
    outer = Part.makeLoft([outline(r) for r in rows], True, True)
    inner = [(z - roof if z > 150 else z, *r) for z, *r in rows]
    lining = Part.makeLoft([outline(r, 3.2) for r in inner], True, True)
    return outer.cut(lining), outer


def hood():
    cap, _ = skin(HOOD, 3.2)
    # Leave an uninterrupted bridge above all three lenses. Print from the flat roof.
    cap = cap.cut(rounded(box(35, 90, -74.2, 74.2, 96, 147.5), 4, X))
    lower = [
        (-70, 80),
        (90, 80),
        (90, 101.4),
        (45, 101.4),
        (34, 91.4),
        (-39, 91.4),
        (-63, 111),
        (-70, 111),
    ]
    cap = cap.cut(section(lower, Y, -90, 90))
    for j in range(4):
        h = 34 - 4 * j
        slot = rounded(box(-2.6, 2.6, -86, 86, -h / 2, h / 2), 2.55, Y)
        slot.rotate(V(), Y, -19)
        cap = cap.cut(slot.translated(V(21 - j * 15, 0, 127 + j * 2)))
        for s in SIDES:
            w = 39 - 5 * j
            vent = rounded(box(-w / 2, w / 2, -2.1, 2.1, 168, 180), 2.05, Z)
            vent.rotate(V(), Z, -s * 12)
            cap = cap.cut(vent.translated(V(-5, s * (20 + j * 9), 0)))
    for x, s in SIDE:
        cap = bore(cap, (x, 73 * s, 99), s * Y, 3, 10)
    return cap.removeSplitter()


def jaw():
    shell, outer = skin(JAW)
    # Climb from the chin to the temples. Two ears fit under the camera carrier.
    under = [
        (30, 65),
        (85, 65),
        (85, 71),
        (74, 73.6),
        (62, 79),
        (45.6, 87),
        (45.6, 105),
        (30, 105),
    ]
    shell = shell.cut(section(under, Y, -90, 90))
    for s, p in zip(SIDES, CHIN, strict=True):
        pad = box(45.6, 68, *sorted([60 * s, 82 * s]), 88.6, 100.6)
        shell = shell.fuse(pad.common(outer))
        shell = shell.cut(cylinder(9, p - 12 * Z, -Z, 16))
        shell = bore(shell, p + Z, -Z, 3, 16)
    for z, span in ((94.25, 23), (87.5, 15)):
        shell = shell.cut(rounded(box(59, 80, -span, span, z - 1.85, z + 1.85), 1.8, X))
    return shell.removeSplitter()
