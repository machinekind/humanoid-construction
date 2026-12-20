"""Check the complete upper mechanism, staged assembly and extended travel."""

import sys
from itertools import product

import fcl
import numpy as np

import face
import layout as g

# isort: split
import fit
from model import moved, placement, pose

EXTRA = ((-65.8, 65.8), (-16.9, 41.0), (-16.0, 16.0))


def service(items):
    before_ring = {i.name for i in items if i.group != "Base"}
    later = {"Chin", "Link159", "Link160"}
    stages = {
        "LeftPostStop": before_ring,
        "RightPostStop": before_ring,
        "YawStop": {"Oak", "Crown", *later},
        "RollPlusPin": later,
        "Stop111": {"Gimbal"},
        "Stop114": {"Gimbal"},
    }
    for i in items:
        if i.part == "SHCS-M4x10":
            stages[i.name] = {
                j.name for j in items if j.group in ("Pitch", "Tilt", "Camera")
            }
        if i.name.startswith("Leg") or (
            i.group.endswith("Drive") and i.part.startswith("SHCS-")
        ):
            stages[i.name] = {"Bridge"}
    fit.service(items, g.frames, g.PIVOT, stages, deferred=later)
    # Approach the bar from the front with a 0.3 mm vertical gap, before the two screws.
    d = fit.world(items, (0, 0, 0), g.frames)
    jaw = fit.mesh([d["Chin"]])
    fixed = fit.mesh([s for n, s in d.items() if n not in later])
    for step in np.arange(0, 100.1, 1):
        fit.transform(jaw, pose(step, 0, -0.3))
        assert not fcl.collide(
            jaw, fixed, fcl.CollisionRequest(), fcl.CollisionResult()
        ), step
    print("Front insertion of the chin at neutral")


def jaw_clearance(items):
    """Check the new cover against the posts and the complete shoulder pins."""
    chin = next(i.shape for i in items if i.name == "Chin")
    jaw = fit.mesh([chin])
    targets = {
        "Base": ["LeftPost", "RightPost", "LeftPostStop", "RightPostStop"],
        "Pitch": ["PitchPlusPin", "PitchMinusPin", "Gimbal"],
    }
    for group, names in targets.items():
        shapes = {i.name: i.shape for i in items if i.name in names}
        body = fit.mesh(list(shapes.values()))
        for extra in (False, True):

            def samples(index, step, extra=extra):
                lo, hi = g.motion.LIMITS[index]
                return [*range(lo, hi + 1, step), *(EXTRA[index] if extra else ())]

            best = (np.inf,)
            # World pitch cancels between the moving jaw and the pitch group.
            for p, r in product(
                samples(1, 5) if group == "Base" else [0], samples(2, 3)
            ):
                origin = placement(g.frames(0, p, r)[group])
                for y in samples(0, 3):
                    relative = origin.inverse() * placement(g.frames(y, p, r)["Camera"])
                    fit.transform(jaw, relative)
                    gap = fcl.distance(body, jaw)
                    assert gap > 0, (group, y, p, r)
                    if gap < best[0]:
                        best = (gap, (y, p, r), relative)
            gap, angles, close = best
            shell = moved(chin, close)
            exact, name = min(
                (s.distToShape(shell)[0], key) for key, s in shapes.items()
            )
            print(
                "Chin",
                name,
                "extended" if extra else "working",
                angles,
                "mesh",
                round(gap, 3),
                "solid",
                round(exact, 3),
            )
            assert exact > 0 and abs(exact - gap) < 0.15


def optics(items):
    """Bound the jaw against the lower stereo ray using the R3 glass mask as pupil."""
    obj = {i.name: i.shape for i in items}
    foot = obj["Oak"].Placement.Base
    x, z = foot.x + 52.72 - 6.05, foot.z + 44.27 - 22.75
    for name in face.PANELS:
        assert obj[name].BoundBox.XMax < x
    jaw = obj["Chin"].optimalBoundingBox(False)
    gap = z - jaw.ZMax - (jaw.XMax - x) * np.tan(np.radians(79.5 / 2))
    print("Vertical ray to jaw bounding box", round(gap, 3), "mm")
    assert gap > 0


def run(tasks):
    items = face.build()
    for task in tasks:
        if task == "neutral":
            fit.seats(items, g.frames, g.PIVOT, g.ROD)
            fit.neutral(items, g.frames)
        elif task == "optics":
            optics(items)
        elif task == "service":
            service(items)
        elif task == "sweep":
            fit.sweep(items, g.frames, EXTRA)
        elif task == "jaw":
            jaw_clearance(items)
        elif task == "sockets":
            fit.sockets(
                items, g.solve, g.frames, g.PIVOT, g.SHAFT, g.ROD, extra=EXTRA[1:]
            )
        else:
            raise ValueError(task)


if __name__ == "__main__":
    run(sys.argv[1:] or ["neutral", "optics", "service", "sweep", "jaw", "sockets"])
