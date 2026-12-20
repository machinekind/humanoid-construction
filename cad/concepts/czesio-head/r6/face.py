"""R3 crown and temples with a five-slot hollow mandible around the R5 gimbal."""

from itertools import product

import numpy as np

import layout as g
import mount

# isort: split
from model import App, Item, Part, R, V, box, disk, loads, moved, pose, solid_body

FORWARD = 16.0
FOOT = FORWARD - 10
OFFSET = pose(FORWARD, 0, -g.r5.BAR_DROP)
PANELS = ("LeftTemple", "RightTemple", "Crown")
SCREWS = tuple(
    "Link" + str(i)
    for i in [111, 112, 113, 114, 115, 116, 152, 153, 154, 155, 159, 160]
)


def rail(source):
    """The optical mount moves forwards. Preserve the yaw bolt circle and stop locations."""
    a = moved(source.Rail.Shape, pose(FOOT, 0, 32.9) * source.Oak.Placement.inverse())
    a = a.fuse(disk(24, 27.9, 32.9))
    for sign in (-1, 1):
        y = sign * 37.5
        a = a.fuse(box(-15, FOOT - 6, y - 5, y + 5, 27.9, 32.9)).cut(
            disk(2, 27, 34, -10, y)
        )
    a = a.cut(disk(10, 27, 34))
    d = 20.5 / np.sqrt(2)
    for x, y in product((-d, d), repeat=2):
        a = a.cut(disk(1.7, 27, 34, x, y)).cut(disk(3, 29.65, 34, x, y))
    return a.removeSplitter()


def ribbon(z, points):
    """Closed U-section with a central flat grille and two swept, open cheeks."""
    inner = [(x - dx, y - dy) for x, y, dx, dy in points]
    outer = [(x, y) for x, y, _, _ in points]

    def mirror(line):
        return [(x, -y) for x, y in reversed(line)] + line

    path = mirror(outer) + list(reversed(mirror(inner)))
    return Part.makePolygon([V(x, y, z) for x, y in path + [path[0]]])


def jaw():
    # The return flanges grow towards the ears, leaving the pitch pins behind the grille.
    rings = [
        ribbon(
            -4,
            [
                (66, 12, 2.4, 0),
                (66, 19, 2.4, 0.15),
                (65, 24, 2.4, 0.6),
                (64, 27, 2.3, 0.85),
                (63, 30, 2.3, 1.1),
                (62, 32, 2.2, 1.2),
            ],
        ),
        ribbon(
            0.5,
            [
                (66, 14, 2.4, 0),
                (65, 21, 2.4, 0.15),
                (64, 28, 2.4, 0.6),
                (59, 38, 2.1, 1.25),
                (53, 46, 2, 1.75),
                (46, 53, 1.6, 1.9),
            ],
        ),
        ribbon(
            7,
            [
                (64, 15, 2.4, 0),
                (64, 21, 2.4, 0.15),
                (62, 29, 2.4, 0.55),
                (54, 45, 2, 1.35),
                (39, 58, 1.5, 2.1),
                (14, 70, 0.65, 2.5),
            ],
        ),
        ribbon(
            15,
            [
                (62, 16, 2.4, 0),
                (63, 22, 2.4, 0.15),
                (62, 33, 2.4, 0.7),
                (49, 52, 1.9, 1.6),
                (28, 66, 1.2, 2.3),
                (-7, 73, 0, 2.5),
            ],
        ),
        ribbon(
            22,
            [
                (60, 19, 2.5, 0),
                (60, 26, 2.5, 0),
                (55, 43, 2.3, 0.9),
                (39, 61, 1.8, 2),
                (22, 71, 1, 2.4),
                (-10, 76, 0, 2.9),
            ],
        ),
        ribbon(
            27.9,
            [
                (49, 24, 3, 0),
                (49, 37, 3, 0),
                (48, 51, 2.6, 1),
                (37, 65, 1.6, 2.2),
                (21, 73, 1, 2.4),
                (-11, 76, 0, 3),
            ],
        ),
        ribbon(
            30.15,
            [
                (46, 26, 3, 0),
                (46, 38, 3, 0),
                (46, 52, 2.6, 1),
                (38, 64, 1.6, 2.2),
                (32, 68, 1, 2.4),
                (20, 73, 0, 3),
            ],
        ),
    ]
    a = Part.makeLoft(rings, True, True)
    for s in (-1, 1):
        y = s * 72
        tab = box(FOOT - 5, FOOT + 16, y - 4, y + 4, 22.15, 27.9)
        a = a.fuse(tab).cut(disk(1.7, 16, 31, FOOT, y))
        a = a.cut(box(-16, FOOT + 10.5, y - 10, y + 10, 27.9, 35))
        a = a.cut(disk(3.45, -6, 22.15, FOOT, y))
    for n in range(-2, 3):
        length = 20 - 2.7 * abs(n)
        y = n * 6.6
        slot = mount.donor.window(
            y - 1.42, y + 1.42, 11 - length / 2, 11 + length / 2, 1.4, 35, 38
        )
        a = a.cut(moved(slot, pose(rot=R(V(1, 1, 1), 120))))
    return a.removeSplitter()


def parts(source):
    result = []
    for i in mount.recessed(source):
        if i.name == "Bar":
            result.append(mount.changed(i, rail(source), "R6-Bar"))
        elif i.name in ("Link111", "Link114"):
            # Two short M4 caps take over the mechanical stops at the R5 radius.
            p = i.shape.Placement
            screw = moved(i.shape, p.inverse()).cut(box(-5, 5, -5, 5, -10, -5))
            screw.Placement = p
            result.append(
                Item(
                    "Stop" + i.name[4:],
                    "SHCS-M4x5",
                    "Camera",
                    screw,
                    solid_body(screw, 7.8),
                )
            )
        elif i.name not in (*SCREWS, "Oak", "Hood"):
            result.append(i)
    for i in mount.donor.old.parts(source):
        if i.name in (*PANELS, *SCREWS, "Oak"):
            result.append(mount.shifted(i, OFFSET))
    chin = jaw()
    result.append(Item("Chin", "R6-Chin", "Camera", chin, solid_body(chin, 1.15)))
    assert len({i.name for i in result}) == len(result)
    return result


def build():
    source = App.openDocument(str(loads.CAD / "assemblies/Head.FCStd"))
    try:
        return parts(source)
    finally:
        App.closeDocument(source.Name)
