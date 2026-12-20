"""Measure R4 seats with OpenCascade and screen moving pairs with FCL."""

from itertools import combinations, product

import fcl
import numpy as np

from model import App, P, R, V, Y, Z, box, build, loads, moved, placement
from motion import LIMITS, PIVOT, ROD, SHAFT, SIDES, frames, solve

# isort: split
# model adds the directory with the R3 mesh helpers to the import path.
from clearance import mesh, penetration, transform


def world(items, q, frames=frames):
    locations = {k: placement(v) for k, v in frames(*q).items()}
    return {i.name: moved(i.shape, locations[i.group]) for i in items}


def seats(items, frames=frames, pivot=PIVOT, rod_length=ROD):
    objects = {i.name: i for i in items}
    for i in items:
        assert i.shape.isValid() and len(i.shape.Solids) > 0, i.name
        if i.part.startswith(("R4-", "R5-", "R6-")):
            assert len(i.shape.Solids) == 1, i.name
    for q in product(*[(lo, 0, hi) for lo, hi in LIMITS]):
        poses = {k: placement(v) for k, v in frames(*q).items()}
        for i, side in enumerate(SIDES):
            arm, rod = poses[side + "Drive"], poses[side + "Rod"]
            for z, name, parent in [
                (0, ("Link137", "Link147")[i], arm),
                (rod_length, ("Link139", "Link149")[i], poses["Tilt"]),
            ]:
                point = parent.multVec(objects[name].shape.CenterOfGravity)
                assert (rod.multVec(V(0, 0, z)) - point).Length < 1e-5, (q, name)
            shaft = arm.multVec(objects[side + "Flange"].shape.Placement.Base)
            np.testing.assert_allclose(
                shaft[:], objects[side + "Case"].shape.Placement.Base[:], atol=1e-7
            )
        assert (
            poses["Tilt"]
            .multVec(objects["YawOutput"].shape.Placement.Base)
            .isEqual(
                poses["Camera"].multVec(objects["YawCase"].shape.Placement.Base), 1e-7
            )
        )
    # Check axial abutments on the actual solids as well as both inner spacers.
    import Part

    for side, sign in zip(SIDES, (1, -1), strict=True):
        suffix = "Plus" if sign > 0 else "Minus"
        for joint, host in [("Pitch", side + "Post"), ("Roll", "Gimbal")]:
            name = joint + suffix
            seat = objects[name + "Bearing"].shape
            point = seat.Placement.multVec(V(5.5, 0, 0))
            normal = seat.Placement.Rotation.multVec(Z)
            axis = Part.makeLine(point - normal * 2, point + normal * 2)
            face = objects[host].shape.common(axis)
            assert (
                abs(face.Length - 1) < 1e-5
                and face.distToShape(Part.Vertex(point))[0] < 1e-6
            ), name
            for index in ("0", "1"):
                spacer = objects[name + "Shim" + index].shape
                if joint == "Pitch":
                    spacer = moved(spacer, P(V(*pivot), R()))
                assert abs(spacer.distToShape(seat)[0] - 0.05) < 1e-6, name
    for name in ("Race0", "Race1"):
        for member in ("Journal", "Housing"):
            assert objects[member].shape.distToShape(objects[name].shape)[0] < 1e-6
    lower = objects["Race0"].shape
    np.testing.assert_allclose(
        objects["Keeper"].shape.distToShape(lower)[0], 0.2, atol=1e-6
    )
    print("Rod ends and drive axes seated at 27 poses, reverse keeper gap 0.20 mm")


def neutral(items, frames=frames):
    solids = world(items, (0, 0, 0), frames)
    doc = App.openDocument(str(loads.CAD / "assemblies/Controllers.FCStd"))
    try:
        for link in doc.Controllers.Group:
            if (
                link.TypeId == "App::Link"
                and link.Name != "RBE"
                and link.Shape.BoundBox.ZMax > 0
            ):
                solids["Tray" + link.Name] = link.Shape.copy()
    finally:
        App.closeDocument(doc.Name)
    for (a, s), (b, t) in combinations(solids.items(), 2):
        if not s.BoundBox.intersect(t.BoundBox):
            continue
        if a.startswith("Tray") and b.startswith("Tray"):
            continue
        union = s.BoundBox.united(t.BoundBox)
        if any(
            getattr(s.BoundBox, k) + getattr(t.BoundBox, k) - getattr(union, k) < 1e-5
            for k in ("XLength", "YLength", "ZLength")
        ):
            continue
        volume = penetration(s, t)
        if volume > 0.001:
            raise ValueError(f"{a} and {b}: {volume:.3f} mm³ interference")
    print(f"{len(items)} nominal solids/parts plus controller tabs and mounting screws")


def service(items, frames=frames, pivot=PIVOT, staged=None, *, deferred=()):
    """Check straight tool and screw head sweeps at each relevant build stage."""
    import Part

    geometry = world(items, (0, 0, 0), frames)
    screws = [i for i in items if i.part.startswith(("SHCS-", "Shoulder-"))]
    for i in screws:
        absent = set()
        if i.part == "SHCS-M4x10" and not (staged and i.name in staged):
            absent = {"LeftCase", "RightCase"}
        if i.name.startswith("Front") or i.name in {f"Link{n}" for n in range(26, 32)}:
            absent = {"Reaction", "Link35", "Link37"}
        if i.name.startswith("Rear"):
            absent = {"Oak"}
        if i.part == "SHCS-M4x8":
            absent = {"Gimbal"}
        if staged:
            absent.update(staged.get(i.name, ()))
        shape = geometry[i.name]
        point = shape.Placement.Base
        axis = shape.Placement.Rotation.multVec(Z)
        head = max((v.Point - point).dot(axis) for v in shape.Vertexes)
        tip = min((v.Point - point).dot(axis) for v in shape.Vertexes)
        radius = max((v.Point - point).cross(axis).Length for v in shape.Vertexes)
        key = 1.5 if i.part.startswith("SHCS-M3") else 2.0
        for r, length in [(radius + 0.04, head - tip + 1), (key, 45)]:
            probe = Part.makeCylinder(r, length, point + axis * (head + 0.01), axis)
            for name, other in geometry.items():
                if name == i.name or name in absent:
                    continue
                assert penetration(probe, other) < 0.001, (i.name, name)
    print(f"Checked {len(screws)} driver and extraction paths")

    # The completed motor cartridge enters the ring from above before fitting
    # the reaction plate, its studs, the shoulder pivots and the rods.
    hoop = geometry["Gimbal"]
    top = hoop.optimalBoundingBox(False).ZMax
    inside = Part.makeCylinder(41.5, top, V(pivot[0], 0, 0)).common(
        box(pivot[0] - 41, pivot[0] + 41, -38, 38, 0, top)
    )
    blocked = box(-180, 180, -180, 180, 0, top).cut(inside)
    for i in items:
        if i.group not in ("Tilt", "Camera") or i.name in deferred:
            continue
        if (
            i.name.startswith(("Leg", "Roll"))
            or i.part
            in (
                "R4-Reaction",
                "R5-Reaction",
                "Neck-Coupler",
                "igubal-Ball",
                "Neck-Spacer",
            )
            or (i.group == "Tilt" and i.part == "SHCS-M3x16")
        ):
            continue
        s = geometry[i.name]
        assert penetration(s, blocked) < 0.001, i.name
    print("Vertical insertion through the pitch ring")


def sweep(items, frames=frames, extra=None):
    # Split off contacting joints. All other moving pairs are screened.
    members = {}
    groups = {}

    def add(key, group, shape):
        members.setdefault(key, []).append(shape)
        assert groups.setdefault(key, group) == group

    for i in items:
        key = i.group
        if i.part == "NMB-L-1260ZZ":
            key = ("Pitch" if i.name.startswith("Pitch") else "Roll") + "Seat"
        if i.part == "6710":
            key = "YawSeat"
        if i.part == "Output":
            key = i.name + "Rotor"
        if i.part == "igubal-Ball":
            key = i.group + "Ball"
        if i.name in ("LeftPost", "RightPost"):
            key = "Upright"
        if i.part == "DM-J3507-2EC (48 V)":
            key = i.name
        if i.part == "R4-Journal":
            key = "Cup"
        if i.part == "Shoulder-6x8-M5":
            key = i.group + "Pin"
        if i.part == "R4-Sleeve":
            key = i.group + "Sleeve"
        if i.name in ("LeftCrank", "RightCrank"):
            key = i.group + "Arm"
        if i.part in (
            "Neck-Crown",
            "Neck-LeftTemple",
            "Neck-RightTemple",
            "R4-Chin",
            "R5-Hood",
            "R6-Chin",
        ):
            key = "Shell"
        add(key, i.group, i.shape)
    for x, y in product((-38.8, 11.8), (-119, 106)):
        add("Torso", "Base", box(x, x + 27, y, y + 13, 0, 37))
    for y in (-125, 95):
        add("Torso", "Base", box(-65.5, 65.5, y, y + 30, -60, 6))
    add("Torso", "Base", box(-103.5, -65.5, -60, 60, -39.5, -20.5))
    add("Torso", "Base", box(-96, -13, -65, -18, -85.5, -45.5))
    # Exclude only the intended bearing, spherical and shaft seating pairs.
    contacts = [
        ("YawSeat", "Cup"),
        ("YawOutputRotor", "YawCase"),
        ("PitchPin", "PitchSeat"),
        ("TiltPin", "RollSeat"),
    ]
    for side in SIDES:
        contacts.extend(
            [
                (side + "FlangeRotor", side + "Case"),
                (side + "DriveBall", side + "Rod"),
                ("TiltBall", side + "Rod"),
            ]
        )
    skip = {frozenset(c) for c in contacts}
    meshes = {k: mesh(v) for k, v in members.items()}
    minima = {}
    pairs = []
    for a, b in combinations(meshes, 2):
        if groups[a] == groups[b] or frozenset((a, b)) in skip:
            continue
        pairs.append((a, b))
    # FCL bounding boxes cull the non-overlapping pairs. Measure selected gaps too.
    measure = [
        ("Upright", "Pitch"),
        ("Upright", "Shell"),
        ("Upright", "Camera"),
        ("Tilt", "Pitch"),
        ("Tilt", "Camera"),
        ("Tilt", "LeftRod"),
        ("Base", "LeftRod"),
        ("LeftCase", "Tilt"),
        ("LeftDriveArm", "LeftRod"),
        ("Pitch", "Shell"),
        ("Pitch", "Camera"),
        ("LeftDrive", "Upright"),
        ("LeftRod", "Upright"),
        ("Torso", "LeftDrive"),
    ]
    count = 0
    yaw, pitch, roll = (
        list(range(-60, 61, 10)),
        list(range(-15, 41, 5)),
        list(range(-15, 16, 5)),
    )
    if extra is not None:
        for samples, endpoints in zip((yaw, pitch, roll), extra, strict=True):
            samples.extend(endpoints)
    for p, r in product(pitch, roll):
        for y in yaw:
            q = y, p, r
            now = {k: placement(v) for k, v in frames(*q).items()}
            for k, obj in meshes.items():
                if y == -60 or groups[k] == "Camera":
                    transform(obj, now[groups[k]])
            for a, b in pairs:
                if y != -60 and "Camera" not in (groups[a], groups[b]):
                    continue
                if fcl.collide(
                    meshes[a], meshes[b], fcl.CollisionRequest(), fcl.CollisionResult()
                ):
                    raise ValueError(f"Contact {a} / {b} at {q}")
            for a, b in measure:
                if y != -60 and "Camera" not in (groups[a], groups[b]):
                    continue
                if (
                    "Tilt" in (groups[a], groups[b])
                    and "Camera" in (groups[a], groups[b])
                    and (p, r) != (-15, -15)
                ):
                    continue
                if (
                    "Pitch" in (groups[a], groups[b])
                    and {groups[a], groups[b]} & {"Tilt", "Camera"}
                    and p != -15
                ):
                    continue
                gap = fcl.distance(meshes[a], meshes[b])
                minima[a, b] = min(minima.get((a, b), (1e6, q)), (gap, q))
            count += 1
    print(count, "configurations")
    for pair, (gap, q) in minima.items():
        print(*pair, f"{gap:.3f} mm at {q}")
    return minima


def sockets(
    items,
    solve=solve,
    frames=frames,
    pivot=PIVOT,
    shaft=SHAFT,
    rod_length=ROD,
    *,
    extra=None,
    spins=(-5, 0, 5),
):
    """Check spin and stud error at the two pins, spacers, saddle and locknuts."""

    def subset(group, parts):
        return mesh([i.shape for i in items if i.group == group and i.part in parts])

    top = subset(
        "Tilt",
        {
            "R4-Reaction",
            "R5-Reaction",
            "Neck-Spacer",
            "SHCS-M3x16",
        },
    )
    obstacle = subset(
        "Base",
        {
            "Neck-Saddle",
            "R6-Bridge",
            "R6-Post",
            "R6-Saddle",
            "R5-Bridge",
            "R5-Post",
            "R4-Bridge",
            "R4-Post",
            "SHCS-M3x8",
            "DM-J3507-2EC (48 V)",
        },
    )
    arms = {
        s: subset(
            s + "Drive",
            {"Neck-Crank", "R5-Crank", "SHCS-M3x12"},
        )
        for s in SIDES
    }
    rods = {
        (s, upper): mesh(
            [
                i.shape
                for i in items
                if i.group == s + "Rod"
                and (i.shape.CenterOfGravity.z > rod_length / 2) == upper
                and not i.part.startswith("Stud-")
            ]
        )
        for s in SIDES
        for upper in (True, False)
    }
    minima = {}
    pitch, roll = list(range(-15, 41, 5)), list(range(-15, 16, 5))
    if extra is not None:
        pitch.extend(extra[0])
        roll.extend(extra[1])
    for p, r, error in product(pitch, roll, (-0.125, 0, 0.125)):
        sol = solve(p, r, rod_length + error)
        transform(top, placement(frames(0, p, r)["Tilt"]))
        for index, side in enumerate(SIDES):
            transform(
                arms[side], P(V(*(pivot + shaft[index])), R(Y, -sol.angles[index]))
            )
            z = V(*(sol.lugs[index] - sol.tips[index])).normalize()
            x = Y.cross(z).normalize()
            root = P(V(*(sol.tips[index] + pivot)), R(x, z.cross(x), z, "ZXY"))
            for spin, upper in product(spins, (True, False)):
                rod = rods[side, upper]
                transform(rod, root * P(V(0, 0, error if upper else 0), R(Z, spin)))
                for label, other in (
                    ("fixed", obstacle),
                    ("end", top if upper else arms[side]),
                ):
                    gap = fcl.distance(rod, other)
                    key = label, upper, abs(spin)
                    minima[key] = min(
                        minima.get(key, (1e6, ())), (gap, (p, r, error, spin, side))
                    )
    for key, v in minima.items():
        print(key, v)
    assert min(v[0] for v in minima.values()) > 0
    return minima


if __name__ == "__main__":
    items = build()
    seats(items)
    neutral(items)
    service(items)
    sweep(items)
    sockets(items)
