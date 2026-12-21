"""One rotating optical bench. The face is removable without releasing the camera."""

import numpy as np

import cardan
import kinematics as g
import lower
import mask
from hardware import OAK, OUTPUT, SIDES, bore, catalogue, output_holes, rounded

# isort: split
from model import Y, Z, box, disk, moved, pose

TOP = g.CAMERA_Z
WING = 77.0
TAPS = (g.CAMERA_X - 5, g.CAMERA_X + 5)


def bench():
    x = g.CAMERA_X
    a = disk(16, g.YAW_SEAT, TOP)
    a = a.fuse(box(x - 10, x + 10, -WING, WING, TOP - 6, TOP))
    a = a.cut(disk(7, 25, 40))
    a = moved(output_holes(moved(a, pose(z=-g.YAW_SEAT)), 13), pose(z=g.YAW_SEAT))
    for u, v in OUTPUT:
        a = a.cut(disk(3.1, g.YAW_SEAT + 8, TOP + 1, u, v))
    for _, s in SIDES:
        y = s * 37.5
        a = a.cut(disk(2.2, TOP - 7, TOP + 1, x, y))
        a = a.cut(disk(4, TOP - 7, TOP - 5, x, y))
        a = a.cut(rounded(x - 6, x + 6, *sorted([s * 44, s * 65]), TOP - 7, TOP + 1, 4))
        for t in TAPS:
            a = bore(a, t, s * (WING + 1), TOP - 3, -s * Y, 1.5, 10)
        # The two stop pads reach the fixed front tab at 66 degrees.
        theta = np.deg2rad(66)
        centre = (27.8 * np.cos(theta) - 9.5) / np.sin(theta)
        a = a.fuse(disk(3.5, 28, TOP, centre, s * 27.8))
    return a.removeSplitter()


def parts(kit):
    lower.fixed(kit)
    cardan.build(kit)
    kit.add("Bench", "R7-Bench", "Camera", bench())
    kit.flange("Yaw", "Camera", pose(z=g.YAW_SEAT), 8)
    kit.stock("Oak", OAK, "Camera", pose(g.CAMERA_X, 0, TOP), "electronics")
    for side, s in SIDES:
        kit.screw(
            side + "CameraBolt", "4x8", "Camera", g.CAMERA_X, s * 37.5, TOP - 5, -Z
        )

    mask.install(kit, TAPS, WING, TOP - 3)
    return kit.items


def build():
    with catalogue() as kit:
        return parts(kit)
