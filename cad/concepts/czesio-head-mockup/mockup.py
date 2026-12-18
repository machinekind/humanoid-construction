"""Fixed Czesio head in the R3 chest frame. Millimetres, X forward, Y left, Z up."""

from itertools import product
from math import sqrt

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
VISOR = tuple(product((-59.5, 59.5), (134, 174)))
CHEEK = ((43, 134), (43, 174))
CROWN = ((-45, 179), (13, 179))
USB_Z = EYE - 2.945
M2 = 2.5
M3 = 3.6
M4 = 4.6
# Across flats and depth. The DIN 934 nuts are loaded from the open face.
M2_POCKET = (4.3, 1.4)
M3_POCKET = (5.9, 2.2)
LUG_OUTSIDE = 76.6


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


def socket(point, axis, up, profile, length):
    """Local section through a nut seat. Axis points from the nut to the head."""
    side = axis.cross(up)
    loop = wire([tuple(point + side * u + up * v) for u, v in profile])
    return Part.Face(loop).extrude(axis * length)


def nut_profile(width, horizontal):
    a = width / 2
    h = a / sqrt(3)
    # For sideways nuts replace the two 30° upper facets with a 45° roof.
    top = [(0.8, h + a - 0.8), (-0.8, h + a - 0.8)] if horizontal else [(0, 2 * h)]
    return [(0, -2 * h), (a, -h), (a, h), *top, (-a, h), (-a, -h)]


def cross_hole(mouth, axis, up):
    """M3 through a side wall, with the point of the bore facing print-up."""
    width, depth = M3_POCKET
    start = mouth - axis
    seat = socket(start, axis, up, nut_profile(width, True), 1 + depth)
    r = M3 / (2 * sqrt(2))
    roof = [(-r, r), (r, r), (0.4, 2 * r - 0.4), (-0.4, 2 * r - 0.4)]
    return seat.fuse(cylinder(M3, tuple(start), axis, 11)).fuse(
        socket(start, axis, up, roof, 11)
    )


def rear_pocket(y, z, diameter, pocket):
    """Bridge a bed-facing hexagon in two 0.20 mm steps, keeping the bore open."""
    width, depth = pocket
    shape = socket(V(31, y, z), X, Z, nut_profile(width, False), 1 + depth)
    stop = 32 + depth
    r = diameter / 2
    slot = box(31, stop + 0.2, y - r, y + r, z - width, z + width)
    bridge = shape.translated(X * 0.2).common(slot)
    square = box(31, stop + 0.4, y - r, y + r, z - r, z + r)
    return shape.fuse(bridge).fuse(square)


def pedestal():
    # Keep the ends inside the tray tabs at |Y| = 25.5. The front web flares
    # only above the shoulder screws so all four can be driven from above.
    side = [(69, 21), (65.8, 24.5), (51, 24.5), (40, 35)]
    outline = symmetric(side) + [(x, -y) for x, y in reversed(symmetric(side))]
    foot = rounded(section(outline, Z, 0, 6), 2, Z)
    for x, y in CHEST:
        foot = foot.cut(cylinder(M4, (x, y, -1), Z, 8))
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
        section(symmetric([(12, 22), (14, 24), (14, 71), (0.8, 84.2)]), X, 25, 33)
    )
    for y, z in NECK:
        front = front.cut(cross_hole(V(26, y, z), X, Z))
    rear = section(symmetric([(24, 6), (24, 49), (18, 55)]), X, -26, -21)
    rear = rear.cut(section(symmetric([(12, 17), (12, 32), (0.8, 43.2)]), X, -27, -20))
    neck = foot.fuse(front).fuse(rear)
    for y in (-24, 19):
        # Carry the diagonal into the flange, well above the window apex.
        web = section(
            [
                (-39, 6),
                (43, 6),
                (32, 23),
                (32, 116),
                (26, 116),
                (12, 87),
                (-26, 54),
                (-26, 22),
            ],
            Y,
            y,
            y + 5,
        )
        window = [
            (-14, 19),
            (14, 19),
            (19, 24),
            (19, 58),
            (14, 63),
            (12.4, 63),
            (-16, 34.6),
            (-16, 21),
        ]
        neck = neck.fuse(web.cut(section(window, Y, y - 1, y + 6)))
    return neck.removeSplitter()


def camera_post(y, z):
    """Keep the contact land narrow for the last 2 mm next to the PCB."""
    root = Part.makeCone(4.8, 3.8, 3, V(38, y, z), X)
    post = root.fuse(cylinder(7.6, (41, y, z), X, 7.8))
    post = post.fuse(Part.makeCone(3.8, 2.25, 2, V(48.8, y, z), X))
    post = post.fuse(cylinder(4.5, (50.8, y, z), X, SEAT - 50.8))
    if y < 0:
        # The DC jack and USB-C socket project back beside the two right posts.
        if z < EYE:
            post = post.cut(box(40.9, 54, y - 5, y + 5, z + 2.55, z + 6))
            post = post.cut(box(51, 54, y + 2, y + 5, z - 6, z + 6))
        else:
            post = post.cut(box(48.8, 54, y - 5, y + 5, z - 6, z - 2.55))
            # Flat facing the corner of the right-angle plug.
            bevel = [(y - 6, z - 6), (y - 6, z + 2.4), (y + 2.4, z - 6)]
            post = post.cut(section(bevel, X, 46.5, 54))
    return post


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
    frame = frame.cut(rounded(box(31, 39, -84, -56, 149, 163.6), 5, X))
    # Stiffen the two sides of the PCB opening without closing the air path.
    for edge in (-51, 36):
        frame = frame.fuse(rounded(box(38, 40.6, edge, edge + 12, 125, 181), 3, X))
    for y, z in CORNERS:
        frame = frame.fuse(camera_post(y, z))
        frame = frame.cut(cylinder(M2, (31, y, z), X, 23))
        frame = frame.cut(rear_pocket(y, z, M2, M2_POCKET))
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
        frame = frame.cut(cylinder(8.4, (38, y, z), X, 20))
    for y, z in VISOR:
        frame = frame.cut(cylinder(M3, (31, y, z), X, 8))
        frame = frame.cut(rear_pocket(y, z, M3, M3_POCKET))
    for side in SIDES:
        for x, z in CHEEK:
            lug = box(
                38,
                51,
                min(69 * side, 77 * side),
                max(69 * side, 77 * side),
                z - 6,
                min(z + 6, 179),
            )
            frame = frame.fuse(lug)
            frame = frame.cut(cross_hole(V(x, 69 * side, z), Y * side, X))
    return frame.removeSplitter()


def visor():
    """The mask and its pillars bolt to the frame independently of the PCB."""
    mask = rounded(box(60.4, 64, -75, 75, 126, 182), 7, X)
    # Front down. A bevel at the perimeter leaves room for a colour change.
    mask = mask.makeChamfer(2.4, [e for e in mask.Edges if e.BoundBox.XMin > 63.99])
    # A wider rear opening clears the square RGB module. The stereo
    # apertures narrow towards the smaller barrels to shade the bare PCB.
    mask = mask.cut(Part.makeCone(8.5, 10, 3.6, V(60.4, 0, EYE), X))
    for y in (-37.5, 37.5):
        mask = mask.fuse(cylinder(18, (59.2, y, EYE), X, 1.2))
        mask = mask.cut(Part.makeCone(5.5, 10, 4.8, V(59.2, y, EYE), X))
    for y, z in VISOR:
        boss = cylinder(9.6, (38, y, z), X, 22.4)
        boss = boss.fuse(Part.makeCone(4.8, 6.6, 2, V(58.4, y, z), X))
        mask = mask.fuse(boss).cut(cylinder(M3, (37, y, z), X, 28))
    # Short returns shade the gap beside the lenses without closing the vents.
    for y in (-75, 72):
        mask = mask.fuse(box(52, 60.4, y, y + 3, 137, 171))
    return mask.removeSplitter()


def cheek(side):
    """Tie the lead at the camera exit and again where it drops to the chest."""
    outer = [
        (-70, 162),
        (-48, 127),
        (44, 127),
        (54, 141),
        (54, 176),
        (44, 184.4),
        (-55, 184.4),
        (-70, 174),
    ]
    # Leave a full web between the window and the first tilted vent.
    window = [(-63, 163), (-40, 144), (-23, 140), (-17, 144), (-27, 170), (-63, 175)]
    panel = rounded(section(outer, Y, 77, 81), 3, Y)
    panel = panel.cut(rounded(section(window, Y, 76, 82), 4, Y))
    for x in (-15, -7, 1):
        slot = box(x - 1.8, x + 1.8, 76, 82, 143, 169)
        slot = rounded(slot, 1.75, Y)
        slot.rotate(V(x, 0, 156), Y, -17)
        panel = panel.cut(slot)
    for x, z in CHEEK + CROWN:
        hole = cylinder(M3, (x, 76, z), Y, 6)
        if (x, z) == CROWN[0]:
            # Float the rear screw along the 88 mm span to absorb shrinkage.
            hole = rounded(box(x - 2.3, x + 2.3, 76, 82, z - 1.8, z + 1.8), 1.79, Y)
        panel = panel.cut(hole)
    if side < 0:
        panel = panel.fuse(rounded(box(9, 24, 67.5, 77, 143, 169), 3, Y))
        for z in (USB_Z - 5.5, USB_Z + 5.5):
            panel = panel.cut(rounded(box(14, 19, 66, 83, z - 1.3, z + 1.3), 1, Y))
        panel = panel.mirror(V(), Y)
    else:
        panel = panel.fuse(rounded(box(-48, -30, 67.5, 77, 128, 139), 2, Y))
        # Carry cable loads from the rear tie along the bottom of the window.
        rail = [(-31, 77), (30, 77), (25, 71.5), (-31, 71.5)]
        panel = panel.fuse(section(rail, Z, 129, 133))
        for x in (-44.5, -33.5):
            panel = panel.cut(rounded(box(x - 1.3, x + 1.3, 66, 83, 131, 136), 1, Y))
    return panel.removeSplitter()


def crown():
    """Inverted hollow cap. The roof and lugs grow outwards from a flat top."""

    def rim(z, half, width, bevel):
        vertices = symmetric(
            [
                (width - bevel, -half),
                (width, -half + bevel),
                (width, half - bevel),
                (width - bevel, half),
            ]
        )
        return wire([(x - 8, y, z) for y, x in vertices])

    outer = Part.makeLoft(
        [rim(185, 62, 81, 15), rim(192, 62, 81, 15), rim(209, 48, 67, 8)], True, True
    )
    inner = Part.makeLoft(
        [rim(184, 58.4, 77.4, 13), rim(191, 58.4, 77.4, 13), rim(206, 46, 65, 7)],
        True,
        True,
    )
    cap = outer.cut(inner)
    for side in SIDES:
        for y in (35, 42, 49):
            vent = box(-44, 21, side * y - 1.8, side * y + 1.8, 205, 210)
            cap = cap.cut(rounded(vent, 1.75, Z))
        for x, z in CROWN:
            # A tapered lead-in and relieved sides slide past the cheeks.
            # Only the flat screw lands touch, so tightening cannot bow the panels.
            profile = [
                (69, 172),
                (LUG_OUTSIDE - 1.6, 172),
                (LUG_OUTSIDE, 174),
                (LUG_OUTSIDE, 174.6),
                (77, 175.2),
                (77, 182.8),
                (LUG_OUTSIDE, 183.4),
                (LUG_OUTSIDE, 185),
                (80, 185),
                (80, 192),
                (74, 199),
                (69, 194),
            ]
            lug = section([(side * y, h) for y, h in profile], X, x - 7, x + 7)
            cap = cap.fuse(lug).cut(cross_hole(V(x, 69 * side, z), side * Y, -Z))
    return cap.removeSplitter()


def prints():
    """Return one of each print, in its installed position."""
    return {
        "Pedestal": pedestal(),
        "Carrier": carrier(),
        "Visor": visor(),
        "LeftCheek": cheek(1),
        "RightCheek": cheek(-1),
        "Crown": crown(),
    }
