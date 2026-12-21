"""Rear-facing cranks on submerged drives. The plugs on both backs point aft."""

import kinematics as g
from cardan import POST
from hardware import DRIVE, PCD, SIDES, bore, output_holes, rounded

# isort: split
from model import Part, R, V, X, Y, Z, box, disk, moved, pose, profile, tube

BACK = g.AXLES[0, 1] - 37.9
CHEEK = BACK - 3
FEET = (26, 38)


def carrier():
    # The centre stays open for plugs on the aft cut-outs of the motor backs.
    s = rounded(10, 54, -52, 0, -3, 3, 3)
    s = s.fuse(box(18, 46, -52, 0, -3, 3))
    s = s.cut(rounded(22, 42, -42, -8, -4, 4, 1.2))
    s = s.cut(box(8, 24, -35, -17, -4, 4))
    for dx, dz in PCD:
        s = s.cut(disk(1.7, -4, 4, 32 + dx, -26 + dz)).cut(
            disk(3.1, -0.15, 4, 32 + dx, -26 + dz)
        )
    s = moved(s, pose(y=CHEEK, rot=R(X, 90)))
    for x in FEET:
        # Insert both screws sideways before clamping the motor. The bottom
        # keyways retain their heads when the cartridge is released.
        s = s.cut(disk(1.7, -9, 1, x, CHEEK)).cut(disk(2, -53, -41, x, CHEEK))
    return s.removeSplitter()


def bridge():
    # Keep both rod corridors open, including the low point reached between corners.
    a = rounded(16, 69, -43, 43, 0, 6, 12)
    a = a.fuse(rounded(-69, -57.6, -67, 67, 0, 6, 5))
    for sign in [-1, 1]:
        a = bore(a, 61, sign * 31, 3, X, 1.5, 9)
        side = profile(
            [
                (-63, 55),
                (-35, 55),
                (-35, 18),
                (22, 18),
                (22, 31),
                (-24, 31),
                (-24, 60),
                (-31, 67),
                (-63, 67),
            ],
            0,
            6,
        )
        a = a.fuse(side if sign == 1 else side.mirror(V(), Y))
        a = a.cut(disk(2.2, -1, 7, 62.5, sign * 20)).cut(
            disk(4, 4.8, 7, 62.5, sign * 20)
        )
        a = a.cut(disk(2.2, -1, 7, -62.5, sign * 30)).cut(
            disk(4, 4.8, 7, -62.5, sign * 30)
        )
        for x in FEET:
            a = a.cut(disk(1.5, -1, 7, x, sign * CHEEK))
        for x in [g.PIVOT[0] - 8, g.PIVOT[0] + 8]:
            a = a.cut(disk(1.7, -1, 7, x, sign * POST)).cut(
                disk(3.1, -1, 3.2, x, sign * POST)
            )
        a = a.cut(
            rounded(
                24, 54, min(sign * 13, sign * 32), max(sign * 13, sign * 32), -1, 7, 5
            )
        )
    a = a.cut(box(-72, -55, -19, 19, -1, 7)).cut(rounded(48, 62, -8, 8, -1, 7, 3))
    return a.removeSplitter()


def guard(kit):
    # A single open-backed PA12 collar. Its feet register against the front edge.
    outer = rounded(-1, 71.2, -46.5, 46.5, -0.5, 55, 14)
    inner = rounded(-3, 69, -44.3, 44.3, -1, 56, 11.8)
    edge = profile(
        [
            (16, 15),
            (30, 3),
            (58, 1),
            (68, 0.3),
            (72, 0.3),
            (72, 18),
            (57, 26),
            (30, 50),
            (22, 48),
            (16, 42),
        ],
        -55,
        110,
    )
    a = outer.cut(inner).common(moved(edge, pose(rot=R(X, 90))))
    # Open tool notches let a short key release the bridge, even when a
    # stalled drive holds the jaw directly above the front rail.
    for y in (-20, 20):
        notch = rounded(y - 6.5, y + 6.5, 9.5, 25, 66, 74, 2)
        a = a.cut(moved(notch, pose(rot=R(Y, Z, X, "ZXY"))))
    vent = rounded(-10, 10, 9, 12.5, 66, 74, 1.7)
    a = a.cut(moved(vent, pose(rot=R(Y, Z, X, "ZXY"))))
    for j in range(3):
        slot = rounded(-1.7, 1.7, -8 + j * 1.5, 8 - j * 1.5, -50, 50, 1.65)
        a = a.cut(moved(slot, pose(26 + j * 8, 0, 27 - 3 * j, R(Y, -24) * R(X, 90))))
    for side, sign in SIDES:
        a = bore(a, 68, 31 * sign, 3, X, 1.7, 5)
        kit.screw(side + "GuardBolt", "3x8", "Base", 71.2, sign * 31, 3, X)
    kit.add("NeckGuard", "R7-NeckGuard", "Base", a.removeSplitter(), 1.03)


def crank():
    s = disk(16, 0, 4).fuse(box(13, g.CRANK, -5, 5, 0, 4))
    s = s.fuse(disk(5, 0, 4, g.CRANK)).cut(disk(1.5, -1, 5, g.CRANK))
    return output_holes(s, 4).removeSplitter()


def link(kit, side, sign):
    group = side + "Rod"
    kit.stock(side + "LowerSocket", "KBRM-03", group, pose(), "bearings")
    kit.stock(
        side + "UpperSocket", "KBRM-03", group, pose(z=g.ROD, rot=R(X, 180)), "bearings"
    )
    kit.add(
        side + "Tie",
        f"Stud-M3x{g.ROD - 23:g}",
        group,
        disk(1.5, 11.5, g.ROD - 11.5),
        7.8,
    )
    for end, z in [("Lower", 18.5), ("Upper", g.ROD - 20.9)]:
        kit.stock(side + end + "Nut", "Nut-M3", group, pose(z=z))
    for end, host, x, y, z in [
        ("Lower", side + "Drive", g.CRANK, sign * 9, 0),
        ("Upper", "Tilt", g.LUG[0, 0], sign * g.LUG[0, 1], g.LUG[0, 2]),
    ]:
        stem = side + end
        kit.stock(stem + "Ball", "igubal-Ball", host, pose(x, y, z), "bearings")
        for k, r in enumerate((-5, 3)):
            seat = pose(x, y + sign * r, z, R(Z, Y * sign))
            kit.add(
                stem + "Collar" + str(k),
                "R7-Collar",
                host,
                moved(
                    tube(1.55, 1.85, 0, 2).cut(
                        Part.makeCone(1.55, 1.7, 0.15, V(0, 0, 1.85))
                    ),
                    seat,
                ),
                7.8,
            )
        kit.screw(
            stem + "Bolt",
            "3x14" if end == "Lower" else "3x16",
            host,
            x,
            y + 5 * sign,
            z,
            sign * Y,
        )


def fixed(kit):
    kit.add("Bridge", "R7-Bridge", "Base", bridge())
    guard(kit)
    cheek = carrier()
    arm = crank()
    for (side, s), axle in zip(SIDES, g.AXLES, strict=True):
        base = "Base"
        for x, y, end in [(62.5, 20, "Front"), (-62.5, 30, "Back")]:
            kit.screw(side + end + "Rail", "4x10", base, x, y * s, 4.8)
        kit.add(
            side + "Hanger", "R7-Hanger", base, cheek if s > 0 else cheek.mirror(V(), Y)
        )
        for j, x in enumerate(FEET):
            kit.screw(side + "Mount" + str(j), "3x12", base, x, s * CHEEK, -8, -Z)
        # Motor local +Y faces -X. Both connectors remain available from the rear.
        mount = pose(*axle, R(V(0, 0, s), -X, s * Y, "ZYX"))
        kit.stock(side + "Case", DRIVE, base, mount, "actuators")
        for j, (x, z) in enumerate(PCD):
            kit.screw(
                side + "Rear" + str(j),
                "3x10",
                base,
                32 + x,
                s * (CHEEK + 0.15),
                -26 + z,
                -Y * s,
            )
        group = side + "Drive"
        at = pose(rot=R(Z, s * Y))
        kit.flange(side, group, at, 4)
        kit.add(side + "Crank", "R7-Crank", group, moved(arm, at))
        link(kit, side, s)
