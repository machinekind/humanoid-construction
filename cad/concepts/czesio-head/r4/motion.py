"""Czesio R4 bench geometry in mm and degrees. X forward, Y left, Z up."""

from dataclasses import dataclass
from itertools import product

import numpy as np

# The lower motors share pitch and roll. Yaw follows both and is local to the head.
LIMITS = ((-60, 60), (-15, 40), (-15, 15))
SIDES = ("Left", "Right")
PIVOT = np.array([10.0, 0.0, 109.5])
SHAFT = np.array([[-63.0, 43.0, -66.0], [-63.0, -43.0, -66.0]])
MOTOR = SHAFT.copy()
MOTOR[:, 1] = [46.0, -46.0]
LUG = np.array([[-40.0, 47.5, -23.0], [-40.0, -47.5, -23.0]])
CRANK, ROD = 38.0, 53.0


def rotation(a, axis):
    """Right-handed active rotation, with arbitrary leading batch dimensions."""
    a = np.radians(a)
    out = np.broadcast_to(np.eye(3), a.shape + (3, 3)).copy()
    i, j = (axis + 1) % 3, (axis + 2) % 3
    out[..., i, i] = out[..., j, j] = np.cos(a)
    out[..., i, j] = -np.sin(a)
    out[..., j, i] = np.sin(a)
    return out


@dataclass
class Solution:
    angles: np.ndarray
    tips: np.ndarray
    lugs: np.ndarray
    jacobian: np.ndarray
    force_per_nm: np.ndarray
    misalignment: np.ndarray


def solve(pitch, roll, length=ROD, *, lugs_at_zero=LUG, motor=MOTOR, radius=CRANK):
    """Close each sphere against its crank circle on the tips-forward branch."""
    ry, rx = rotation(pitch, 1), rotation(roll, 0)
    tilt = ry @ rx
    lugs = lugs_at_zero @ tilt.swapaxes(-1, -2)
    x, y, z = np.moveaxis(lugs - motor, -1, 0)
    ratio = (x * x + y * y + z * z + radius**2 - length**2) / (
        2 * radius * np.hypot(x, z)
    )
    if not np.all(abs(ratio) < 1):
        raise ValueError("Unreachable rod or crank toggle")
    a = np.arctan2(z, x) - np.arccos(ratio)
    tips = motor + radius * np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], axis=-1)
    rod = lugs - tips
    arm = radius * (rod[..., 2] * np.cos(a) - rod[..., 0] * np.sin(a))
    if np.any(arm <= 0):
        raise ValueError("Crank left its forward branch")
    # The upper pins lie below the cross, so both the X and Z offsets matter.
    dp = np.cross([0, 1, 0], lugs)
    dr = np.cross(ry[..., None, :, 0], lugs)
    jacobian = np.stack([(rod * d).sum(axis=-1) / arm for d in (dp, dr)], axis=-1)
    # Choose the socket's free clocking by projecting base Y normal to the rod.
    transverse = np.cross(rod, np.cross([0, 1, 0], rod))
    transverse /= np.linalg.norm(transverse, axis=-1, keepdims=True)
    alignment = (transverse * tilt[..., None, :, 1]).sum(axis=-1)
    return Solution(
        np.degrees(a),
        tips,
        lugs,
        jacobian,
        1000 * length / arm,
        np.degrees(np.arccos(np.clip(alignment, -1, 1))),
    )


def frames(yaw, pitch, roll, *, solve=solve, pivot=PIVOT, shaft=SHAFT, rod=ROD):
    """World rotations and translations of the eight independent rigid groups."""
    ry = rotation(pitch, 1)
    tilt = ry @ rotation(roll, 0)
    sol = solve(pitch, roll)
    result = {
        "Base": (np.eye(3), np.zeros(3)),
        "Pitch": (ry, pivot),
        "Tilt": (tilt, pivot),
        "Camera": (tilt @ rotation(yaw, 2), pivot),
    }
    for i, side in enumerate(SIDES):
        result[side + "Drive"] = (rotation(-sol.angles[..., i], 1), pivot + shaft[i])
        z = (sol.lugs[..., i, :] - sol.tips[..., i, :]) / rod
        x = np.cross([0, 1, 0], z)
        x /= np.linalg.norm(x, axis=-1, keepdims=True)
        result[side + "Rod"] = (
            np.stack([x, np.cross(z, x), z], axis=-1),
            pivot + sol.tips[..., i, :],
        )
    return result


def forward(angles, solve=solve):
    """Recover the tilt in the tested command box from calibrated crank angles."""
    target = np.asarray(angles, dtype=float)
    q = np.zeros_like(target)
    for _ in range(16):
        s = solve(q[..., 0], q[..., 1])
        residual = target - s.angles
        if abs(residual).max() < 1e-8:
            return q
        step = np.linalg.solve(s.jacobian, residual[..., None])[..., 0]
        q = np.clip(q + step, *np.array(LIMITS[1:]).T)
    raise ValueError("No matching pose in the command box")


def check(solve=solve, rod=ROD):
    p, r = np.mgrid[-15:40.01:0.25, -15:15.01:0.25]
    s = solve(p, r)
    np.testing.assert_allclose(
        forward(s.angles, solve), np.stack([p, r], axis=-1), atol=1e-7
    )
    for i, (dp, dr) in enumerate([(1e-4, 0), (0, 1e-4)]):
        numeric = (solve(p + dp, r + dr).angles - solve(p - dp, r - dr).angles) / 2e-4
        np.testing.assert_allclose(s.jacobian[..., i], numeric, atol=2e-9)
    drift = condition = tilt = force = 0.0
    for error in product((-0.125, 0.125), repeat=2):
        lengths = rod + np.array(error)
        e = solve(p, r, lengths)
        np.testing.assert_allclose(
            np.linalg.norm(e.lugs - e.tips, axis=-1) - lengths, 0, atol=1e-9
        )
        drift = max(drift, abs(e.angles - s.angles).max())
        condition = max(condition, np.linalg.cond(e.jacobian).max())
        tilt = max(tilt, e.misalignment.max())
        force = max(force, e.force_per_nm.max())
    print(
        f"{p.size} poses, cranks {s.angles.min():.2f} to {s.angles.max():.2f} deg, "
        f"neutral {solve(0, 0).angles}, speed {(abs(s.jacobian) @ [60, 45]).max() / 6:.2f} rpm"
    )
    print(
        f"With length errors: {condition=:.3f}, {drift=:.3f} deg, {tilt=:.3f} deg, {force=:.2f} N/Nm"
    )
    assert condition < 4 and tilt < 27 and drift < 0.6


if __name__ == "__main__":
    check()
