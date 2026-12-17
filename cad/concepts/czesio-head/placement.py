"""Initialise the forward-pointing crank branch in the native FreeCAD assembly."""

import FreeCAD as App
from neck import LIMITS, PIVOT, ROD, SHAFT, solve

V = App.Vector
P = App.Placement
R = App.Rotation
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def frames(yaw, pitch, roll):
    """Rigid groups relative to the chest bridge. FreeCAD rotations take degrees."""
    if not all(lo <= a <= hi for (lo, hi), a in zip(LIMITS, (yaw, pitch, roll))):
        raise ValueError(f"Outside the head bench range {LIMITS}")
    sol = solve(pitch, roll)
    turning = P(V(), R(Z, yaw))
    cross = turning * P(V(*PIVOT), R(Y, pitch))
    result = {
        "Bridge": P(),
        "Deck": turning * P(V(0, 0, 23), R()),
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
