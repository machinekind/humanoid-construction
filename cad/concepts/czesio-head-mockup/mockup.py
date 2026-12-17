"""Fixed Czesio head in the R3 chest frame. Millimetres, X forward, Y left, Z up."""

from itertools import product

import FreeCAD as App
import Part

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
SIDES = (-1, 1)
CHEST = tuple(product((-62.5, 62.5), (-20, 20)))
NECK = tuple((side * y, z) for side in SIDES for y, z in ((32, 107), (44, 119)))
EYE = 159.27
SEAT = 52.8
PCB = SEAT + 1.627
# DM1098OAKW coordinates relative to the stereo midpoint, not the board centre.
CORNERS = tuple(product((-49.11, 44.825), (EYE - 25.825, EYE + 4.825)))
M3 = 3.6


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def wire(points):
    vertices = [V(*p) for p in points]
    return Part.makePolygon(vertices + vertices[:1])


def section(points, normal, start, end):
    """Extrude a transverse outline along a positive coordinate axis."""
    u, v = [axis for axis in (X, Y, Z) if axis != normal]
    loop = wire([tuple(normal * start + u * a + v * b) for a, b in points])
    return Part.Face(loop).extrude(normal * (end - start))


def symmetric(half):
    return half + [(-u, v) for u, v in reversed(half)]


def cylinder(diameter, point, direction, length):
    return Part.makeCylinder(diameter / 2, length, V(*point), direction)


def rounded(solid, radius, axis):
    edges = [
        e for e in solid.Edges if abs(e.tangentAt(e.FirstParameter).dot(axis)) > 0.999
    ]
    return solid.makeFillet(radius, edges)


def pedestal():
    # Keep the ends inside the tray tabs at |Y| = 25.5. The front web flares
    # only above the shoulder screws so all four can be driven from above.
    side = [(69, 21), (65.8, 24.5), (51, 24.5), (40, 35)]
    outline = symmetric(side) + [(x, -y) for x, y in reversed(symmetric(side))]
    foot = rounded(section(outline, Z, 0, 6), 2, Z)
    for x, y in CHEST:
        foot = foot.cut(cylinder(4.6, (x, y, -1), Z, 8))
    # Through the base and up the front, with the window roofs at 45 degrees.
    foot = foot.cut(rounded(box(-17, 20, -15, 15, -1, 7), 5, Z))
    for x in (-47, 47):
        foot = foot.cut(rounded(box(x - 7, x + 7, -13, 13, -1, 7), 4, Z))
    front = section(
        symmetric(
            [(27, 6), (27, 79), (50, 105), (50, 124), (46, 127), (12, 127), (8, 123)]
        ),
        X,
        26,
        32,
    )
    front = front.cut(
        section(symmetric([(12, 22), (14, 24), (14, 71), (2, 83)]), X, 25, 33)
    )
    for y, z in NECK:
        front = front.cut(cylinder(M3, (25, y, z), X, 8))
    rear = section(symmetric([(24, 6), (24, 49), (18, 55)]), X, -26, -21)
    rear = rear.cut(section(symmetric([(12, 17), (12, 32), (2, 42)]), X, -27, -20))
    neck = foot.fuse(front).fuse(rear)
    for y in (-24, 19):
        web = section(
            [(-39, 6), (43, 6), (32, 23), (32, 85), (12, 85), (-26, 54), (-26, 22)],
            Y,
            y,
            y + 5,
        )
        window = [
            (-14, 19),
            (14, 19),
            (19, 24),
            (19, 58),
            (15, 62),
            (11, 62),
            (-16, 35),
            (-16, 21),
        ]
        neck = neck.fuse(web.cut(section(window, Y, y - 1, y + 6)))
    return neck.removeSplitter()


def carrier():
    """One flat-backed camera frame, four integral standoffs and the vented jaw."""
    outside = symmetric(
        [(23, 93), (37, 97), (60, 117), (77, 128), (77, 179), (73, 183)]
    )
    frame = section(outside, X, 32, 38)
    # The compute module and cooling space stay open from the back.
    frame = frame.cut(rounded(box(31, 39, -39, 36, 128, 172), 5, X))
    # Relief for the right-angle USB-C overmould and cable. Open to the edge
    # so the cable can be installed before fitting the right cheek.
    frame = frame.cut(rounded(box(31, 39, -82, -54, 145, 167), 3, X))
    for y, z in CORNERS:
        foot = Part.makeCone(5, 2.25, 4, V(38, y, z), X)
        pad = cylinder(4.5, (42, y, z), X, SEAT - 42)
        frame = frame.fuse(foot).fuse(pad)
        frame = frame.cut(cylinder(2.6, (31, y, z), X, 23))
    # Each facet recedes towards the front, so the back can sit on the bed.
    profiles = [
        (38, [(23, 93), (37, 97), (59, 117), (65, 123), (65, 127)]),
        (50, [(21, 93), (33, 98), (49, 114), (54, 122), (54, 127)]),
        (56, [(18, 95), (24, 99), (34, 111), (39, 121), (39, 126)]),
    ]
    jaw = Part.makeLoft(
        [wire([(x, y, z) for y, z in symmetric(p)]) for x, p in profiles], True, True
    )
    frame = frame.fuse(jaw)
    for i in range(-2, 3):
        slit = box(31, 57, 7 * i - 1.7, 7 * i + 1.7, 102 + abs(i) * 1.5, 121)
        frame = frame.cut(rounded(slit, 1.65, X))
    for y, z in NECK:
        frame = frame.cut(cylinder(M3, (31, y, z), X, 27))
        frame = frame.cut(cylinder(8, (38, y, z), X, 20))
    return frame.removeSplitter()
