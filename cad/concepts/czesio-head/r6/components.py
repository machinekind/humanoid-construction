"""Two mesh sizes for the four revised aluminium parts. Use distinct CAD and FEM interpreters."""

import argparse
import csv
import logging
from pathlib import Path

import numpy as np

import layout as g

MEMBERS = ("Bar", "Bridge", "LeftPost", "LeftSaddle")


def export(folder):
    import FreeCAD as App

    doc = App.openDocument(str(g.HERE / "Czesio-Head-R6.FCStd"))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for key in MEMBERS:
            doc.getObject(key).Shape.exportBrep(str(folder / (key + ".brep")))
    finally:
        App.closeDocument(doc.Name)


def supports(m, name):
    x, y, z = m.p

    def bore(a, b, r):
        return abs(np.hypot(a, b) - r) < 1.0e-5

    if name == "Bridge":
        mounts = bore(abs(x) - 62.5, abs(y) - 20, 2.2)
        posts = bore(abs(x - g.PIVOT[0]) - 12, abs(y) - 54, 1.7)
        a, b = g.SADDLE_BOLTS
        saddles = bore(x - a, abs(y) - 45, 1.7) | bore(x - b, abs(y) - 45, 1.7)
        return mounts, [(posts, [0, 12, -40], 1.30), (saddles, [0, 0, -12], 0.40)]
    if name == "LeftPost":
        return abs(z - 6) < 1.0e-5, [
            (bore(x - g.PIVOT[0], z - g.PIVOT[2], 6), [5, 5, -40], 0.65)
        ]
    if name == "Bar":
        return bore(abs(x) - 20.5 / np.sqrt(2), abs(y) - 20.5 / np.sqrt(2), 1.7), [
            (bore(x - 6, abs(y) - 37.5, 2.2), [0, 0, -18], 0.75)
        ]
    if name == "LeftSaddle":
        # Equal tangential forces at the four bolt bores, plus 6 N down in total.
        loads = []
        d = 20.5 / np.sqrt(2)
        for dx in (-d, d):
            for dz in (-d, d):
                seat = bore(x - g.CASE_X - dx, z - g.CASE_Z - dz, 1.7)
                f = np.array([dz, 0, -dx]) * 690 / (4 * 20.5**2)
                loads.append((seat, f - [0, 0, 1.5], 0.05))
        return abs(z - 6) < 1.0e-5, loads
    raise ValueError(name)


def solve(folder):
    import structure

    gmsh = structure.gmsh
    logging.getLogger("skfem").setLevel(logging.ERROR)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.option.setNumber("General.Verbosity", 1)
        with (folder.parent / "structure.csv").open("w", newline="") as out:
            table = csv.writer(out, lineterminator="\n")
            table.writerow(
                (g.r5.HERE / "structure.csv").read_text().splitlines()[0].split(",")
            )
            for h in (2.6, 1.9):
                for key in MEMBERS:
                    row = structure.run(folder / (key + ".brep"), h, supports)
                    print(row, flush=True)
                    table.writerow(row)
                    out.flush()
    finally:
        gmsh.finalize()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--export", action="store_true")
    args = cli.parse_args()
    (export if args.export else solve)(args.folder / "r6")
