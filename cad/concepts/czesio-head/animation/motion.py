"""Sample the three camera moves and the FreeCAD linkage in millimetres."""

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

HEAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HEAD))

from loads import CAD, App
from neck import LIMITS, ROD, solve
from placement import frames

FPS = 24
NEUTRAL = (0, 0, 0)
# The camera tuples give azimuth, elevation, horizontal field width,
# target X, target Z and focal length. Azimuth zero looks straight at Czesio.
SHOTS = [
    (
        "01-Silhouette",
        "Portrait",
        192,
        [
            (0, (17, 1, 0)),
            (33, (17, 1, 0)),
            (74, (-13, 4, -3)),
            (98, (-13, 4, -3)),
            (138, (6, -2, 0)),
            (161, (12, 1, -6)),
            (184, (12, 0, 0)),
        ],
        (-34, 5, 2700, -6, 647, 63),
        (12, 2, 394, 5, 1176, 80),
    ),
    (
        "02-Motion",
        "Yaw",
        120,
        [
            (0, NEUTRAL),
            (5, NEUTRAL),
            (32, (60, 0, 0)),
            (86, (-60, 0, 0)),
            (113, NEUTRAL),
        ],
        (0, 6, 495, 1, 1159, 80),
        (0, 6, 460, 1, 1159, 80),
    ),
    (
        "02-Motion",
        "Pitch",
        96,
        [
            (0, NEUTRAL),
            (5, NEUTRAL),
            (23, (0, -15, 0)),
            (63, (0, 40, 0)),
            (90, NEUTRAL),
        ],
        (-57, 4, 491, 0, 1169, 87),
        (-76, 4, 497, 0, 1169, 87),
    ),
    (
        "02-Motion",
        "Roll",
        84,
        [
            (0, NEUTRAL),
            (5, NEUTRAL),
            (24, (0, 0, 15)),
            (55, (0, 0, -15)),
            (76, NEUTRAL),
        ],
        (0, 3, 478, 0, 1167, 85),
        (0, 3, 478, 0, 1167, 85),
    ),
    (
        "02-Motion",
        "Combined",
        84,
        [(0, NEUTRAL), (25, (25, 16, 10)), (57, (-24, -6, -9)), (79, NEUTRAL)],
        (-12, 10, 515, 0, 1162, 72),
        (-34, 5, 490, 0, 1162, 72),
    ),
    (
        "03-Mechanism",
        "Turntable",
        96,
        [(0, NEUTRAL), (23, (-32, 0, 0)), (67, (42, 0, 0)), (91, NEUTRAL)],
        (-34, 1, 268, -15, 1123, 95),
        (-17, 1, 230, -15, 1114, 95),
    ),
    (
        "03-Mechanism",
        "Parallel cranks",
        96,
        [(0, NEUTRAL), (18, (0, -12, 0)), (54, (0, 36, 0)), (88, NEUTRAL)],
        (-100, 4, 229, -29, 1146, 105),
        (-79, 3, 213, -29, 1146, 105),
    ),
    (
        "03-Mechanism",
        "Differential cranks",
        96,
        [(0, NEUTRAL), (24, (0, 0, -15)), (62, (0, 0, 15)), (85, NEUTRAL)],
        (180, 5, 317, -46, 1150, 93),
        (180, 5, 317, -46, 1150, 93),
    ),
]


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))


def angles(keys, i):
    for (a, q), (b, r) in itertools.pairwise(keys):
        if i <= b:
            u = ease((i - a) / (b - a))
            return [(1 - u) * x + u * y for x, y in zip(q, r)]
    return list(keys[-1][1])


def camera(name, t, a, b):
    u = ease(t)
    pose = [(1 - u) * x + u * y for x, y in zip(a, b)]
    if name == "Portrait":
        # Hold the full figure, then keep the crown near the top of the frame
        # through a continuous dolly from the feet to the optical axis.
        s = ease((t - 0.32) / 0.62)
        span = a[2] * (b[2] / a[2]) ** s
        pose[2] = span
        pose[4] = a[4] + (b[4] - a[4]) * (a[2] - span) / (a[2] - b[2])
    return pose


def pins(doc, side):
    crank = doc.getObject(side + "Crank")
    link = doc.getObject(side + "Link")
    stud = link.LinkedObject.Document
    lower = crank.Placement * crank.LinkedObject.Document.CrankPinFrame.Placement
    upper = (
        doc.Yoke.Placement
        * doc.Yoke.LinkedObject.Document.getObject(side + "LugFrame").Placement
    )
    return (
        lower.Base,
        upper.Base,
        (link.Placement * stud.MountFrame.Placement).Base,
        (link.Placement * stud.OppositeFrame.Placement).Base,
    )


def matrix(pose):
    return [*pose.Base, *pose.Rotation.Q]


def main(path):
    head = App.openDocument(str(CAD / "supplier/Head-detail.FCStd"))
    joints = {side: pins(head, side) for side in ("Left", "Right")}
    samples = []
    error = 0.0
    cuts = {}
    shots = {}
    speeds = np.zeros(3)
    for film, name, length, keys, a, b in SHOTS:
        cuts.setdefault(film, len(samples) + 1)
        shots[name] = len(samples) + 1
        previous = None
        for i in range(length):
            q = angles(keys, i)
            pose = frames(*q)
            assert pose["Bridge"].isIdentity()
            solution = solve(*q[1:])
            if q[2] == 0:
                assert abs(solution.angles[0] - solution.angles[1]) < 1e-6
            if previous is not None:
                speeds = np.maximum(speeds, np.abs(np.subtract(q, previous)) * FPS)
            previous = q
            for side, (lower, upper, foot, tip) in joints.items():
                rod = pose[side + "Rod"]
                lo = rod.multVec(foot)
                hi = rod.multVec(tip)
                error = max(
                    error,
                    abs((hi - lo).Length - ROD),
                    (lo - pose[side + "Drive"].multVec(lower)).Length,
                    (hi - pose["Face"].multVec(upper)).Length,
                )
            samples.append(
                {
                    "angles": q,
                    "cranks": solution.angles.tolist(),
                    "camera": camera(name, i / (length - 1), a, b),
                    "groups": {k: matrix(p) for k, p in pose.items()},
                }
            )
    assert error < 1e-5, error
    assert np.all(speeds <= [90, 60, 45]), speeds
    values = np.asarray([s["angles"] for s in samples])
    np.testing.assert_allclose(np.stack((values.min(0), values.max(0)), 1), LIMITS)
    print(
        f"{len(samples)} frames, maximum joint error {error:.3g} mm, peak rates {speeds}"
    )
    print(cuts, shots)
    path.write_text(
        json.dumps(
            {
                "fps": FPS,
                "start": cuts,
                "markers": shots,
                "samples": samples,
                "pins": {s: [list(v) for v in p] for s, p in joints.items()},
            }
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
