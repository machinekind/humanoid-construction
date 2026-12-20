"""Mount the R5 tilt linkage inside the upper Czesio chest. Units in mm."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r5"))
import geometry as r5

CRANK, LUG, MOTOR = r5.CRANK, r5.LUG, r5.MOTOR
ROD, SHAFT, motion, solve = r5.ROD, r5.SHAFT, r5.motion, r5.solve

SHIFT = np.array([25.0, 0.0, -32.0])
PIVOT = r5.PIVOT + SHIFT
CASE_X, _, CASE_Z = PIVOT + SHAFT[0]
SADDLE_BOLTS = (-69.0, -58.6)


def frames(yaw, pitch, roll):
    return motion.frames(
        yaw, pitch, roll, solve=solve, pivot=PIVOT, shaft=SHAFT, rod=ROD
    )


if __name__ == "__main__":
    motion.check(solve, ROD)
