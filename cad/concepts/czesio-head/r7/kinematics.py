"""Czesio R7. Torso rail coordinates, mm and degrees. X forward, Y left, Z up."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r4"))
import motion

PIVOT = np.array([29.0, 0, 79])
AXLES = np.array([[32.0, 46.0, -26], [32.0, -46.0, -26]])
SHAFT = AXLES - PIVOT
MOTOR = SHAFT + [[0, 9, 0], [0, -9, 0]]
LUG = np.array([[-40.0, 54, -21], [-40.0, -54, -21]])
CRANK = 38.0
ROD = 98.0
REFLECT = np.array([-1, 1, 1])
YAW_SEAT = 26.9
CAMERA_X = -10.0
CAMERA_Z = 39.0
PORT = np.array([CAMERA_X - 18.89, 18.38, CAMERA_Z + 13.91])


def solve(pitch, roll, length=ROD):
    """Use the rear crank branch by reflecting X, pitch and the crank derivative."""
    sol = motion.solve(
        -np.asarray(pitch),
        roll,
        length,
        lugs_at_zero=LUG * REFLECT,
        motor=MOTOR * REFLECT,
        radius=CRANK,
    )
    return motion.Solution(
        180 - sol.angles,
        sol.tips * REFLECT,
        sol.lugs * REFLECT,
        sol.jacobian * [1, -1],
        sol.force_per_nm,
        sol.misalignment,
    )


def frames(yaw, pitch, roll):
    return motion.frames(
        yaw, pitch, roll, solve=solve, pivot=PIVOT, shaft=SHAFT, rod=ROD
    )


if __name__ == "__main__":
    motion.check(solve, ROD)
