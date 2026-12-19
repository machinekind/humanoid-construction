"""Selected Czesio R5 linkage in millimetres. No motor commands."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r4"))
import motion

CRANK, ROD = 40.0, 53.0
DROP = 68.0
PIVOT = np.array([10.0, 0, 43.5 + DROP])
SHAFT = np.array([[-63.0, 43.0, -DROP], [-63.0, -43.0, -DROP]])
MOTOR = SHAFT.copy()
MOTOR[:, 1] = [46.0, -46.0]
LUG = np.array([[-39.0, 48.0, -23.0], [-39.0, -48.0, -23.0]])
BAR_DROP = 6.0


def solve(pitch, roll, length=ROD):
    return motion.solve(
        pitch, roll, length, lugs_at_zero=LUG, motor=MOTOR, radius=CRANK
    )


def frames(yaw, pitch, roll):
    return motion.frames(
        yaw, pitch, roll, solve=solve, pivot=PIVOT, shaft=SHAFT, rod=ROD
    )


if __name__ == "__main__":
    motion.check(solve, ROD)
