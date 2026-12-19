"""One open frame and two hanging saddles retain the four original rail seats."""

from itertools import product

import numpy as np

import layout as g

# isort: split
import design as donor
from model import (
    Item,
    R,
    V,
    X,
    Y,
    Z,
    box,
    disk,
    loads,
    moved,
    pose,
    profile,
    solid_body,
)


def changed(item, shape, code, density=2.7):
    return Item(item.name, code, item.group, shape, solid_body(shape, density))


def shifted(item, p):
    return Item(
        item.name,
        item.part,
        item.group,
        moved(item.shape, p),
        loads.located(item.body, p),
    )


def frame():
    """Cut through for the cranks, controller ears, fasteners and both cases."""
    half = [
        (-76, 0),
        (-76, 59),
        (-67, 68),
        (53, 68),
        (76, 45),
        (76, 0),
        (56, 0),
        (56, 36),
        (38, 45),
        (24, 45),
        (19, 49),
        (19, 60),
        (-54, 60),
        (-54, 37),
        (-69, 37),
        (-69, 24.4),
        (-55, 24.4),
        (-55, 0),
    ]
    half_frame = profile(half, 0, 6)
    a = half_frame.fuse(half_frame.mirror(V(), Y)).removeSplitter()
    # The front tray screws also need access from above.
    for sign in (-1, 1):
        a = a.cut(box(51, 69, sign * 30.5 - 6.1, sign * 30.5 + 6.1, -1, 7))
        for x in (-62.5, 62.5):
            a = a.cut(disk(2.2, -1, 7, x, sign * 20)).cut(disk(4, 4.8, 7, x, sign * 20))
        for y, bolts in [
            (sign * 45, g.SADDLE_BOLTS),
            (sign * 54, g.PIVOT[0] + np.array([-12, 12])),
        ]:
            center = np.mean(bolts)
            width = 3.2 if abs(y) == 45 else 8.1
            a = a.cut(box(center - width, center + width, y - 3.03, y + 3.03, 4.35, 7))
            for x in bolts:
                a = a.cut(disk(1.7, -1, 7, x, y)).cut(disk(3.2, -1, 3.2, x, y))
    return a.removeSplitter()


def saddle(sign):
    """Reuse the 32 mm through bore and the four 41 mm PCD recesses."""
    x, z = g.CASE_X, g.CASE_Z
    u = disk(24.5, -3, 3, x, z).fuse(box(-73, x - 17, 6, 20, -3, 3))
    c = np.mean(g.SADDLE_BOLTS)
    u = u.fuse(box(c - 3.1, c + 3.1, 4.5, 7, -3, 3)).cut(disk(16, -4, 4, x, z))
    d = 20.5 / np.sqrt(2)
    for dx, dz in product((-d, d), repeat=2):
        u = u.cut(disk(1.7, -4, 4, x + dx, z + dz)).cut(
            disk(3.1, -4, -1, x + dx, z + dz)
        )
    u = moved(u, pose(y=45, rot=R(X, 90)))
    for b in g.SADDLE_BOLTS:
        u = u.cut(disk(1.5, 4, 16, b, 45))
    u = u.removeSplitter()
    return u if sign == 1 else u.mirror(V(), Y)


def upright():
    """Relieve the forward edge for the jaw. Keep the two 6 mm shoulder seats."""
    h = g.PIVOT[2] - 6
    section = [
        (-16, -h),
        (18, -h),
        (18, -h + 13),
        (1, -48),
        (-1, -33),
        (1, -21),
        (9, -5),
        (9, 0),
        (-9, 0),
        (-9, -5),
        (-15, -47),
        (-16, -h + 13),
    ]
    u = profile(section, -3, 6).fuse(disk(9, -3, 3))
    u = u.cut(disk(6, -4, 2)).cut(disk(5, 1, 4))
    # Lightening hole under the roll stop screw.
    pocket = profile([(-11, -54), (-3, -54), (-5, -27), (-9, -27)], -4, 8)
    u = u.cut(pocket.fuse(disk(4, -4, 4, -7, -54)).fuse(disk(2, -4, 4, -7, -27)))
    u = moved(u, pose(rot=R(X, 90)))
    u = u.fuse(box(-8, 8, -3, 3, -h - 1.5, -h))
    for x in (-12, 12):
        u = u.cut(disk(1.5, -h - 1, -h + 11, x))
    return u.removeSplitter()


def base(items):
    for i in items:
        n = i.name
        if i.group != "Base" or i.part == "SHCS-M4x10":
            yield i
        elif n == "Bridge":
            yield changed(i, frame(), "R6-Bridge")
        elif n.endswith("Saddle"):
            yield changed(i, saddle(np.sign(i.body.centre[1])), "R6-Saddle")
        elif n.endswith("Post"):
            s = int(np.sign(i.body.centre[1]))
            q = pose(g.PIVOT[0], 54, g.PIVOT[2])
            stop = pose(g.PIVOT[0] - 2.45, 51 * s, g.PIVOT[2] - 11.47, R(Z, -s * Y))
            a = moved(upright(), q)
            if s == -1:
                a = a.mirror(V(), Y)
            a = a.cut(moved(disk(1.5, -7, 1).fuse(disk(1.8, -0.35, 1)), stop))
            yield changed(i, a, "R6-Post")
        elif "Foot" in n:
            yield shifted(i, pose(g.SHIFT[0]))
        elif i.part == "SHCS-M3x10":
            k = int(i.shape.Placement.Base.x > -53)
            yield shifted(i, pose(g.SADDLE_BOLTS[k] - i.shape.Placement.Base.x))
        else:
            yield shifted(i, pose(*g.SHIFT))


def recessed(source):
    """Mount the R5 working groups over the new frame."""
    return list(base(donor.parts(source)))
