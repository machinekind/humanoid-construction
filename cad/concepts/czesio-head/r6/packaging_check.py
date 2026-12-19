"""Check the recessed drive stage against the installed controller module and chest."""

from itertools import product

import fcl
import numpy as np

import face
import layout as g

# isort: split
import fit
from clearance import mesh, penetration, transform
from model import App, R, Y, box, loads, moved, placement, pose


def envelope(shape):
    b = shape.BoundBox
    return box(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def obstacles():
    """Work at the rail plane. Bound every component on each PCB conservatively."""
    controllers = App.openDocument(str(loads.CAD / "assemblies/Controllers.FCStd"))
    chest = App.openDocument(str(loads.CAD / "assemblies/czesio/Chest.FCStd"))
    parts = {}
    try:
        for o in controllers.Controllers.Group:
            if o.TypeId != "App::Link":
                continue
            if o.Name == "RBE":
                parts["RBE"] = envelope(moved(o.LinkedObject.Shape, o.Placement))
            elif o.Name == "Pi":
                parts[o.Name] = envelope(o.Shape)
            else:
                parts[o.Name] = o.Shape.copy()
        for o in chest.Objects:
            if o.TypeId != "App::Link":
                continue
            location = o.getParentGeoFeatureGroup().getGlobalPlacement()
            solid = moved(o.Shape, pose(z=-237.17586101649) * location)
            if solid.BoundBox.ZMax > -40:
                parts["Chest/" + o.Name] = solid
    finally:
        App.closeDocument(chest.Name)
        App.closeDocument(controllers.Name)
    return parts


def drop(case, targets):
    """First engagement of a bare R5 motor on a pure downward move."""
    original = moved(case, pose(*-g.SHIFT))
    delta = pose(z=g.SHIFT[2])
    for name in ("Tray", "Fastener005", "Chest/Component009"):
        obstacle = targets[name]
        gap = original.distToShape(obstacle)[0]
        trial = moved(original, delta)
        clash = penetration(trial, obstacle)
        assert clash > 0.001
        print(
            "R5",
            name,
            "initial gap",
            round(gap, 3),
            "mm, interference at full drop",
            round(clash, 2),
            "mm^3",
        )
    lo, hi = 0.0, -g.SHIFT[2]
    screw = targets["Fastener005"]
    for _ in range(17):
        mid = (lo + hi) / 2
        if moved(original, pose(z=-mid)).distToShape(screw)[0] < 1e-6:
            hi = mid
        else:
            lo = mid
    print(
        "R5 first screw contact after",
        round(hi, 3),
        "mm, case bottom",
        round(original.BoundBox.ZMin - hi, 3),
    )


def exact(items, targets):
    installed = fit.world(items, (0, 0, 0), g.frames)
    drop(installed["LeftCase"], targets)
    for name, part in installed.items():
        if part.BoundBox.ZMin > 8.01:
            continue
        for key, other in targets.items():
            if (name, key) in {
                (f"Link{i}", "Chest/Component009" if i < 2 else "Chest/Component001")
                for i in (0, 1, 4, 5)
            }:
                # Threaded rail engagements at the four R3 holes.
                assert (
                    abs(abs(part.Placement.Base.x) - 62.5) < 1e-6
                    and abs(abs(part.Placement.Base.y) - 20) < 1e-6
                )
                continue
            if part.BoundBox.intersect(other.BoundBox):
                assert penetration(part, other) < 0.001, (name, key)
    for name in ("Bridge", "LeftCase", "RightCase", "LeftSaddle", "RightSaddle"):
        part = installed[name]
        print(name, "bottom", round(part.optimalBoundingBox(False).ZMin, 3), "mm")
        for group in ("Tray", "Fastener", "RBE", "Pi", "Chest/Component00"):
            gap, key = min(
                (part.distToShape(b)[0], k)
                for k, b in targets.items()
                if k.startswith(group)
            )
            print("  ", key, round(gap, 3))
            if group in ("Tray", "Fastener", "Pi", "RBE"):
                assert gap >= 1.0, (name, key, gap)
    # Lift the assembled mechanism straight out after undoing the rail screws.
    # A full-height prism over each submerged part bounds its complete path.
    for i in items:
        part = installed[i.name]
        if part.BoundBox.ZMin >= 0 or i.part == "SHCS-M4x10":
            continue
        submerged = part.common(box(-100, 100, -90, 90, -40, 0.001))
        if not submerged.Solids:
            continue
        b = submerged.optimalBoundingBox(False)
        prism = box(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, 40)
        for k, shape in targets.items():
            if prism.BoundBox.intersect(shape.BoundBox):
                assert penetration(prism, shape) < 0.001, (i.name, "lift", k)


def sweep(items, targets):
    """The crank and the rod depend on pitch and roll alone."""
    fixed = {
        key: mesh([value])
        for key, value in targets.items()
        if key in ("Tray", "Pi", "RBE")
    }
    fixed["hardware"] = mesh(
        [
            value
            for key, value in targets.items()
            if key.startswith(("Fastener", "Insulator"))
        ]
    )
    fixed["frame"] = mesh(
        [value for key, value in targets.items() if key.startswith("Chest/")]
    )
    moving = {
        i.name: (mesh([i.shape]), i.group)
        for i in items
        if i.group.endswith(("Drive", "Rod"))
    }
    best = {}
    low = {}
    pitch = np.arange(-15.0, 40.1, 1)
    roll = np.arange(-15.0, 15.1, 1)
    for p, r in product(pitch, roll):
        now = {
            key: placement(t)
            for key, t in g.frames(0, p, r).items()
            if key.endswith(("Drive", "Rod"))
        }
        for name, (obj, group) in moving.items():
            transform(obj, now[group])
            for key, other in fixed.items():
                gap = fcl.distance(obj, other)
                assert gap > 0, (name, key, p, r)
                best[key] = min(best.get(key, (1e5,)), (gap, name, p, r))
        for side in g.motion.SIDES:
            name = side + "LowerSocket"
            shape = next(i.shape for i in items if i.name == name)
            height = moved(shape, now[side + "Rod"]).BoundBox.ZMin
            low[side] = min(low.get(side, (1e5,)), (height, p, r))
    print(len(pitch) * len(roll), "tilts")
    for key, (gap, name, p, r) in best.items():
        part = fit.world([i for i in items if i.name == name], (0, p, r), g.frames)[
            name
        ]
        names = {"hardware": ("Fastener", "Insulator"), "frame": ("Chest/",)}.get(
            key, (key,)
        )
        dist, k = min(
            (part.distToShape(b)[0], k)
            for k, b in targets.items()
            if k.startswith(names)
        )
        print(key, k, name, p, r, "mesh", round(gap, 3), "solid", round(dist, 3))
        assert dist > 3 and abs(dist - gap) < 0.15
    for side, (_, p, r) in low.items():
        socket = fit.world(
            [i for i in items if i.name == side + "LowerSocket"], (0, p, r), g.frames
        )[side + "LowerSocket"]
        print(
            side,
            "socket bottom",
            round(socket.optimalBoundingBox(False).ZMin, 3),
            "mm",
            p,
            r,
        )


def bolt_corners(items, board):
    """Thread adjustment on the nearest point to the board, including nominal overtravel."""
    shapes = {i.name: i.shape for i in items}
    for p, r in [(-15.0, 15.0), (-16.9, 16.0), (-17.03, 16.10)]:
        for index, name in enumerate(("Link138", "Link148")):
            roll = r if index else -r
            gaps = []
            for error in (-0.125, 0, 0.125):
                sol = g.solve(p, roll, g.ROD + error)
                drive = pose(*(g.PIVOT + g.SHAFT[index]), R(Y, -sol.angles[index]))
                screw = moved(shapes[name], drive)
                gaps.append((screw.distToShape(board)[0], error))
            gap, error = min(gaps)
            print(name, p, roll, "length error", error, "RBE gap", round(gap, 3), "mm")
            assert gap > 0


if __name__ == "__main__":
    parts = face.build()
    fixed = obstacles()
    exact(parts, fixed)
    bolt_corners(parts, fixed["RBE"])
    sweep(parts, fixed)
