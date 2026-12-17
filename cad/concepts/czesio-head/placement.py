"""Initialise the forward-pointing crank branch in the native FreeCAD assembly."""

import FreeCAD as App
import numpy as np
from neck import DECK, LIMITS, PIVOT, ROD, SHAFT, solve

V = App.Vector
P = App.Placement
R = App.Rotation
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def frames(yaw, pitch, roll, *, limits=LIMITS, rod_length=ROD):
    """Rigid groups relative to the chest bridge. FreeCAD rotations take degrees."""
    if not all(lo <= a <= hi for (lo, hi), a in zip(limits, (yaw, pitch, roll))):
        raise ValueError(f"Outside the head bench range {limits}")
    sol = solve(pitch, roll, rod_length=rod_length)
    turning = P(V(), R(Z, yaw))
    cross = turning * P(V(*PIVOT), R(Y, pitch))
    result = {
        "Bridge": P(),
        "Deck": turning * P(V(0, 0, DECK), R()),
        "Cross": cross,
        "Face": cross * P(V(), R(X, roll)),
    }
    for i, side in enumerate(("Left", "Right")):
        shaft = SHAFT[i] + PIVOT
        result[side + "Drive"] = turning * P(V(*shaft), R(Y, -sol.angles[i]))
        z = V(*(sol.lugs[i] - sol.tips[i])).normalize()
        # A rod with two spherical joints can spin. Keep the cup axes transverse.
        x = Y.cross(z).normalize()
        result[side + "Rod"] = turning * P(
            V(*(sol.tips[i] + PIVOT)), R(x, z.cross(x), z, "ZXY")
        )
    return result


def position(doc):
    """Seed each group before solving so a large pose jump cannot flip a crank."""
    q = [getattr(doc.Pose, name + "Angle").Value for name in ("Yaw", "Pitch", "Roll")]
    placements = frames(*q)
    doc.Pose.UseAngles = True
    if np.any(q):
        doc.Wiring.Visibility = False
    for name, pose in placements.items():
        doc.getObject(name).Placement = pose
    doc.recompute()
    if doc.Assembly.solve() != 0:
        raise ValueError(f"Assembly failed to close at {q}")
    doc.recompute()
    for name, expected in placements.items():
        actual = doc.getObject(name).Placement
        if name.endswith("Rod"):
            for z in (0, ROD):
                point = V(0, 0, z)
                if (actual.multVec(point) - expected.multVec(point)).Length > 1e-5:
                    raise ValueError(f"Rod end off its seat at {q}")
        elif not actual.isSame(expected, 1e-5):
            raise ValueError(f"{name} left the intended assembly branch at {q}")
