"""Generate the R5 part list from the proven R4 seats and R3 supplier models."""

import numpy as np

import geometry as g

# isort: split
import model as old
from model import (
    App,
    Item,
    Part,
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
    tube,
)


def window(x0, x1, y0, y1, r, z=-30, h=60):
    slot = box(x0, x1, y0, y1, z, z + h)
    return slot.makeFillet(r, [e for e in slot.Edges if e.BoundBox.ZLength > h - 0.01])


def bridge():
    """One profiled plate. Keep a continuous rim around the four rail mounts."""
    a = old.base(g.PIVOT[0], g.PIVOT[0] + g.SHAFT[0, 0], g.SHAFT[0, 1] + 2)
    a = a.cut(window(-54, 54, -17, 17, 5))
    a = a.cut(window(-40, 0, -38.5, 38.5, 5))
    for s in (-1, 1):
        a = a.cut(profile([(28, s * 61), (69, 27 * s), (70, 62 * s)], -1, 8))
    return a.removeSplitter()


def reaction():
    x, y, _ = g.LUG[0]
    a = old.beam(x, y - 5.5)
    a = a.cut(window(x - 5.5, -14, -18, 18, 4))
    for s in (-1, 1):
        a = a.cut(window(-15, 14, 16 * s - 3, 16 * s + 3, 2.95))
        # Integral roll stops touch the lower rim of the pitch member.
        a = a.fuse(box(-4, 4, min(25 * s, 42.25 * s), max(25 * s, 42.25 * s), -26, -20))
    return a.removeSplitter()


def crank(original, sign):
    """Preserve the flange, registers and pin bores. Move the link boss."""
    # The donor arm is a constant section for X between 16 and 33.
    crop = box(24, 60, -20, 20, -16, 16)
    root = original.cut(crop)
    end = moved(original.common(crop), pose(g.CRANK - 38))
    web = box(
        22, 27 + g.CRANK - 38, min(8 * sign, 12 * sign), max(8 * sign, 12 * sign), -5, 5
    )
    return root.fuse(web).fuse(end).removeSplitter()


def hood():
    """One open-backed PA12 cover, bolted to the two ends of the bar."""
    # In the profile frame X is lateral, Y vertical and Z points forward.
    outline = [
        (-80, -1),
        (-80, 46),
        (-65, 57),
        (-48, 60),
        (48, 60),
        (65, 57),
        (80, 46),
        (80, -1),
    ]
    inside = [
        (-77, -2),
        (-77, 45),
        (-63.8, 54.6),
        (-47.8, 57.5),
        (47.8, 57.5),
        (63.8, 54.6),
        (77, 45),
        (77, -2),
    ]
    a = profile(outline, -49, 77).cut(profile(inside, -50, 79))
    a = moved(a, pose(rot=R(V(1, 1, 1), 120)))
    # Crown ventilation and angled cheek openings.
    for x in range(-39, 21, 10):
        a = a.cut(window(x - 3, x + 3, -52, 52, 2.9, 51, 14))
    for z in (18, 29, 40):
        slot = window(-39, -4, -3.3, 3.3, 3.2, -90, 180)
        a = a.cut(moved(slot, pose(z=z, rot=R(Y, 12) * R(X, 90))))
    a = a.cut(box(-60, -20, -85, 85, -2, 10)).cut(box(1, 40, -85, 85, -2, 10))
    for x in (-5, -15):
        a = a.cut(Part.makeCylinder(1.7, 170, V(x, -85, 2.5), Y))
    return moved(a.removeSplitter(), pose(z=33.9 - g.BAR_DROP))


def parts(source):
    items = []

    def add(name, code, group, shape, density=2.7):
        items.append(Item(name, code, group, shape, solid_body(shape, density)))

    def shift(i, p):
        items.append(
            Item(i.name, i.part, i.group, moved(i.shape, p), loads.located(i.body, p))
        )

    stock = old.parts(source)
    parts_by_name = {i.name: i for i in stock}
    delta = g.PIVOT - old.PIVOT
    seat = g.PIVOT + g.SHAFT[0] - (old.PIVOT + old.SHAFT[0])
    for i in stock:
        n = i.name

        def replace(s, code=None, density=2.7, n=n, i=i):
            add(n, code or "R5-" + n, i.group, s, density)

        if n == "Bridge":
            replace(bridge())
        elif n in ("LeftPost", "RightPost"):
            sign = 1 if n == "LeftPost" else -1
            q = pose(g.PIVOT[0], 54 * sign, g.PIVOT[2], R(Z, 0 if sign == 1 else 180))
            a = old.post(g.PIVOT[2] - 6)
            drill = pose(
                g.PIVOT[0] - 2.45, 51 * sign, g.PIVOT[2] - 11.47, R(Z, -sign * Y)
            )
            a = moved(a, q).cut(
                moved(disk(1.5, -7, 1).fuse(disk(1.8, -0.35, 1)), drill)
            )
            replace(a, "R5-Post")
            cap = parts_by_name["Link70"]
            add(
                n + "Stop",
                cap.part,
                "Base",
                moved(cap.shape, drill * cap.shape.Placement.inverse()),
                7.8,
            )
        elif "Foot" in n:
            shift(i, pose(delta[0]))
        elif n.startswith("Pitch") and n.endswith("Bearing"):
            shift(i, pose(*delta))
        elif i.group == "Base" and i.part != "SHCS-M4x10":
            shift(i, pose(seat[0], np.sign(i.body.centre[1]) * seat[1]))
        elif i.part == "Neck-Crank":
            replace(crank(i.shape, 1 if n == "LeftCrank" else -1), "R5-Crank")
        elif n in ("Link137", "Link138", "Link147", "Link148"):
            shift(i, pose(g.CRANK - 38))
        elif i.group.endswith("Rod"):
            if i.part.startswith("Stud-"):
                replace(disk(1.5, 11.5, g.ROD - 11.5), f"Stud-M3x{g.ROD - 23:g}", 7.8)
            elif i.body.centre[2] > 26.5:
                shift(i, pose(z=g.ROD - 53))
            else:
                items.append(i)
        elif n == "Reaction":
            replace(reaction())
        elif n == "Housing":
            # Blind thread in the rear ear above the radial M5.
            replace(i.shape.cut(disk(1.5, 3.2, 8, -37.25, 0)))
            add(
                "YawPillar",
                "Spacer-3.5x5x17",
                "Tilt",
                moved(tube(1.75, 2.5, 7, 24), pose(-37.25)),
            )
            screw = source.Link39
            add(
                "YawStop",
                "SHCS-M3x20",
                "Tilt",
                moved(screw.Shape, pose(-37.25, 0, 24) * screw.Placement.inverse()),
                7.8,
            )
        elif i.group == "Tilt" and (
            i.part in ("Neck-Spacer", "igubal-Ball", "SHCS-M3x16")
        ):
            v = g.LUG[0] - old.LUG[0]
            shift(i, pose(v[0], np.sign(i.body.centre[1]) * v[1]))
        elif n.startswith("Standoff"):
            a = tube(1.6, 3.5, 25.9, 33.9 - g.BAR_DROP)
            replace(moved(a, i.shape.Placement), f"Spacer-3.2x7x{8 - g.BAR_DROP:g}")
        elif n.startswith("Rear"):
            screw = parts_by_name["Link51" if g.BAR_DROP == 6 else "Leg0"]
            s = moved(
                screw.shape,
                pose(*i.shape.Placement.Base[:2], 35.65 - g.BAR_DROP)
                * screw.shape.Placement.inverse(),
            )
            replace(s, screw.part, 7.8)
        elif n == "Bar":
            a = i.shape
            for y in (-72, 72):
                a = a.fuse(disk(1.51, 33.9, 38.9, -10, y))
            replace(moved(a.removeSplitter(), pose(z=-g.BAR_DROP)))
        elif n == "Oak" or n in ("Link111", "Link114"):
            shift(i, pose(z=-g.BAR_DROP))
        elif n in ("Link112", "Link113", "Link115", "Link116"):
            s = parts_by_name["Link70"]
            p = i.shape.Placement
            p.Base += V(0, -np.sign(p.Base.y), -g.BAR_DROP)
            replace(moved(s.shape, p * s.shape.Placement.inverse()), s.part, 7.8)
        elif n in (
            "Crown",
            "RightTemple",
            "LeftTemple",
            "Chin",
            "Link152",
            "Link153",
            "Link154",
            "Link155",
            "Link159",
            "Link160",
        ):
            continue
        else:
            items.append(i)
    add("Hood", "R5-Hood", "Camera", hood(), 1.15)
    assert len({i.name for i in items}) == len(items)
    return items


def build():
    source = App.openDocument(str(loads.CAD / "assemblies/Head.FCStd"))
    try:
        return parts(source)
    finally:
        App.closeDocument(source.Name)


if __name__ == "__main__":
    items = build()
    for i in items:
        if i.part.startswith("R5-"):
            print(i.name, i.shape.BoundBox, i.body.mass * 1000, len(i.shape.Solids))
    bodies = old.bodies(items)
    for k, b in bodies.items():
        print(k, b.mass * 1000, b.centre)
    print("Mass", sum(i.body.mass for i in items))
