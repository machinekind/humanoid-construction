"""Build the R4 parts in rigid group coordinates, using the R3 production interfaces."""

import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from motion import LUG, PIVOT, SHAFT, SIDES, frames

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import loads
import Part
from placement import P, R, V, X, Y, Z

App = loads.App
DOWN = R(X, 180)
CAMERA_FOOT = V(-10, 0, 38.9)
YAW_FACE = -12.0
SADDLE_X = (PIVOT + SHAFT[0])[0]
POST_Y = 54.0
POST_X = PIVOT[0]
LEG = 23.8
IDENTITY = P()
NO_ROTATION = R()


def pose(x=0, y=0, z=0, rot=None):
    return P(V(x, y, z), rot or R())


def placement(transform):
    r, t = transform
    m = App.Matrix()
    for i in range(3):
        for j in range(3):
            setattr(m, f"A{i + 1}{j + 1}", float(r[i, j]))
    return P(V(*t), R(m))


def moved(shape, p):
    result = shape.copy()
    result.Placement = p * result.Placement
    return result


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def disk(r, z0, z1, x=0, y=0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def tube(inside, outside, z0, z1):
    return disk(outside, z0, z1).cut(disk(inside, z0 - 1, z1 + 1))


def radial(radius, lo, hi, direction):
    return Part.makeCylinder(radius, hi - lo, direction * lo, direction)


def profile(points, z, h):
    vertices = [V(x, y, z) for x, y in points]
    return Part.Face(Part.makePolygon(vertices + [vertices[0]])).extrude(Z * h)


def base(post_x=POST_X, saddle_x=SADDLE_X, saddle_y=45):
    """Single 6 mm bridge. Bottom spotfaces below keyed saddle and post feet."""
    a = box(-69, 69, -25, 25, 0, 6)
    for s in (-1, 1):
        a = a.fuse(
            profile(
                [
                    (-69, 24 * s),
                    (69, 24 * s),
                    (42, 60 * s),
                    (-14, 60 * s),
                    (-35, 51 * s),
                    (-69, 51 * s),
                ],
                0,
                6,
            )
        )
    for x, y in product((-62.5, 62.5), (-20, 20)):
        a = a.cut(disk(2.2, -1, 7, x, y)).cut(disk(4, 4.8, 7, x, y))
    for s in (-1, 1):
        for cx, y, h in ((saddle_x, saddle_y * s, 10.5), (post_x, POST_Y * s, 12)):
            a = a.cut(box(cx - 8.1, cx + 8.1, y - 3.03, y + 3.03, 4.35, 7))
            for x in (cx - h, cx + h):
                a = a.cut(disk(1.7, -1, 7, x, y)).cut(disk(3.2, -1, 3.2, x, y))
    for sign in (-1, 1):
        for x in (-72, 51):
            a = a.cut(box(x, x + 21, sign * 30 - 5, sign * 30 + 5, -1, 7))
    # One rib connects the post centres. Leave the saddle feet on a full web.
    for x0, x1, y in [(-45, 4, 36), (16, 45, 41)]:
        slot = box(x0, x1, -y, y, -1, 7)
        a = a.cut(slot.makeFillet(8, [e for e in slot.Edges if e.BoundBox.ZLength > 7]))
    return a.removeSplitter()


def post(height=PIVOT[2] - 6):
    section = [
        (-18, -height),
        (18, -height),
        (18, -height + 13),
        (9, -5),
        (9, 0),
        (-9, 0),
        (-9, -5),
        (-18, -height + 13),
    ]
    u = profile(section, -3, 6).fuse(disk(9, -3, 3))
    # In the profile frame -Z is outboard. Seat the outer ring against 1 mm of stock.
    u = u.cut(disk(6, -4, 2)).cut(disk(5, 1, 4))
    u = u.cut(
        disk(8, -4, 4, 0, -height + 24)
        .fuse(disk(5, -4, 4, 0, -19))
        .fuse(
            profile([(-8, 24 - height), (8, 24 - height), (5, -19), (-5, -19)], -4, 8)
        )
    )
    u = moved(u, pose(rot=R(X, 90)))
    u = u.fuse(box(-8, 8, -3, 3, -height - 1.5, -height))
    for x in (-12, 12):
        u = u.cut(disk(1.5, -height - 1, -height + 11, x))
    return u.removeSplitter()


def hoop():
    """One profiled pitch ring. The roll bearings enter from the two X flats."""
    a = tube(41.5, 46.5, -7.5, 7.5).common(box(-47, 47, -50, 50, -9, 9))
    for s in (-1, 1):
        a = a.fuse(
            box(-9, 9, 38, 50, -7.5, 7.5) if s == 1 else box(-9, 9, -50, -38, -7.5, 7.5)
        )
        a = a.fuse(
            box(41, 47, -9, 9, -7.5, 7.5) if s == 1 else box(-47, -41, -9, 9, -7.5, 7.5)
        )
        a = a.cut(radial(6, 42, 49, X * s)).cut(radial(5, 39, 43, X * s))
        a = a.cut(radial(2.5, 39.8, 51, Y * s))
    return a.removeSplitter()


def carrier():
    """The two outer races seat from opposite sides, leaving a central web."""
    a = tube(29.5, 34, -13.8, 15)
    for s in (-1, 1):
        a = a.fuse(box(32, 40, -6, 6, -7, 7) if s == 1 else box(-40, -32, -6, 6, -7, 7))
        a = a.cut(radial(2.5, 30, 41, X * s))
    for x, y in product((-LEG, LEG), repeat=2):
        a = a.fuse(disk(3.6, -20, 3, x, y)).cut(disk(1.5, -21, -11, x, y))
    a = a.cut(disk(31, -14, -7.8)).cut(disk(31, 9, 16))
    return a.removeSplitter()


def cup():
    """Hollow journal, inner-race shoulder and front face of the inverted case."""
    a = disk(25, -14, 15).fuse(disk(26.4, 15, 17.2))
    a = a.cut(disk(23.3, -11, 19)).cut(disk(16, -16, 0))
    d = 20.5 / np.sqrt(2)
    for x, y in product((-d, d), repeat=2):
        a = a.cut(disk(1.7, -16, -10, x, y))
    return a.removeSplitter()


def beam(x=LUG[0, 0], end=42.0):
    """One reaction plate takes both link pins and both compliant drive bushes."""
    a = profile(
        [
            (x - 5, -end),
            (x + 5, -end),
            (x + 5, -28),
            (29, -28),
            (29, -19),
            (14, -13),
            (14, 13),
            (29, 19),
            (29, 28),
            (x + 5, 28),
            (x + 5, end),
            (x - 5, end),
        ],
        -26,
        6,
    )
    for sign in (-1, 1):
        a = a.cut(Part.makeCylinder(1.5, 8, V(x, (end + 0.5) * sign, -23), -sign * Y))
        a = a.cut(disk(3.7, -27, -19, sign * 7 * np.cos(np.pi / 6), -sign * 3.5))
        a = a.cut(disk(4.5, -27, -25, sign * 7 * np.cos(np.pi / 6), -sign * 3.5))
    for leg_x, leg_y in product((-LEG, LEG), repeat=2):
        a = a.cut(disk(1.7, -27, -19, leg_x, leg_y))
    for s in (-1, 1):
        a = a.cut(disk(7, -27, -19, -22, s * 14))
    return a.removeSplitter()


def rail(r3):
    """Retain the two M4 pads, temple and chin seats from the R3 rail."""
    a = moved(r3.Rail.Shape, P(CAMERA_FOOT - r3.Oak.Placement.Base, R()))
    # Replace the central web, including both obsolete spine counterbores.
    a = a.fuse(disk(24, 33.9, 38.9))
    # No solid boss under the centre: four 8 mm standoffs carry the M3 preload.
    a = a.cut(disk(10, 33, 40))
    d = 20.5 / np.sqrt(2)
    for x, y in product((-d, d), repeat=2):
        a = a.cut(disk(1.7, 25, 40, x, y)).cut(disk(3, 35.65, 40, x, y))
    return a.removeSplitter()


def chin():
    """Shallow U-shaped PA12 rim, open at the back for the yaw sweep."""
    a = box(31, 35, -73, 73, 30, 37)
    for s in (-1, 1):
        y = s * 72
        a = a.fuse(box(-14, 35, y - 3.5, y + 3.5, 28.15, 33.9))
        a = a.cut(disk(1.7, 27, 35, -10, y))
    return a.removeSplitter()


@dataclass
class Item:
    name: str
    part: str
    group: str
    shape: object
    body: loads.Body


def solid_body(shape, density):
    pieces = []
    for s in shape.Solids:
        m = density * 1e-6
        inertia = np.asarray(s.MatrixOfInertia.A).reshape(4, 4)[:3, :3]
        pieces.append(
            loads.Body(s.Volume * m, np.array(s.CenterOfGravity[:]), inertia * m)
        )
    return loads.combine(pieces)


def parts(r3):
    """Return individual solids, their installed order codes and their inertias."""
    items = []

    def add(group, name, number, shape, p=IDENTITY, density=2.7, body=None):
        shape = moved(shape, p)
        if body is None:
            body = solid_body(shape, density)
        items.append(Item(name, number, group, shape, body))

    def reuse(group, link, p=IDENTITY, name=None):
        o = link.LinkedObject
        code = getattr(o, "PartNumber", "Output")
        if code == "DM-J3507-2EC":
            code = link.OrderCode
            assert code == "DM-J3507-2EC (48 V)"
        if code == "Output":
            body = loads.Body(0.0, np.zeros(3), np.zeros((3, 3)))
        else:
            body = loads.located(loads.component(o), p * link.Placement)
        add(group, name or link.Name, code, link.Shape, p, body=body)

    def screw(group, name, source, x, y, z, rot=NO_ROTATION):
        reuse(group, source, pose(x, y, z, rot) * source.Placement.inverse(), name)

    add("Base", "Bridge", "R4-Bridge", base())
    for i in (0, 1, 4, 5):
        reuse("Base", r3.getObject(f"Link{i}"))
    for link in r3.Deck.Group:
        if link.TypeId != "App::Link":
            continue
        number = getattr(link.LinkedObject, "PartNumber", "")
        if (
            number in ("DM-J3507-2EC", "Neck-Saddle")
            or "Saddle" in str(link.ExpressionEngine)
            or link.Name in ("Link51", "Link52", "Link55", "Link56")
        ):
            reuse("Base", link, pose(SADDLE_X + 55))
    for side in SIDES:
        for host in (side + "Drive", side + "Rod"):
            for link in r3.getObject(host).Group:
                if link.TypeId == "App::Link":
                    reuse(host, link)
    for s, side in zip((1, -1), SIDES):
        add(
            "Base",
            side + "Post",
            "R4-Post",
            post(),
            pose(POST_X, s * POST_Y, PIVOT[2], R(Z, 0 if s == 1 else 180)),
        )
        for i, x in enumerate((POST_X - 12, POST_X + 12)):
            screw("Base", side + f"Foot{i}", r3.Link51, x, s * POST_Y, 3.2, DOWN)
    add("Pitch", "Gimbal", "R4-Gimbal", hoop())
    add("Tilt", "Housing", "R4-Housing", carrier())
    # Four identical 6 mm shoulder pivots, with thin inner-ring spacers.
    pin = disk(3, 0, 8).fuse(disk(5, 8, 12.5)).fuse(disk(2.5, -9.5, 0))
    for s in (-1, 1):
        for joint, d, radius, inner, outer in (
            ("Pitch", s * Y, 50, "Pitch", "Base"),
            ("Roll", s * X, 40, "Tilt", "Pitch"),
        ):
            key = joint + ("Plus" if s > 0 else "Minus")
            align = R(Z, d)
            anchor = P(d * radius, align)
            add(inner, key + "Pin", "Shoulder-6x8-M5", pin, anchor, 7.8)
            for i, z in enumerate((0.0, 6.05)):
                add(
                    inner,
                    key + f"Shim{i}",
                    "R4-Sleeve",
                    tube(3.05, 3.7, z, z + 1.95),
                    anchor,
                    7.8,
                )
            seat = P(d * (radius + 2) + (V(*PIVOT) if outer == "Base" else V()), align)
            screw(outer, key + "Bearing", r3.LeftPitchBearing, *seat.Base, align)

    add("Tilt", "Reaction", "R4-Reaction", beam())
    for i, (x, y) in enumerate(product((-LEG, LEG), repeat=2)):
        screw("Tilt", f"Leg{i}", r3.Link138, x, y, -26, DOWN)
    for o in r3.Face.Group:
        if o.TypeId != "App::Link":
            continue
        if o.Name in (
            "Link139",
            "Link140",
            "Link141",
            "Link149",
            "Link150",
            "Link151",
            "LeftLugSpacer",
            "RightLugSpacer",
        ):
            reuse(
                "Tilt",
                o,
                pose(
                    LUG[0, 0] + 32,
                    np.sign(o.Placement.Base.y) * (LUG[0, 1] - 46),
                    LUG[0, 2],
                ),
            )
    # The output is stationary in the cradle. The case and the rail turn together.
    flip = pose(z=YAW_FACE - 8, rot=DOWN)
    for name in ("YawOutput", "YawHub", *(f"Link{i}" for i in range(26, 38))):
        reuse("Tilt", r3.getObject(name), flip)
    reuse(
        "Camera",
        r3.YawCase,
        pose(z=YAW_FACE, rot=DOWN) * r3.YawCase.Placement.inverse(),
    )
    add("Camera", "Journal", "R4-Journal", cup())
    # The front case screws capture a flat reverse-load keeper below the journal.
    keeper = tube(16, 26.4, -15, -14)
    d = 20.5 / np.sqrt(2)
    for x, y in product((-d, d), repeat=2):
        keeper = keeper.cut(disk(1.7, -16, -13, x, y))
    add("Camera", "Keeper", "R4-Keeper", keeper)
    for i, z in enumerate((-13.8, 9)):
        shape = tube(25, 31, z, z + 6)
        add("Tilt", f"Race{i}", "6710", shape, density=34000 / shape.Volume)
    d = 20.5 / np.sqrt(2)
    for i, (x, y) in enumerate(product((-d, d), repeat=2)):
        screw("Camera", f"Front{i}", r3.Link70, x, y, -15, DOWN)
        add(
            "Camera",
            f"Standoff{i}",
            "Spacer-3.2x7x8",
            tube(1.6, 3.5, 25.9, 33.9),
            pose(x, y),
        )
        screw("Camera", f"Rear{i}", r3.Link75, x, y, 35.65)
    add("Camera", "Bar", "R4-Bar", rail(r3))
    add("Camera", "Chin", "R4-Chin", chin(), density=1.15)
    shift = P(CAMERA_FOOT - r3.Oak.Placement.Base, R())
    for name in (
        "Oak",
        "LeftTemple",
        "RightTemple",
        "Crown",
        *(
            f"Link{i}"
            for i in (111, 112, 113, 114, 115, 116, 152, 153, 154, 155, 159, 160)
        ),
    ):
        reuse("Camera", r3.getObject(name), shift)
    assert len({i.name for i in items}) == len(items)
    return items


def build():
    source = App.openDocument(str(loads.CAD / "assemblies/Head.FCStd"))
    try:
        return parts(source)
    finally:
        App.closeDocument(source.Name)


def bodies(items):
    result = {}
    for name in frames(0, 0, 0):
        group = [i.body for i in items if i.group == name]
        # Half of each bearing is carried by the turning journal, as in R3.
        for item in items:
            if item.part == "6710" and name in ("Tilt", "Camera"):
                b = item.body
                f = 0.5 if name == "Camera" else -0.5
                group.append(loads.Body(b.mass * f, b.centre, b.inertia * f))
        result[name] = loads.combine(group)
    return result


if __name__ == "__main__":
    items = build()
    for k, b in bodies(items).items():
        print(k, b.mass, b.centre)
    print("Installed", sum(i.body.mass for i in items))
