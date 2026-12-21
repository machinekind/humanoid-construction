"""Tilting upright drive. Two concentric trunnion pairs leave its top flange free."""

import numpy as np

import kinematics as g
from hardware import DRIVE, PCD, SIDES, bore, rounded

# isort: split
from model import Part, R, V, X, Y, Z, box, disk, moved, pose, profile, tube

PITCH = 32.5
POST = PITCH + 4
ROLL = 31
TOP = g.YAW_SEAT - 37.9


def post():
    h = g.PIVOT[2]
    a = profile(
        [
            (-13, 6),
            (13, 6),
            (13, 18),
            (9, h - 15),
            (9, h),
            (-9, h),
            (-9, h - 15),
            (-13, 18),
        ],
        -3,
        6,
    )
    a = a.fuse(disk(9, -3, 3, 0, h))
    a = a.cut(rounded(-5, 5, 14, h - 22, -4, 4, 4))
    a = a.cut(disk(6, -4, 2, 0, h)).cut(disk(5, 1, 4, 0, h))
    a = moved(a, pose(g.PIVOT[0], POST, 0, R(X, 90)))
    # Bottom of the two ring pads reaches the corresponding shelf at the stop.
    for x0, x1, angle in [(-14, -7, 17.25), (4, 9, 43)]:
        t = np.deg2rad(angle)
        level = g.PIVOT[2] - 15 * np.sin(t) - 6.5 * np.cos(t)
        a = a.fuse(
            box(g.PIVOT[0] + x0, g.PIVOT[0] + x1, PITCH - 1.5, POST, h - 19, level)
        )
    for dx in [-8, 8]:
        a = a.cut(disk(1.5, 5, 14, g.PIVOT[0] + dx, POST))
    return a.removeSplitter()


def hoop():
    a = disk(37.5, -6.5, 7.5).common(box(-38, 38, -30.5, 30.5, -7, 8))
    a = a.cut(disk(32.5, -8, 8).common(box(-35, 35, -27.6, 27.6, -9, 9)))
    for s in [-1, 1]:
        a = a.fuse(box(-15, 15, *sorted([s * 27.6, s * PITCH]), -6.5, 7.5))
        a = a.fuse(box(*sorted([s * 32, s * 38]), -8, 8, -6.5, 7.5))
        a = bore(a, s * 33, 0, 0, s * X, 6, 6)
        a = bore(a, s * 30, 0, 0, s * X, 5, 4)
        a = a.fuse(Part.makeCylinder(3.7, 1.95, V(0, s * PITCH, 0), s * Y))
        a = bore(a, 0, s * 25, 0, s * Y, 2.5, 10)
    return a.removeSplitter()


def yoke():
    # A machined saddle ties the two roll bosses to the rear face of the motor.
    a = (
        disk(24, TOP - 7, TOP)
        .common(box(-25, 25, -20, 20, -21, -10))
        .fuse(box(-ROLL, ROLL, -6, 6, TOP - 7, TOP))
    )
    a = a.cut(disk(12, TOP - 8, TOP + 1))
    a = a.cut(box(-8, 8, 17.5, 26, -20, -10))
    for sign in (-1, 1):
        a = a.fuse(box(*sorted([sign * 24, sign * ROLL]), -6, 6, TOP - 4, 6))
        a = bore(a, sign * 24, 0, 0, sign * X, 2.5, 10)
    x, y, z = g.LUG[0]
    a = a.fuse(box(x - 5, x + 5, -y + 5, y - 5, z - 3.5, z + 2))
    for s in [-1, 1]:
        a = bore(a, x, s * (y - 4), z, -s * Y, 1.5, 9)
        a = a.fuse(box(x - 1, -16, *sorted([s * 8, s * 17]), z - 3.5, TOP - 5))
        t = np.deg2rad(16.75)
        level = (-6.5 - 24 * np.sin(t)) / np.cos(t)
        a = a.fuse(box(-32, -23, *sorted([s * 11, s * 24]), z - 3.5, level))
    a = a.fuse(box(25, ROLL, -6, 6, 5, 31))
    for dx, dy in PCD:
        a = a.cut(disk(1.7, -26, -10, dx, dy)).cut(disk(3.1, -26, TOP - 3.5, dx, dy))
    return a.removeSplitter()


def pin():
    # Integral back land bears against the inner ring. The opposite land is on the host.
    a = (
        disk(2.5, -6, 0)
        .fuse(disk(3, 0, 4.1))
        .fuse(disk(3.7, 4.1, 5.55))
        .fuse(disk(4.5, 5.55, 9.05))
    )
    points = [(2.31 * np.cos(t), 2.31 * np.sin(t)) for t in np.arange(6) * np.pi / 3]
    return a.cut(profile(points, 6.6, 4)).removeSplitter()


def build(kit):
    a = post()
    kit.add("Gimbal", "R7-Gimbal", "Pitch", hoop())
    kit.add("Yoke", "R7-Yoke", "Tilt", yoke())
    for side, s in SIDES:
        kit.add(side + "Post", "R7-Post", "Base", a if s == 1 else a.mirror(V(), Y))
        for j, dx in enumerate([-8, 8]):
            kit.screw(
                side + "Foot" + str(j),
                "3x10",
                "Base",
                g.PIVOT[0] + dx,
                POST * s,
                3.2,
                -Z,
            )
        for k, r, d, inner, outer in [
            ("Pitch", PITCH, s * Y, "Pitch", "Base"),
            ("Roll", ROLL, s * X, "Tilt", "Pitch"),
        ]:
            p = pose(rot=R(Z, d))
            if k == "Roll":
                # Install through the open bearing bores after the saddle enters from below.
                p.Base = d * r
                kit.add(
                    side + "RollLand",
                    "R7-RollLand",
                    inner,
                    moved(tube(2.55, 3.7, 0, 1.95), p),
                    7.8,
                )
            p.Base = d * (r + 1.95)
            kit.add(side + k + "Pin", "R7-Trunnion", inner, moved(pin(), p), 7.8)
            p.Base = d * (r + 2) + (V(*g.PIVOT) if k == "Pitch" else V())
            kit.stock(side + k + "Bearing", "NMB-L-1260ZZ", outer, p, "bearings")
    kit.stock("YawCase", DRIVE, "Tilt", pose(z=g.YAW_SEAT), "actuators")
    for j, (x, y) in enumerate(PCD):
        kit.screw("YawMount" + str(j), "3x10", "Tilt", x, y, TOP - 3.5, -Z)
