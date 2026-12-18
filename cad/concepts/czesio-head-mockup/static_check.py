"""Small-deflection screening of the six saved solids. Units are N, mm and MPa.

Each solid is tested separately. The fixtures and equivalent loads are
hypotheses for a stationary mockup, not rated loads for printed hardware.
"""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import gmsh
import numpy as np
import pyamg
from scipy.sparse.linalg import cg
from skfem import Basis, ElementTetP1, ElementVector, MeshTet, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity

MODEL = Path(__file__).with_name("Fixed-Head.FCStd")
# Axis normal to the print layers in the assembled frame.
BUILD_AXIS = {
    "Pedestal": 2,
    "Carrier": 0,
    "Visor": 0,
    "Crown": 2,
    "LeftCheek": 1,
    "RightCheek": 1,
}


def volume_mesh(name, size):
    """Use the archived BREP directly, without the FreeCAD Python runtime."""
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Verbosity", 2)
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.model.add(name)
        with TemporaryDirectory() as temp, ZipFile(MODEL) as archive:
            part = Path(temp) / "part.brep"
            part.write_bytes(archive.read(f"{name}.Shape.brp"))
            gmsh.model.occ.importShapes(str(part))
        gmsh.model.occ.synchronize()
        assert len(gmsh.model.getEntities(3)) == 1
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", size * 0.32)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 13)
        gmsh.option.setNumber("Mesh.MinimumCirclePoints", 16)
        gmsh.option.setNumber("Mesh.Algorithm3D", 10)
        mesh = gmsh.model.mesh
        mesh.generate(3)
        tags, coords, _ = mesh.getNodes()
        kinds, _, cells = mesh.getElements(3)
        assert list(kinds) == [4]  # Four-node tetrahedra
        index = np.full(tags.max() + 1, -1, dtype=np.int32)
        index[tags] = np.arange(len(tags))
        tets = index[cells[0]].reshape(-1, 4)
        assert tets.min() >= 0
        return MeshTet(coords.reshape(-1, 3).T.copy(), tets.T.copy())
    finally:
        gmsh.finalize()


def fixtures(name, mesh):
    """Select planar face patches by centroid and distribute forces by area."""
    faces = mesh.facets[:, mesh.boundary_facets()].T
    vertices = mesh.p.T[faces]
    normals = np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0])
    area = np.linalg.norm(normals, axis=1) / 2
    fixed = np.zeros(len(faces), bool)
    loads = {}

    def patch(center, axis, radius):
        delta = vertices - center
        flat = np.all(abs(delta[:, :, axis]) < 0.0005, axis=1)
        mask = flat & (np.linalg.norm(delta.mean(axis=1), axis=1) < radius)
        assert area[mask].sum() > 0.8, (name, center)
        return mask

    def apply(case, mask, force):
        fraction = area[mask] / area[mask].sum()
        weights = np.bincount(
            faces[mask].ravel(), np.repeat(fraction / 3, 3), minlength=mesh.nvertices
        )
        if case not in loads:
            loads[case] = np.zeros_like(mesh.p.T)
        loads[case] += weights[:, None] * force

    if name == "Pedestal":
        for x, y in product((-62.5, 62.5), (-20, 20)):
            fixed |= patch([x, y, 0], 2, 5)
        for side, row in product((-1, 1), repeat=2):
            y = side * (38 + 6 * row)
            seat = patch([32, y, 113 + 6 * row], 0, 4)
            # Transfer the pitch moment at the eyes to two rows 12 mm apart.
            for case, fx in (("forward", 5), ("backward", -5)):
                moment = fx * (159.27 - 113) + 10 * (52.8 - 32)
                apply(case, seat, [fx / 4 + row * moment / 24, 0, -2.5])
            # Lateral force at the same point adds roll and yaw couples.
            weight = y / (2 * (32**2 + 44**2))
            fx = (52.8 - 32) * (row * 10 / 24 - 5 * weight)
            fz = -2.5 - 5 * (159.27 - 113) * weight
            apply("lateral", seat, [fx, 1.25, fz])
    elif name == "Carrier":
        for side in (-1, 1):
            for y, z in ((32, 107), (44, 119)):
                fixed |= patch([32, side * y, z], 0, 4)
            for row in (-1, 1):
                seat = patch([43, side * 77, 154 + 20 * row], 1, 4)
                # Independent shell case at X -8, Z 190, rows 40 mm apart.
                moment = -5 * (190 - 154) - 10 * (43 + 8)
                apply("shell", seat, [-1.25 + row * moment / 80, 0, -2.5])
        for y, z in product((-49.11, 44.825), (133.445, 164.095)):
            pad = patch([52.8, y, z], 0, 2.4)
            apply("board", pad, [1.25, 0, -2.5])
            apply("lateral", pad, [0, 1.25, -2.5])
    elif name == "Visor":
        for y, z in product((-59.5, 59.5), (134, 174)):
            fixed |= patch([38, y, z], 0, 4.9)
        apply("press", patch([64, 0, 139], 0, 8), [-5, 0, 0])
    elif name == "Crown":
        for side, x in product((-1, 1), (-45, 13)):
            fixed |= patch([x, side * 77, 179], 1, 4.2)
        apply("press", patch([-8, 0, 209], 2, 15), [0, 0, -5])
    else:
        side = 1 if name == "LeftCheek" else -1
        for z in (134, 174):
            fixed |= patch([43, side * 77, z], 1, 4.3)
        for x in (-45, 13):
            apply("tie", patch([x, side * 77, 179], 1, 4.5), [0, 0, -1.25])
        pad = [-39, 67.5, 133.5] if side > 0 else [16.5, -67.5, 156.325]
        apply("tie", patch(pad, 1, 4), [0, -side * 2, 0])
    return np.setdiff1d(np.arange(mesh.nvertices), faces[fixed]), loads


def solve(name, size):
    mesh = volume_mesh(name, size)
    free, loads = fixtures(name, mesh)
    dofs = (free[:, None] * 3 + np.arange(3)).ravel()
    basis = Basis(mesh, ElementVector(ElementTetP1()), intorder=1)
    lam, mu = lame_parameters(750, 0.35)
    k = asm(linear_elasticity(lam, mu), basis)
    matrix = k[dofs, :][:, dofs].tobsr(blocksize=(3, 3))
    # Seed the multigrid preconditioner with three translations and rotations.
    modes = np.zeros((len(free), 3, 6))
    modes[:, :, :3] = np.eye(3)
    p = mesh.p.T[free]
    for i, axis in enumerate(np.eye(3)):
        modes[:, :, 3 + i] = np.cross(p - p.mean(axis=0), axis)
    mg = pyamg.smoothed_aggregation_solver(
        matrix,
        B=modes.reshape(-1, 6),
        smooth=("energy", {"krylov": "cg", "degree": 2}),
        max_coarse=400,
    )
    for case, load in loads.items():
        u = np.zeros_like(mesh.p.T)
        result, info = cg(
            matrix, load[free].ravel(), M=mg.aspreconditioner(), rtol=2e-8, maxiter=1800
        )
        if info:
            raise RuntimeError(f"{name} {case} failed to converge ({info})")
        u[free] = result.reshape(-1, 3)
        grad = basis.interpolate(u.ravel()).grad[:, :, :, 0].transpose(2, 0, 1)
        strain = (grad + grad.transpose(0, 2, 1)) / 2
        stress = 2 * mu * strain + lam * np.trace(strain, axis1=1, axis2=2)[
            :, None, None
        ] * np.eye(3)
        principal = np.linalg.eigvalsh(stress)
        dev = principal - principal.mean(axis=1)[:, None]
        vm = np.sqrt(1.5 * (dev**2).sum(axis=1))
        axis = BUILD_AXIS[name]
        travel = np.linalg.norm(u, axis=1).max()
        print(
            f"{name:12} {case:8} {mesh.nelements:7} {travel:7.3f} {vm.max():7.3f} {stress[:, axis, axis].max():7.3f}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--size", type=float, default=2.1, help="Maximum element size in mm"
    )
    args = parser.parse_args()
    print("Part         Case        Tets      mm  VM MPa   Z MPa")
    for item in BUILD_AXIS:
        solve(item, args.size)
