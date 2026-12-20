"""Static seats, installed travel and local clearances in upper-rail coordinates."""

import argparse
from itertools import combinations, product

import fcl
import numpy as np

import cassette
import head
import kinematics as g
from hardware import SIDES, catalogue

# isort: split
import fit
from model import App, V, Z, box, loads, moved, placement, pose

STOPS = ((-66, 66), (-17.25, 43), (-16.75, 16.75))


def samples(i, step, overrun=0.1):
    a, b = g.motion.LIMITS[i]
    lo, hi = STOPS[i]
    return [*np.arange(a, b + 0.001, step), lo + overrun, hi - overrun]


def at(q):
    return {k: placement(v) for k, v in g.frames(*q).items()}


def touches(a, b):
    return fcl.collide(a, b, fcl.CollisionRequest(), fcl.CollisionResult()) > 0


def envelope(s):
    b = s.BoundBox
    return box(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def installed():
    items = head.build()
    with catalogue() as kit:
        cassette.vertical(kit)
        cassette.rear(kit)
    boards = cassette.boards()
    chest = cassette.chest()
    return items + kit.items, boards, chest


def upright_arms():
    """Conservative bounds in the stored standing configuration."""
    doc = App.openDocument(str(loads.CAD / "assemblies/Czesio.FCStd"))
    try:
        return {
            name: moved(envelope(doc.getObject(name).Shape), pose(z=-1060))
            for name in ("Component018", "Component020")
        }
    finally:
        App.closeDocument(doc.Name)


def seats(items):
    obj = {i.name: i for i in items}
    assert len(obj) == len(items)
    for i in items:
        assert i.shape.isValid() and len(i.shape.Solids), i.name
        if i.part.startswith("R7-"):
            assert len(i.shape.Solids) == 1, i.name
    for side, s in SIDES:
        case = obj[side + "Case"].shape
        assert case.BoundBox.ZMax <= -2.99
        for axis in ("Pitch", "Roll"):
            seat = obj[side + axis + "Bearing"].shape
            pin = obj[side + axis + "Pin"].shape
            assert np.isclose(pin.Volume, obj["LeftPitchPin"].shape.Volume)
            assert np.isclose(
                seat.BoundBox.Center[1 if axis == "Pitch" else 0],
                s * (36.5 if axis == "Pitch" else 35),
            )
    for q in product(*[(lo, 0, hi) for lo, hi in g.motion.LIMITS]):
        loc = at(q)

        def centre(name, loc=loc):
            i = obj[name]
            return loc[i.group].multVec(i.shape.CenterOfGravity)

        for side, s in SIDES:
            for end, h in (("Lower", 0), ("Upper", g.ROD)):
                ball = centre(side + end + "Ball")
                assert loc[side + "Rod"].multVec(V(0, 0, h)).isEqual(ball, 1e-6), (
                    side,
                    q,
                    end,
                )
            for joint in ("Pitch", "Roll"):
                bearing = side + joint + "Bearing"
                pin = side + joint + "Pin"

                def datum(name, loc=loc):
                    i = obj[name]
                    return loc[i.group] * i.shape.Placement

                assert (
                    datum(bearing)
                    .multVec(Z * 2)
                    .isEqual(datum(pin).multVec(Z * 2.05), 1e-6)
                )
        for drive in ("Left", "Right", "Yaw"):
            a, b = (obj[drive + end] for end in ("Case", "Flange"))
            p1, p2 = (loc[i.group] * i.shape.Placement for i in (a, b))
            for h in (0, 10):
                assert p1.multVec(h * Z).isEqual(p2.multVec(h * Z), 1e-6), (drive, q)
    print("Shaft and ball centres at 27 poses")


def neutral(items, boards, chest):
    d = fit.world(items, (0, 0, 0), g.frames)
    # Inspect the actual PCB solids at their taps. Use full cuboids in motion.
    for name, b in boards.items():
        for k, s in (d | chest).items():
            if b.BoundBox.intersect(s.BoundBox):
                for part in b.Solids:
                    assert fit.penetration(part, s) < 0.001, (name, k)
    assert not boards["Pi"].BoundBox.intersect(boards["RBE"].BoundBox)
    taps = {
        (side + end + "Rail", "Chest/Component" + rail)
        for side, _ in SIDES
        for end, rail in [("Front", "001"), ("Back", "009"), ("Card", "009")]
    }
    taps.update((f"PiWall{j}", "Chest/Component009") for j in range(2))
    seen = set()
    for (n, a), (m, b) in combinations((d | chest).items(), 2):
        if n not in d or not a.BoundBox.intersect(b.BoundBox):
            continue
        overlap = fit.penetration(a, b)
        if overlap > 0.001:
            assert (n, m) in taps and overlap < 24, (n, m, overlap)
            seen.add((n, m))
    assert seen == taps
    for port, plug in cassette.plugs().items():
        gap, name = min(
            (plug.distToShape(s)[0], k)
            for k, s in (d | chest).items()
            if s.BoundBox.ZMin < -85
        )
        assert gap > 1, (port, name, gap)
        assert fit.penetration(plug, boards["Pi"]) < 0.001
        print(port, name, "gap", round(gap, 3))
    print("Installed neutral solids, pilot engagements", len(seen))


def sweep(items, obstacles):
    # Split the mating surfaces out of the parent meshes. Exempt
    # only a single intended pair at a time, keeping all its neighbours live.
    paired = []
    for side, _ in SIDES:
        for axis in ("Pitch", "Roll"):
            paired.append({side + axis + "Pin", side + axis + "Bearing"})
        for end in ("Lower", "Upper"):
            paired.append({side + end + "Ball", side + end + "Socket"})
    for key in ["Left", "Right", "Yaw"]:
        paired.append({key + "Case", key + "Flange"})
    individual = set.union(*paired)
    shapes = {"Base": list(obstacles.values())}
    groups = {}
    for i in items:
        key = i.name if i.name in individual else i.group
        shapes.setdefault(key, []).append(i.shape)
        groups[key] = i.group
    meshes = {k: fit.mesh(v) for k, v in shapes.items()}
    checks = [
        (a, b)
        for a, b in combinations(groups, 2)
        if groups[a] != groups[b] and {a, b} not in paired
    ]
    angles = [samples(0, 5), samples(1, 2.5), samples(2, 2.5)]
    count = 0
    for p, r, y in product(angles[1], angles[2], angles[0]):
        loc = at((y, p, r))
        for name, obj in meshes.items():
            if y == angles[0][0] or groups[name] == "Camera":
                fit.transform(obj, loc[groups[name]])
        for a, b in checks:
            pair = {groups[a], groups[b]}
            if "Camera" not in pair and y != angles[0][0]:
                continue
            if pair <= {"Camera", "Pitch", "Tilt"} and p != angles[1][0]:
                continue
            if pair == {"Camera", "Tilt"} and r != angles[2][0]:
                continue
            assert not touches(meshes[a], meshes[b]), (a, b, y, p, r)
        count += 1
    print("Moving pairs", len(checks), "poses", count)


def stops(items):
    d = {i.name: i.shape for i in items}
    for axis, ends in enumerate(STOPS):
        for limit in ends:
            for shift in (-0.1, 0, 0.1):
                q = np.eye(3)[axis] * (limit + shift * np.sign(limit))
                loc = at(q)
                ga, a, gb, b = [
                    ("Camera", "Bench", "Tilt", "Yoke"),
                    ("Pitch", "Gimbal", "Base", "LeftPost"),
                    ("Pitch", "Gimbal", "Tilt", "Yoke"),
                ][axis]
                one = moved(d[a], loc[ga])
                two = moved(d[b], loc[gb])
                if shift < 0:
                    assert one.distToShape(two)[0] > 0.005, (limit, shift)
                elif shift > 0:
                    assert fit.penetration(one, two) > 1e-5, (limit, shift)
                else:
                    assert (
                        one.distToShape(two)[0] < 1e-5
                        and fit.penetration(one, two) < 1e-5
                    ), (limit, shift)
            print(a, b, limit)


def optics(items):
    # For each eye the rectilinear cone is bounded by four planes. Its bounding
    # box to the most forward point encloses every ray on both diagonals.
    d = {i.name: i.shape for i in items}
    x, z = g.CAMERA_X + 46.67, g.CAMERA_Z + 21.52
    a = d["Mask"]
    reach = a.optimalBoundingBox(False).XMax - x
    for y, h, v in [(-37.5, 127, 79.5), (37.5, 127, 79.5), (0, 95, 72)]:
        w, t = reach * np.tan(np.radians([h / 2, v / 2]))
        prism = box(x, x + reach, y - w, y + w, z - t, z + t)
        gap = prism.distToShape(a)[0]
        print("Pupil", y, "conservative aperture gap", round(gap, 3))
        assert gap > 1


def run(tasks):
    items, boards, chest = installed()
    obstacles = chest | {k: envelope(s) for k, s in boards.items()}
    for task in tasks:
        print(task, flush=True)
        if task == "neutral":
            seats(items)
            neutral(items, boards, chest)
        elif task == "sweep":
            sweep(items, obstacles | upright_arms() | cassette.plugs())
        elif task == "stops":
            stops(items)
        elif task == "optics":
            optics(items)
        else:
            raise ValueError(task)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "tasks", nargs="*", default=["neutral", "optics", "stops", "sweep"]
    )
    run(parser.parse_args().tasks)
