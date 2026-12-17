"""Sample motion with tessellated FreeCAD geometry and python-fcl."""

from itertools import product
from pathlib import Path

import fcl
import FreeCAD as App
import numpy as np
import Part

from geometry import CHEST_TOP, frames, model
from harness import OD, evaluate, grid
from neck import LIMITS


def triangles(shapes):
    p, f = [], []
    for s in shapes:
        vs, fs = s.tessellate(0.12)
        f.extend(np.asarray(fs) + len(p))
        p.extend(v[:] for v in vs)
    mesh = fcl.BVHModel()
    mesh.beginModel(len(f), len(p))
    mesh.addSubModel(np.array(p), np.array(f))
    mesh.endModel()
    return mesh


def check_torso(groups):
    """Measure under-bridge hardware against the installed Czesio components."""
    path = Path(__file__).resolve().parents[2] / "assemblies/czesio/Chest.FCStd"
    chest = App.openDocument(str(path))
    try:
        # Keep the working envelopes below the interface, excluding the bridge
        # itself. The bus runs here are straight in their neutral position.
        below = [
            (name, shape)
            for key in ["Bridge", "Turret", "Ethernet"]
            for name, shape, _ in groups[key]
            if shape.BoundBox.ZMin < -0.01
        ]
        for o in [
            chest.Component001,
            chest.Component009,
            chest.Component007,
            chest.Component008,
            chest.Controls,
            chest.Component015,
        ]:
            ref = o.Shape.copy()
            ref.translate(App.Vector(0, 0, -CHEST_TOP))
            gap, name = min((ref.distToShape(s)[0], n) for n, s in below)
            print(f"{o.Label} to {name}: {gap:.2f} mm")
            assert gap > 2
    finally:
        App.closeDocument(chest.Name)


def prepare():
    groups = model()
    check_torso(groups)
    for parts in groups.values():
        for label, s, _ in parts:
            if not s.isValid() or s.Volume <= 0:
                raise ValueError(f"Bad solid: {label}")
    meshes = {}

    def add(key, group, skip=(), only=None):
        shapes = [
            s
            for name, s, _ in groups[group]
            if name not in skip and (only is None or name in only)
        ]
        meshes[key] = group, triangles(shapes)

    add("shell", "Shell")
    add("camera", "Camera")
    add("face", "Cradle", ("Upper pin",))
    add("fixed", "Bridge")
    add(
        "deck",
        "Turret",
        (
            "RU42 · inner",
            "Inner shoulder",
            "72T annular pulley",
            "Left · bus path",
            "Right · bus path",
            "Left · register",
            "Right · register",
        ),
    )
    add("power", "Turret", only=["Left · bus path", "Right · bus path"])
    add("cross", "Gimbal")
    add("block", "Gimbal", only=["Cross block"])
    add("spine", "Cradle", ("Roll shaft", "Upper pin"))
    add("plug", "Camera", ("Cable to clip",))
    add("clip", "Bridge", ("Rear strain relief",))
    add("tail", "Ethernet")
    add("rear", "Cradle", ("Strain relief",))
    for side in ["Left", "Right"]:
        add(side + "Crank", side + "Crank", ("Lower pin",))
        add(side + "Rod", side + "Rod")
    # Conservative boxes around the four lifting eyes, washers and nuts.
    eyes = [
        Part.makeBox(27, 13, 37, App.Vector(x, y, 0))
        for x, y in product([-38.8, 11.8], [-119, 106])
    ]
    meshes["eyes"] = "Bridge", triangles(eyes)
    return meshes


def posed(meshes, q):
    f = frames(q)
    return {
        key: fcl.CollisionObject(mesh, fcl.Transform(*f[g]))
        for key, (g, mesh) in meshes.items()
    }


def check():
    meshes = prepare()
    results = {}

    def record(a, b, d):
        if (a, b) not in results or d < results[a, b][0]:
            results[a, b] = (d, np.round(q, 2))

    def compare(first, second):
        for a, b in product(first, second):
            record(a, b, fcl.distance(objects[a], objects[b]))

    moving = ["LeftCrank", "RightCrank", "LeftRod", "RightRod"]
    for p, r in product(np.linspace(*LIMITS[1], 12), np.linspace(*LIMITS[2], 7)):
        q = (0, p, r)
        objects = posed(meshes, q)
        compare(["shell", "camera", "face"], ["deck", "power", *moving])
        compare(moving, ["deck", "cross", "power"])
        compare(["spine"], ["cross"])
        compare(["block"], ["deck"])
        compare(["LeftRod"], ["LeftCrank"])
        compare(["RightRod"], ["RightCrank"])
    for q in grid():
        objects = posed(meshes, q)
        compare(["shell", "camera", "face", *moving], ["fixed", "eyes", "tail"])
        if q[1:] == (-15, -15):
            compare(["deck", "power"], ["fixed", "eyes", "tail"])
        _, _, path = evaluate(q)
        for start, end in zip(path[:-1:10], path[10::10], strict=True):
            d = end - start
            x = np.cross(d, [0, 0, 1.0])
            x = x / np.linalg.norm(x)
            z = d / np.linalg.norm(d)
            basis = np.column_stack((x, np.cross(z, x), z))
            cable = fcl.CollisionObject(
                fcl.Capsule(OD / 2, np.linalg.norm(d)),
                fcl.Transform(basis, (start + end) / 2),
            )
            for key in ["deck", "shell", "eyes", "rear", "clip", "plug", *moving]:
                record("PoE", key, fcl.distance(cable, objects[key]))
    for (a, b), (d, q) in results.items():
        print(f"{a:12} {b:12} {d:7.2f} {q}")

    assert all(d > 0.5 for d, _ in results.values())
    assert results["shell", "deck"][0] > 3
    assert results["PoE", "shell"][0] > 5
    # Positive control outside the design box. Sample contact onset, not a
    # certified stop location.
    for roll in [0, 15]:
        for pitch in range(40, 61):
            objects = posed(meshes, (0, pitch, roll))
            if fcl.distance(objects["deck"], objects["shell"]) < 1e-5:
                print(f"First sampled shell contact at pitch {pitch}, roll {roll} deg")
                break
        else:
            raise AssertionError("Recheck the shell interference example")


if __name__ == "__main__":
    check()
