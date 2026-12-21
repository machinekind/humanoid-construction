"""The chin, cheeks, temples and crown are sections of one open-backed PA12 shell."""

from hardware import SIDES, bore, rounded

# isort: split
from model import Part, R, V, X, Y, box, moved, pose, profile

# Height, chin/brow, half breadth, cheek tangent, flat return start and back.
SECTIONS = [
    (6, 43, 52, 43, 19, -64),
    (10, 46, 57, 46, 19, -64),
    (14, 46.6, 61, 44, 19, -64),
    (20, 45.5, 67, 41, 20, -64),
    (26, 43.5, 74, 37, 19, -64),
    (33, 43, 79.5, 38, 26, -64),
    (38, 42, 79.5, 41, 29, -64),
    (83, 42, 79.5, 41, 29, -64),
    (90, 40, 78.5, 36, 24, -62),
    (99, 33, 73, 30, 17, -57),
    (107, 22, 63, 19, 10, -49),
    (111, 11, 52, 9, 0, -40),
    (113, 2, 37, 0, -6, -29),
]


def outline(section, t=0):
    z, x, y, knuckle, tip, back = section
    x -= t
    y -= t
    knuckle -= t * 0.8
    tip -= t * 0.5

    def point(a, b):
        return V(a, b, z)

    def half(s):
        return [
            point(x, 0),
            point(x, s * y * 0.6),
            point(knuckle, s * y),
            point(tip, s * y),
        ]

    def curve(points):
        b = Part.BezierCurve()
        b.setPoles(points)
        return b.toShape()

    p = half(1)
    q = half(-1)
    return Part.Wire(
        [
            curve(p),
            Part.makeLine(p[-1], point(back, y)),
            Part.makeLine(point(back, y), point(back, -y)),
            Part.makeLine(point(back, -y), q[-1]),
            curve(q[::-1]),
        ]
    )


def shell():
    a = Part.makeLoft([outline(k) for k in SECTIONS], True, True)
    inner = [
        (z if z < 90 else z - 2.4, x, y, b, p, d - 2) for z, x, y, b, p, d in SECTIONS
    ]
    a = a.cut(Part.makeLoft([outline(k, 2.5) for k in inner], True, True))
    # Lift the lower edge from the point of the chin towards each ear.
    under = profile(
        [
            (-70, -2),
            (55, -2),
            (55, 8.9),
            (35, 10.6),
            (-14, 24),
            (-43, 35),
            (-64, 52),
            (-70, 52),
        ],
        -90,
        180,
    )
    a = a.cut(moved(under, pose(rot=R(X, 90))))
    # One uninterrupted opening for three lenses and the light pipe.
    opening = rounded(-74.2, 74.2, 38.05, 82.6, -25, 60, 4)
    a = a.cut(moved(opening, pose(rot=R(Y, V(0, 0, 1), X, "ZXY"))))
    # A shallow mouth and two banks of outlets follow the rising jaw line.
    for z, span in ((30.25, 23), (23.5, 15)):
        slot = rounded(-span, span, z - 1.85, z + 1.85, 21, 59, 1.8)
        a = a.cut(moved(slot, pose(rot=R(Y, V(0, 0, 1), X, "ZXY"))))
    for j in range(4):
        h = 34 - j * 4
        vent = rounded(-2.6, 2.6, -h / 2, h / 2, -86, 86, 2.55)
        a = a.cut(moved(vent, pose(-6 - j * 11, 0, 63 + j * 2, R(Y, -19) * R(X, 90))))
    for s in (-1, 1):
        for j in range(4):
            w = 39 - 5 * j
            slot = rounded(-w / 2, w / 2, -2.1, 2.1, 90, 116, 2.05)
            a = a.cut(
                moved(slot, pose(-12, s * (20 + j * 9), 0, R(V(0, 0, 1), s * -12)))
            )
    # A printed return above the mouth masks the moving metal while leaving the sides open.
    a = a.fuse(box(34, 41.5, -23, 23, 34, 36)).fuse(box(34, 35.8, -23, 23, 22, 35))
    return a


def install(kit, taps, wing, z):
    a = shell()
    for side, s in SIDES:
        for j, x in enumerate(taps):
            a = bore(a, x, s * (wing - 1), z, s * Y, 1.75, 6)
            kit.screw(
                side + "Skin" + str(j), "3x8", "Camera", x, s * (wing + 2.5), z, s * Y
            )
    kit.add("Mask", "R7-Mask", "Camera", a, 1.03)
