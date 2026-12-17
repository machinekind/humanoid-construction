"""Czesio variant B. Millimetres and degrees at the API, radians internally."""

from dataclasses import dataclass

import numpy as np
from numpy import cos, sin


# Coordinates relative to the centre of the two rows on top of the torso.
PIVOT = np.array([0.0, 0.0, 125.0])
EYES = np.array([78.0, 0.0, 49.0])  # Front lip, mid-width, lens height
M12 = EYES + [-66.84, 18.382, -7.339]
BOOT = np.array([-46.0, M12[1], M12[2]])
GUIDE = np.array([-85.0, 0.0, 16.0])
LIMITS = ((-50, 50), (-15, 40), (-15, 15))
SIDE = np.array([1.0, -1.0])  # Left, right
CRANK, ROD = 40.0, 51.0
MOTOR = np.array([[-5.0, 28.0, -51.0], [-5.0, -28.0, -51.0]])
LUG = np.array([[-35.0, 30.0, 0.0], [-35.0, -30.0, 0.0]])


def rotation(yaw, pitch, roll):
    y, p, r = np.radians([yaw, pitch, roll])
    return (
        np.array([[cos(y), -sin(y), 0], [sin(y), cos(y), 0], [0, 0, 1]])
        @ np.array([[cos(p), 0, sin(p)], [0, 1, 0], [-sin(p), 0, cos(p)]])
        @ np.array([[1, 0, 0], [0, cos(r), -sin(r)], [0, sin(r), cos(r)]])
    )


@dataclass
class Solution:
    angles: np.ndarray  # Degrees relative to rear horizontal, positive tip up
    jacobian: np.ndarray
    tips: np.ndarray
    lugs: np.ndarray
    force_per_nm: np.ndarray
    misalignment: np.ndarray


def solve(pitch, roll):
    """Solve both rear cranks on the neutral branch, including the lateral offset."""
    p, r = np.broadcast_arrays(
        np.radians(pitch)[..., None], np.radians(roll)[..., None]
    )
    lx, ly, _ = LUG.T
    ax = lx * cos(p) + ly * sin(r) * sin(p)
    ay = ly * cos(r) + 0 * p
    az = -lx * sin(p) + ly * sin(r) * cos(p)
    lugs = np.stack((ax, ay, az), axis=-1)
    x, y, z = np.moveaxis(lugs - MOTOR, -1, 0)
    ratio = (x * x + y * y + z * z + CRANK**2 - ROD**2) / (2 * CRANK * np.hypot(x, z))
    if not np.all(np.abs(ratio) < 1):
        raise ValueError("Unreachable pose or crank toggle")
    a = np.arctan2(z, -x) - np.arccos(ratio)
    tips = MOTOR + CRANK * np.stack((-cos(a), np.zeros_like(a), sin(a)), axis=-1)
    dx, dy, dz = np.moveaxis(lugs - tips, -1, 0)

    # Differentiate |A-D|^2 = L^2. The denominator is (A-D) dot dD/da.
    lever = CRANK * (dx * sin(a) + dz * cos(a))
    lateral = dx * sin(p) * sin(r) + dy * cos(r) + dz * cos(p) * sin(r)
    jp = (dx * az - dz * ax) / lever
    jr = ly * (dx * cos(r) * sin(p) - dy * sin(r) + dz * cos(p) * cos(r)) / lever
    return Solution(
        np.degrees(a),
        np.stack((jp, jr), axis=-1),
        tips,
        lugs,
        1000 * ROD / lever,
        np.degrees(np.arcsin(lateral / ROD)),
    )


def sweep(pmin, pmax, roll_limit):
    pitch, roll = np.mgrid[
        pmin : pmax + 0.01 : 0.25, -roll_limit : roll_limit + 0.01 : 0.25
    ]
    s = solve(pitch, roll)
    np.testing.assert_allclose(
        np.linalg.norm(s.lugs - s.tips, axis=-1), ROD, atol=1e-10, rtol=0
    )
    j = s.jacobian
    if np.min(np.abs(np.linalg.det(j))) < 1e-5:
        raise ValueError("Singular pitch/roll linkage")
    print(f"{pitch.size} poses, pitch {pmin}..{pmax}, roll ±{roll_limit} deg")
    print(
        f"  crank {s.angles.min():.3f}..{s.angles.max():.3f} deg, "
        f"max cond {np.linalg.cond(j).max():.3f}, lowest tip {s.tips[..., 2].min():.2f} mm"
    )
    print(
        f"  peak upper tilt {abs(s.misalignment).max():.2f} deg, "
        f"lower {np.degrees(np.arcsin(abs(s.lugs[..., 1] - s.tips[..., 1]).max() / ROD)):.2f} deg, "
        f"axial {abs(s.force_per_nm).max():.2f} N/Nm"
    )

    # Bench sizing case in SI. Head COM relative to pivot, no torso acceleration.
    mass, x, z = 1.25, 0.035, 0.050
    p, r = np.radians([pitch, roll])
    hold = (
        -9.81
        * mass
        * np.stack((x * cos(p) + z * sin(p) * cos(r), z * cos(p) * sin(r)), axis=-1)
    )
    inv = np.linalg.inv(j).swapaxes(-2, -1)
    static = abs((inv @ hold[..., None])[..., 0])
    # Either acceleration sign, independent allowance for drag on each axis.
    extra = np.array([0.012 * 6 + 0.08, 0.008 * 5 + 0.05])
    demand = static + abs(inv) @ extra
    idx = np.unravel_index(demand.argmax(), demand.shape)
    print(
        f"  peak gravity by joint {np.max(abs(hold), axis=(0, 1)).round(3)} Nm, "
        f"per drive {static.max():.3f} Nm static, {demand.max():.3f} Nm with allowances "
        f"at {pitch[idx[:2]]}, {roll[idx[:2]]} deg"
    )
    print(
        f"  axial {abs(demand * s.force_per_nm).max():.2f} N, "
        f"speed {(abs(j) @ [60.0, 45.0]).max() / 6:.2f} rpm"
    )
    return s


def check():
    for p, r in [(0, 0), (40, 15), (-15, -15), (60, -20)]:
        s = solve(p, r)
        np.testing.assert_allclose(s.lugs, LUG @ rotation(0, p, r).T, atol=1e-10)
        h = 1e-4
        fd = np.column_stack(
            [
                (solve(p + dp, r + dr).angles - solve(p - dp, r - dr).angles) / (2 * h)
                for dp, dr in [(h, 0), (0, h)]
            ]
        )
        np.testing.assert_allclose(s.jacobian, fd, atol=1e-8)
    ref = sweep(-25, 60, 20)
    np.testing.assert_allclose(
        [ref.angles.min(), ref.angles.max()], [-35.2, 67.1], atol=0.05
    )
    work = sweep(*LIMITS[1], LIMITS[2][1])
    assert abs(work.misalignment).max() < 20
    # Open timing belt, millimetres. Ratio is measured after the gearhead.
    print(f"Neutral offsets {solve(0, 0).angles} deg")
    print(f"Yaw pitch radii {RADII.round(3)} mm, centres {CENTRES:.3f} mm")


RADII = np.array([72.0, 24.0]) / np.pi  # 2 mm pitch


def belt_centres(length=200.0):
    large, small = RADII
    c = 50.0
    for _ in range(6):
        d = large - small
        angle = np.arcsin(d / c)
        error = (
            2 * np.sqrt(c * c - d * d)
            + np.pi * (large + small)
            + 2 * d * angle
            - length
        )
        c -= error / (2 * cos(angle))
    return c


CENTRES = belt_centres()

if __name__ == "__main__":
    check()
