"""Small-deflection aluminium part checks. Use separate FreeCAD and FEM interpreters."""

import argparse
import csv
import logging
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MEMBERS = ("Bench", "LeftPost", "LeftHanger", "Yoke", "Gimbal", "LeftCrank", "Bridge")


def export(folder):
    import FreeCAD as App

    folder.mkdir(parents=True, exist_ok=True)
    doc = App.openDocument(str(HERE / "Czesio-Head-R7.FCStd"))
    try:
        for name in MEMBERS:
            doc.getObject(name).Shape.exportBrep(str(folder / (name + ".brep")))
    finally:
        App.closeDocument(doc.Name)


def supports(m, name):
    x, y, z = m.p

    def bore(u, v, r):
        return abs(np.hypot(u, v) - r) < 1.0e-5

    if name == "Bridge":
        mounts = bore(abs(x) - 62.5, abs(y) - np.where(x > 0, 20, 30), 2.2)
        posts = bore(abs(x - 29) - 8, abs(y) - 36.5, 1.7)
        hangers = bore(abs(x - 32) - 6, abs(y) - 5.1, 1.5)
        return mounts, [(posts, [0, 12, -40], 1.3), (hangers, [0, 0, -12], 0.4)]
    if name == "LeftPost":
        return abs(z - 6) < 1.0e-5, [(bore(x - 29, z - 64, 6), [5, 5, -40], 0.65)]
    if name == "Bench":
        holes = np.arange(6) * np.pi / 3
        clamp = np.logical_or.reduce(
            [bore(x - 12 * np.cos(a), y - 12 * np.sin(a), 1.7) for a in holes]
        )
        return clamp, [(bore(x + 10, abs(y) - 37.5, 2.2), [0, 0, -18], 0.75)]
    d = 20.5 / np.sqrt(2)
    if name == "LeftHanger":
        loads = []
        for dx in (-d, d):
            for dz in (-d, d):
                seat = bore(x - 32 - dx, z + 26 - dz, 1.7)
                f = np.array([dz, 0, -dx]) * 690 / (4 * 20.5**2)
                loads.append((seat, f - [0, 0, 1.5], 0.05))
        return abs(z) < 1.0e-5, loads
    if name == "Yoke":
        pivots = bore(y, z, 2.5) & (abs(x) >= 23.99)
        rear = bore(x + 40, z + 21, 1.5)
        mount = bore(abs(x) - d, abs(y) - d, 1.7)
        return pivots, [(rear, [0, 0, -32], 0.01), (mount, [0, 0, -18], 1.0)]
    if name == "Gimbal":
        return bore(x, z, 2.5) & (abs(y) >= 27.59), [
            (bore(y, z, 6), [10, 10, -40], 1.1)
        ]
    if name == "LeftCrank":
        # Left drive local Z is inverted in the flange plane.
        holes = np.arange(6) * np.pi / 3
        clamp = np.logical_or.reduce(
            [bore(x - 12 * np.cos(a), z - 12 * np.sin(a), 1.7) for a in holes]
        )
        return clamp, [(bore(x - 38, z, 1.5), [0, 0, 16], 0.005)]
    raise ValueError(name)


def solve(folder):
    sys.path.insert(0, str(HERE.parent / "r5"))
    import structure

    logging.getLogger("skfem").setLevel(logging.ERROR)
    gmsh = structure.gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.option.setNumber("General.Verbosity", 1)
        with (folder.parent / "structure.csv").open("w", newline="") as out:
            table = csv.writer(out, lineterminator="\n")
            table.writerow(
                [
                    "revision",
                    "part",
                    "max_size_mm",
                    "tetrahedra",
                    "mesh_mass_g",
                    "max_um",
                    "peak_MPa",
                    "p999_MPa",
                    "hz1",
                    "hz2",
                    "hz3",
                ]
            )
            for h in (2.6, 1.9):
                for name in MEMBERS:
                    row = structure.run(folder / (name + ".brep"), h, supports)
                    print(row, flush=True)
                    table.writerow(row)
                    out.flush()
    finally:
        gmsh.finalize()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    cli.add_argument("--export", action="store_true")
    args = cli.parse_args()
    (export if args.export else solve)(args.folder / "r7")
