"""Solids for the head concept. All groups start in bridge coordinates (mm)."""

from math import acos, cos, pi, sin, sqrt

import FreeCAD as App
import numpy as np
import Part

from neck import (
    BOOT,
    CENTRES,
    EYES,
    GUIDE,
    M12,
    MOTOR,
    PIVOT,
    RADII,
    SIDE,
    rotation,
    solve,
)

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
H = PIVOT[2]
BELT_ANGLE = 49.0
CHEST_TOP = 237.17586101649


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def tube(start, end, r, bore=0):
    a = V(*start)
    d = V(*end) - a
    s = Part.makeCylinder(r, d.Length, a, d)
    return s.cut(Part.makeCylinder(bore, d.Length, a, d)) if bore else s


def disk(x, y, z0, z1, r, bore=0):
    return tube((x, y, z0), (x, y, z1), r, bore)


def drill(s, x, y, z0, z1, pcd, count, r, phase=0):
    for angle in np.linspace(0, 2 * pi, count, endpoint=False) + phase:
        s = s.cut(disk(x + pcd / 2 * cos(angle), y + pcd / 2 * sin(angle), z0, z1, r))
    return s


def rounded(s, r, axis=Z):
    edges = [e for e in s.Edges if abs(e.tangentAt(e.FirstParameter).dot(axis)) > 0.999]
    return s.makeFillet(r, edges)


def sweep(edge, r):
    path = Part.Wire([edge])
    start = edge.FirstParameter
    profile = Part.Wire(
        [Part.makeCircle(r, edge.valueAt(start), edge.tangentAt(start))]
    )
    return path.makePipeShell([profile], True, False)


def bezier(poles):
    c = Part.BezierCurve()
    c.setPoles([V(*p) for p in poles])
    return c.toShape()


def belt_wire(offset, z):
    # External tangents, in the local plane from the large wheel to the pinion.
    a, b = RADII + offset
    phi = acos((a - b) / CENTRES)
    p = V(a * cos(phi), a * sin(phi), z)
    q = V(CENTRES + b * cos(phi), b * sin(phi), z)
    m, n = V(p.x, -p.y, z), V(q.x, -q.y, z)
    w = Part.Wire(
        [
            Part.makeLine(p, q),
            Part.Arc(q, V(CENTRES + b, 0, z), n).toShape(),
            Part.makeLine(n, m),
            Part.Arc(m, V(-a, 0, z), p).toShape(),
        ]
    )
    w.rotate(V(), Z, BELT_ANGLE)
    return w


def foundation(add):
    fixed = "Bridge"
    # Seven stations per rail. Leave the two centre stations free for the cable.
    s = rounded(box(-70, 70, -40, 40, 0, 6), 5)
    s = s.fuse(rounded(box(12, 58, 27, 57, 0, 6), 4)).removeSplitter()
    s = s.cut(disk(0, 0, -1, 7, 20))
    s = drill(s, 0, 0, -1, 7, 57, 6, 1.25)
    s = s.cut(rounded(box(-58, -38, -9, 9, -1, 7), 4))
    s = s.cut(box(-71, -56, -7, 7, 3, 7))
    u = CENTRES * cos(np.radians(BELT_ANGLE))
    v = CENTRES * sin(np.radians(BELT_ANGLE))
    for sign in SIDE:
        x, y = u + sign * 14.5, v - sign * 14.5
        s = s.cut(disk(x, y, -1, 7, 1.7))
    # A rotating dog hangs beneath the deck. Two fixed bumper posts straddle
    # its path. Stop angle uses the chord between the centres at contact.
    add("Turret", "Yaw dog", disk(0, 46, 12, 23, 3.5), "brass")
    for sign in SIDE:
        x = sign * 46 * sin(np.radians(73.5))
        y = 46 * cos(np.radians(73.5))
        s = s.cut(disk(x, y, -1, 7, 1.65))
        add(fixed, "Yaw bumper", disk(x, y, 6, 18, 3.5, 2), "rubber")
    screws = []
    for x in [-62.5, 62.5]:
        for y in range(-30, 31, 10):
            s = s.cut(disk(x, y, -1, 7, 2.2))
            if abs(y) in (20, 30):
                s = s.cut(disk(x, y, 3.8, 7, 4.0))
                screws.append(disk(x, y, 3.8, 5.9, 3.7, 1.4))
    add(fixed, "Saddle · 125 × 60", s, "alloy")
    add(fixed, "Eight M4 seats", Part.makeCompound(screws), "black")

    outer = drill(disk(0, 0, 6, 18, 35, 21), 0, 0, 5, 19, 57, 6, 1.7)
    add(fixed, "RU42 · outer", drill(outer, 0, 0, 14.7, 19, 57, 6, 3.25), "steel")
    inner = drill(disk(0, 0, 6, 18, 20.5, 10), 0, 0, 5, 19, 28, 6, 1.25)
    add("Turret", "RU42 · inner", inner, "alloy")
    for low, high in [(-2, 6), (18, 23)]:
        add(
            "Turret",
            "Inner shoulder",
            drill(disk(0, 0, low, high, 18, 10), 0, 0, low - 1, high + 1, 28, 6, 1.7),
            "steel",
        )
    big, small = RADII
    add(
        "Turret",
        "72T annular pulley",
        drill(disk(0, 0, -11, -2, big - 0.6, 10), 0, 0, -12, -1, 28, 6, 1.7),
        "brass",
    )
    rim = Part.Face(belt_wire(0.7, -9.5)).cut(Part.Face(belt_wire(-0.6, -9.5)))
    add(fixed, "200 × 6 timing belt · pitch envelope", rim.extrude(Z * 6), "rubber")

    add(fixed, "24T pinion", disk(u, v, -11, -2, small - 0.6), "brass")
    add(
        fixed,
        "Pinion foot",
        drill(disk(u, v, -15, -11, 14.5), u, v, -16, -10, 24, 6, 1.7),
        "steel",
    )
    add(fixed, "Yaw · J3507", disk(u, v, -52.9, -16, 23), "black")
    add(fixed, "Yaw · register", disk(u, v, -16, -15, 12.5), "steel")
    mount = drill(disk(u, v, -16, -12, 24, 16), u, v, -17, -11, 41, 4, 1.7, pi / 4)
    for sign in SIDE:
        x, y = u + sign * 14.5, v - sign * 14.5
        add(fixed, "Motor hanger", disk(x, y, -12, 0, 3.5, 1.7), "alloy")
    add(fixed, "Yaw carrier ring", mount, "alloy")

    # Stationary tail, quarter-circle into the free volume above the battery.
    x, y, z = GUIDE
    end = V(x + 60, y, z - 60)
    through = V(x + 60 / sqrt(2), y, z - 60 + 60 / sqrt(2))
    add(
        "Ethernet",
        "PSE tail · R60",
        sweep(Part.Arc(V(*GUIDE), through, end).toShape(), 3.2),
        "cable",
    )
    # Assembled plug and right-angle jack allowance. Final board and PSE
    # position belong to the torso layout and are deliberately left open.
    add("Ethernet", "Short RJ45 plug budget", box(-33, -17, -8, 8, -66, -44), "rubber")
    add("Ethernet", "PSE port budget", box(-35, -15, -11, 11, -81, -66), "titanium")
    add(fixed, "Rear strain relief", tube(GUIDE, GUIDE + [7, 0, 0], 6.5, 3.7), "rubber")
    add(
        fixed,
        "Clip ledge",
        box(-85, -74, -6, 6, 6, 9.5)
        .fuse(box(-74, -65, -6, 6, 6, 7.5))
        .fuse(box(-70, -65, -6, 6, 3, 6))
        .removeSplitter(),
        "alloy",
    )


def turret(add):
    g = "Turret"
    deck = rounded(box(-29, 29, -54, 54, 23, 29), 10)
    deck = drill(deck.cut(disk(0, 0, 22, 30, 10)), 0, 0, 22, 30, 28, 6, 1.7)
    add(g, "Rotating deck", deck, "alloy")

    for side in SIDE:

        def spindle(lo, hi, r, bore=0, side=side):
            return tube((-5, side * lo, H - 51), (-5, side * hi, H - 51), r, bore)

        def pivot(lo, hi, r, bore=0, side=side):
            return tube((0, side * lo, H), (0, side * hi, H), r, bore)

        def across(x0, x1, y0, y1, z0, z1, side=side):
            return box(x0, x1, *sorted((side * y0, side * y1)), z0, z1)

        prefix = "Left" if side == 1 else "Right"
        add(g, prefix + " · J3507 case", spindle(45, 81.9, 23), "black")
        add(g, prefix + " · cover", spindle(81.9, 82, 20.5, 16.5), "steel")
        add(g, prefix + " · register", spindle(44, 45, 12.5), "steel")
        mount = spindle(41, 45, 24).fuse(across(-25, 15, 41, 45, 29, H - 51))
        for t in np.arange(4) * pi / 2 + pi / 4:
            x, z = -5 + 20.5 * cos(t), H - 51 + 20.5 * sin(t)
            mount = mount.cut(tube((x, 40 * side, z), (x, 46 * side, z), 1.7))
        relief = tube((0, side * 10, 40), (0, side * 48, 40), 4.6)
        add(
            g,
            prefix + " · saddle",
            mount.cut(spindle(40, 46, 16)).cut(relief).removeSplitter(),
            "alloy",
        )
        fork = pivot(13, 19, 8).fuse(across(-7, 7, 13, 19, 29, H))
        fork = fork.fuse(across(-10, 10, 13, 19, 29, 53))
        add(
            g,
            prefix + " · pitch fork",
            fork.cut(pivot(12, 20, 6)).cut(relief).removeSplitter(),
            "alloy",
        )
        add(g, prefix + " · pitch bearing", pivot(14, 18, 6, 3), "steel")
        add("Gimbal", prefix + " · trunnion", pivot(9, 19, 3), "steel")
        # Ports face outwards. Reserve the back of each drive for a removable plug.
        add(
            g,
            prefix + " · plug allowance",
            across(-8, 4, 82, 92, H - 69, H - 60),
            "signal",
        )
        # Each run has its own channel. The straight length in the bore is
        # only a routing allowance, to be tested for twist with real leads.
        r = 12
        start = V(0, side * 3.5, 28)
        a = V(0, side * 15.5, 40)
        mid = V(0, side * (15.5 - r / sqrt(2)), 28 + r / sqrt(2))
        b = V(0, side * 75, 40)
        end = V(0, side * 87, 52)
        mid2 = V(0, side * (75 + r / sqrt(2)), 52 - r / sqrt(2))
        leads = [
            tube((0, 3.5 * side, -60), start, 2.7),
            sweep(Part.Arc(start, mid, a).toShape(), 2.7),
            tube(a, b, 2.7),
            sweep(Part.Arc(b, mid2, end).toShape(), 2.7),
            tube(end, end + Z * 4, 2.7),
        ]
        add(g, prefix + " · bus path", Part.makeCompound(leads), "signal")
        crank = prefix + "Crank"
        body = spindle(35, 39, 15).fuse(across(-45, -5, 35, 39, H - 56, H - 46))
        body = body.fuse(tube((-45, 35 * side, H - 51), (-45, 39 * side, H - 51), 5))
        body = body.fuse(spindle(39, 44, 14)).removeSplitter()
        for t in np.arange(6) * pi / 3:
            x, z = -5 + 12 * cos(t), H - 51 + 12 * sin(t)
            body = body.cut(tube((x, 33 * side, z), (x, 45 * side, z), 1.65))
        add(crank, "40 mm crank", body, "brass")
        add(
            crank,
            "Lower pin",
            tube((-45, 32.5 * side, H - 51), (-45, 35 * side, H - 51), 2),
            "steel",
        )

    # Removable front shield on the turret, clear of the descending chin.
    section = [(13, 24), (21, 41), (21, 52), (19.6, 52), (19.6, 41.5), (11.6, 24.5)]
    outline = section + [(x, -y) for x, y in reversed(section)]
    guard = Part.Face(polygon([(x, y, 29) for x, y in outline])).extrude(Z * 63)
    for i in range(5):
        h = 48 + 7 * i
        guard = guard.cut(rounded(box(11, 15, -18 + i, 18 - i, h, h + 3), 1.4, X))
    add(g, "Front shield", guard, "black")
    centre = rounded(box(-11, 11, -9, 9, H - 9, H + 9), 3, X)
    add("Gimbal", "Cross block", centre.cut(tube((-12, 0, H), (12, 0, H), 6)), "black")
    for side in SIDE:
        add(
            "Gimbal",
            "Roll bearing",
            tube((7 * side, 0, H), (11 * side, 0, H), 6, 3),
            "steel",
        )


def cradle(add):
    g = "Cradle"
    add(g, "Roll shaft", tube((-30, 0, H), (24, 0, H), 3), "steel")
    spine = box(-40, -30, -22, 22, H - 5, H + 5)
    spine = spine.fuse(box(-30, -15, -5, 5, H - 5, H + 5))
    spine = spine.fuse(box(-25, -15, -5, 5, H + 5, H + 18))
    spine = spine.fuse(box(-25, 37, -6, 6, H + 18, H + 23))
    spine = spine.fuse(box(15, 25, -5, 5, H - 5, H + 18))
    add(
        g,
        "Head spine and upper clevis",
        spine.cut(tube((-31, 0, H), (25, 0, H), 3)).removeSplitter(),
        "alloy",
    )
    rail = rounded(box(23, 37, -81, 81, H + 23, H + 27.75), 3)
    for side in SIDE:
        rail = rail.cut(disk(EYES[0] - 47.95, 37.5 * side, H + 22, H + 29, 2.2))
        add(
            g, "Upper pin", tube((-35, 22 * side, H), (-35, 25.5 * side, H), 2), "steel"
        )
        add(g, "M4 head", disk(30.05, 37.5 * side, H + 19, H + 23, 3.5, 1.5), "steel")
    add(g, "OAK bottom rail · 75 mm", rail, "alloy")
    clip = box(-46, -38, 12.382, 24.382, H + 24, H + 35.661)
    clip = clip.fuse(box(-46, -20, 12.382, 24.382, H + 20, H + 24))
    clip = clip.fuse(box(-25, -20, 6, 12.382, H + 20, H + 23))
    add(g, "Camera cable stay", clip.removeSplitter(), "alloy")
    add(
        g,
        "Strain relief",
        tube(BOOT + PIVOT, BOOT + PIVOT + [8, 0, 0], 6, 3.2),
        "rubber",
    )


def camera(add):
    # Rebuilt envelope from the 2026-04-30 Luxonis housing. Front glass and
    # pupils are visual cues, not a reconstruction of the lens stacks.
    g = "Camera"
    xf, _, zc = EYES + PIVOT
    low, high = zc - 21.25, zc + 21.25
    case = rounded(box(30, xf - 1.6, -72.4, 72.4, low, high), 5, X)
    ribs = []
    for side in SIDE:
        pad = box(10.66, 30, *sorted([34 * side, 41 * side]), low, high)
        pad = pad.cut(
            tube((10, 37.5 * side, zc + 11.5), (24, 37.5 * side, zc + 11.5), 1.65)
        )
        case = case.fuse(pad)
        case = case.cut(disk(30.05, 37.5 * side, low - 1, low + 4.7, 1.65))
        for y in [44, 50, 56, 62, 68]:
            ribs.append(
                rounded(
                    box(10.66, 30, y * side - 1.1, y * side + 1.1, low + 2, high - 2),
                    1,
                    Y,
                )
            )
    add(g, "OAK 4 D Wide · case", case.removeSplitter(), "titanium")
    add(g, "Rear fins", Part.makeCompound(ribs), "titanium")
    add(
        g,
        "Glass",
        rounded(box(xf - 1.6, xf - 0.85, -70, 70, zc - 18.7, zc + 18.7), 3, X),
        "glass",
    )
    for y in [-37.5, 0, 37.5]:

        def lens(start, end, r, bore=0, y=y):
            return tube((xf + start, y, zc), (xf + end, y, zc), r, bore)

        add(g, "Lens bezel", lens(-0.85, -0.35, 8.35, 5.8), "black")
        add(g, "Optical ring", lens(-0.85, -0.3, 5.8, 5.2), "steel" if y else "black")
        add(g, "Front element", lens(-0.85, -0.28, 5.2, 3.8), "lens" if y else "glass")
        add(g, "Entrance pupil", lens(-0.85, -0.27, 3.8), "glass")
    add(
        g,
        "Status light",
        rounded(box(xf - 0.85, xf - 0.22, -9, 9, zc - 16.5, zc - 14.8), 0.8, X),
        "led",
    )
    add(g, "M8 cap", tube((17, 0, zc - 7.34), (30, 0, zc - 7.34), 7), "black")
    p = M12 + PIVOT
    add(g, "M12 X socket", tube(p, (30, p[1], p[2]), 8.75), "steel")
    add(g, "M12 plug allowance", tube(p, p - [14, 0, 0], 9), "steel")
    add(g, "Overmould", tube(p - [14, 0, 0], p - [48, 0, 0], 7.8), "rubber")
    add(g, "Cable to clip", tube(p - [48, 0, 0], BOOT + PIVOT, 3.2), "cable")


def polygon(points):
    v = [V(*p) for p in points]
    return Part.makePolygon([*v, v[0]])


def crown(inset):
    # Horizontal stations: height, front, rear, half width, corner length.
    sections = []
    for height, front, back, width, cut in [
        (72, 75, -85, 86, 12),
        (83, 73, -84, 85, 14),
        (96, 58, -76, 78, 21),
        (107, 33, -59, 61, 23),
        (113, 6, -36, 38, 13),
    ]:
        a, b, w = front - inset, back + inset, width - inset
        z = H + height - inset * max(0, (height - 83) / 30)
        section = [(a, w - cut), (a - cut, w), (b + cut * 1.35, w), (b, w - cut * 1.35)]
        sections.append(
            polygon(
                [
                    (x, y, z)
                    for x, y in section + [(x, -y) for x, y in reversed(section)]
                ]
            )
        )
    return Part.makeLoft(sections, True, False)


def shell(add):
    g = "Shell"
    cap = crown(0).cut(crown(2))
    for k in range(-3, 4):
        vent = rounded(box(-54, -24, k * 9 - 2, k * 9 + 2, H + 90, H + 117), 1.9)
        cap = cap.cut(vent)
    add(g, "Vented crown", cap, "shell")

    # The lower face is a thin return with an open throat. Successive Y
    # sections taper both the projection and depth of the chin at the cheeks.
    profiles = []
    sections = [
        (0, 74, 69, -46),
        (23, 74, 68, -43),
        (38, 73, 67, -28),
        (54, 71, 62, -12),
        (69, 68, 55, 0),
        (78, 59, 46, 7),
        (82, 48, 38, 14),
    ]
    for y, front, tip, z in [
        (-a, b, c, d) for a, b, c, d in reversed(sections[1:])
    ] + sections:
        height = 25 - z
        outline = [
            (front, 25),
            (front - 1, 25 - 0.32 * height),
            (tip, 25 - 0.72 * height),
            (tip + 1, 25 - 0.87 * height),
            (tip - 3, z),
            (tip - 6, z),
        ]
        inner = [
            (tip - 6, z + 2),
            (tip - 4.5, z + 2),
            (tip - 1.3, 25 - 0.86 * height),
            (tip - 2.2, 25 - 0.72 * height),
            (front - 3.2, 25 - 0.32 * height),
            (front - 2.2, 25),
        ]
        profiles.append(polygon([(x, y, H + h) for x, h in outline + inner]))
    jaw = Part.makeLoft(profiles, True, True)
    for k in range(-2, 3):
        jaw = jaw.cut(
            rounded(box(60, 77, k * 8 - 1.6, k * 8 + 1.6, H - 12, H + 3), 1.55, X)
        )
    jaw = jaw.common(box(20, 80, -81, 81, H - 50, H + 27))
    add(g, "Mandible · vented chin", jaw, "shell")
    for side in SIDE:

        def cheek(points, y, t, side=side):
            return Part.Face(
                polygon([(x, side * y, H + z) for x, z in points])
            ).extrude(Y * (side * t))

        def ear(lo, hi, r, bore=0, side=side):
            return tube((-12, side * lo, H + 43), (-12, side * hi, H + 43), r, bore)

        plate = cheek(
            [
                (-67, 34),
                (-43, 7),
                (-14, 6),
                (22, 14),
                (35, 14),
                (57, 26),
                (57, 72),
                (-67, 72),
            ],
            81,
            5,
        )
        plate = plate.cut(ear(80, 87, 20))
        add(g, "Temple", plate, "shell")
        add(g, "Acoustic grille · seat", ear(81, 87, 20), "black")
        add(g, "Temple ring", ear(87, 88, 19, 17), "steel")
        face = ear(87, 89, 16)
        for k in [-2, -1, 0, 1, 2]:
            opening = box(
                -12 + 4.7 * k - 1.1,
                -12 + 4.7 * k + 1.1,
                *sorted([86 * side, 90 * side]),
                H + 34 + abs(k) * 2,
                H + 52 - abs(k) * 2,
            )
            face = face.cut(rounded(opening, 1, Y))
        add(g, "Temple vents", face, "titanium")
        add(
            g,
            "Visor return",
            cheek([(57, 26), (64, 26), (74, 31), (74, 66), (64, 72), (57, 72)], 74, 8),
            "black",
        )
        add(
            g,
            "Jaw seat",
            cheek([(31, 14), (48, 14), (48, 23), (31, 23)], 78, 3).cut(jaw),
            "black",
        )
    for side in SIDE:
        # Attach the visor cheeks to the temples behind the camera face.
        add(
            g,
            "Brow trim",
            box(60, 73.5, *sorted([65 * side, 74 * side]), H + 70.8, H + 72),
            "black",
        )
        for x, z in [(-52, 48), (39, 34), (39, 61)]:
            add(
                g,
                "Panel screw",
                tube((x, 86 * side, H + z), (x, 87 * side, H + z), 2.7, 1.2),
                "steel",
            )
    add(g, "Nape arch", box(-84, -81, -68, 68, H + 62, H + 72), "titanium")
    for side in SIDE:
        pts = [(-83, 68 * side), (-67, 81 * side), (-67, 86 * side), (-87, 70 * side)]
        add(
            g,
            "Rear pillar",
            Part.Face(polygon([(x, y, H + 51) for x, y in pts])).extrude(Z * 21),
            "shell",
        )


def model():
    parts = {}

    def add(group, name, shape, finish):
        parts.setdefault(group, []).append((name, shape, finish))

    foundation(add)
    turret(add)
    cradle(add)
    camera(add)
    shell(add)
    for side in ["Left", "Right"]:
        g = side + "Rod"
        add(g, "Tie rod", tube((0, 0, 4.5), (0, 0, 46.5), 2.5), "steel")
        for z in [0, 51]:
            add(g, "Ball joint", Part.makeSphere(4.5, V(0, 0, z)), "brass")
    return parts


def frames(q):
    yaw, pitch, roll = q
    rz = rotation(yaw, 0, 0)
    ry = rotation(yaw, pitch, 0)
    head = rotation(*q)

    def at(m):
        return m, PIVOT - m @ PIVOT

    f = {
        "Bridge": at(np.eye(3)),
        "Ethernet": at(np.eye(3)),
        "Turret": at(rz),
        "Gimbal": at(ry),
        "Shell": at(head),
        "Cradle": at(head),
        "Camera": at(head),
    }
    s = solve(pitch, roll)
    for i, side in enumerate(["Left", "Right"]):
        m = rz @ rotation(0, s.angles[i], 0)
        f[side + "Crank"] = (m, PIVOT + rz @ MOTOR[i] - m @ (PIVOT + MOTOR[i]))
        z = rz @ (s.lugs[i] - s.tips[i]) / 51
        x = np.cross(rz[:, 1], z)
        x /= np.linalg.norm(x)
        f[side + "Rod"] = (
            np.column_stack((x, np.cross(z, x), z)),
            PIVOT + rz @ s.tips[i],
        )
    return f


def placed(shape, pose):
    r, t = pose
    transform = App.Matrix(*np.column_stack((r, t)).ravel(), 0.0, 0.0, 0.0, 1.0)
    out = shape.copy()
    out.Placement = App.Placement(transform).multiply(out.Placement)
    return out
