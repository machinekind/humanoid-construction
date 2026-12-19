"""Cable clearance and curvature for one free-length rear service loop."""

import itertools

import numpy as np

import geometry as g

PORT = np.array([-28.89, 18.38, 52.81 - g.BAR_DROP])
BOOT = 35.0
COURSE = np.mgrid[-60:61:10, -15:41:5, -15:16:5].reshape(3, -1).T
A = g.frames(*COURSE.T)["Camera"][0]
EXIT = g.PIVOT + A @ PORT
DIRECTION = -A[:, :, 0]
START = EXIT + BOOT * DIRECTION


def paths(
    length,
    end=(-100.0, 0.0, 0.0),
    arrival=(1.0, 0.0, 0.0),
    ratio=1.0,
    *,
    start=START,
    direction=DIRECTION,
):
    # Solve one cubic Bezier per pose with tangent directions fixed by the
    # plug and a proposed guide. Use the same length for every pose.
    end = np.array(end)
    chord = np.linalg.norm(start - end, axis=-1)
    if chord.max() >= length:
        raise ValueError(f"{length} mm is shorter than the {chord.max():.1f} mm chord")

    def curve(h, u):
        h = h[:, None]
        points = [
            start,
            start + direction * h,
            end - h * ratio * np.array(arrival),
            np.broadcast_to(end, start.shape),
        ]

        def sample(v):
            return sum(
                p[:, None, :] * t[None, :, None] for p, t in zip(points, v, strict=True)
            )

        a = 1 - u
        return sample([a**3, 3 * a * a * u, 3 * a * u * u, u**3])

    lo = np.zeros(len(start))
    hi = lo + length * 2
    for _ in range(22):
        mid = (lo + hi) / 2
        points = curve(mid, np.linspace(0, 1, 65))
        shorter = np.linalg.norm(np.diff(points, axis=1), axis=2).sum(1) < length
        lo = np.where(shorter, mid, lo)
        hi = np.where(shorter, hi, mid)
    path = curve(mid, np.linspace(0, 1, 193))
    speed = np.gradient(path, axis=1, edge_order=2)
    cross = np.cross(speed, np.gradient(speed, axis=1, edge_order=2))
    radius = np.linalg.norm(speed, axis=2) ** 3 / np.maximum(
        np.linalg.norm(cross, axis=2), 1e-10
    )
    actual = np.linalg.norm(np.diff(path, axis=1), axis=2).sum(1)
    assert abs(actual - length).max() < 0.2
    return path, radius.min(1), chord


def collisions(
    path,
    *,
    items=None,
    frames=g.frames,
    exits=EXIT,
    directions=DIRECTION,
    obstacles=None,
):
    import fcl
    import fit

    import design

    if items is None:
        items = design.build()
    groups = {
        k: fit.mesh([i.shape for i in items if i.group == k]) for k in frames(0, 0, 0)
    }
    # Two rear torso bounds from the assembly sweep.
    groups["Rear"] = fit.mesh(
        [
            design.box(-103.5, -65.5, -60, 60, -39.5, -20.5),
            design.box(-96, -13, -65, -18, -85.5, -45.5),
        ]
    )

    if obstacles:
        groups["Chest"] = fit.mesh(obstacles)

    def primitive(kind, start, end, radius):
        axis = end - start
        vector = design.V(*axis)
        rotation = design.R(fit.Z, vector)
        obj = fcl.CollisionObject(kind(radius, vector.Length))
        fit.transform(obj, fit.P(design.V(*((start + end) / 2)), rotation))
        return obj

    contacts = {}
    for q, start, normal, points in zip(COURSE, exits, directions, path, strict=True):
        t = frames(*q)
        for group, obj in groups.items():
            if group not in ("Rear", "Chest"):
                fit.transform(obj, design.old.placement(t[group]))
        # Exclude 1 mm at the intended socket mating interface.
        barrel = primitive(fcl.Cylinder, start + normal, points[0], 8)
        line = points[::4]
        segments = [
            primitive(fcl.Capsule, a, b, 3.5) for a, b in itertools.pairwise(line)
        ]
        for label, objects in [("boot", [barrel]), ("loop", segments)]:
            for group, obj in groups.items():
                if any(
                    fcl.collide(s, obj, fcl.CollisionRequest(), fcl.CollisionResult())
                    for s in objects
                ):
                    contacts.setdefault((label, group), []).append(q.tolist())
    print(len(path), "poses, contacts by cable feature, obstacle, count and example")
    for key, cases in contacts.items():
        print(key, len(cases), cases[0])
    return contacts


if __name__ == "__main__":
    for length in (260, 300, 340):
        path, radius, chord = paths(length, ratio=0.85)
        print(
            length,
            "mm loop, chord range",
            chord.min(),
            chord.max(),
            "minimum radius",
            radius.min(),
            "at",
            COURSE[radius.argmin()],
        )
    print("centreline bounds", path.min((0, 1)), path.max((0, 1)))
    if collisions(path):
        raise RuntimeError("The proposed 340 mm service loop touches the head")
