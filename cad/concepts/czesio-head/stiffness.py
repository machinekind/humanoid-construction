"""Linear, fixed-support part screens on temporary exports of the native B-reps."""

import math
import argparse
from pathlib import Path

import gmsh
import numpy as np
import skfem as fe
from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress
from skfem.helpers import sym_grad
from cvxopt import cholmod, matrix, spmatrix
from scipy.sparse import tril


def run(folder, name, h):
    gmsh.clear()
    model = gmsh.model
    model.occ.importShapes(str(folder / f"Neck-{name}.brep"))
    model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.option.setNumber("Mesh.MeshSizeMin", h * 0.47)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 15)
    model.mesh.generate(3)
    tag, p, _ = model.mesh.getNodes()
    ids = np.zeros(tag.max() + 1, dtype=int)
    ids[tag] = np.arange(len(tag))
    t = ids[model.mesh.getElementsByType(4)[1]].reshape(-1, 4)
    p = p.reshape(-1, 3)
    m = fe.MeshTet(p.T, t.T)
    mat = lame_parameters(69000.0, 0.33)
    b = fe.Basis(m, fe.ElementVector(fe.ElementTetP2()), intorder=2)
    vol = b.dx.sum()
    print(name, h, len(t), b.N, "g", round(vol * 0.0027, 2), flush=True)
    x, y, z = m.p
    bf = m.boundary_facets()
    fac = m.facets[:, bf]

    def on(condition):
        return bf[np.all(condition[fac], axis=0)]

    def surface(condition):
        faces = on(condition)
        if not len(faces):
            raise ValueError(f"{name} load surface is missing")
        fb = fe.FacetBasis(m, b.elem, facets=faces, intorder=3)

        @fe.LinearForm
        def load(v, w):
            return v[0] / fb.dx.sum()

        return fe.asm(load, fb)[::3]

    f = {}
    pts = {}
    if name.startswith("Fork"):
        block = on(abs(z) < 0.00001)
        # radial and axial resultants equally distributed on seat band, with retained bearing assumed
        w = surface(abs(np.hypot(x, z - 80.5) - 6) < 0.00001)
        for k, j, F in [("h", 0, 5.0), ("side", 1, 5.0), ("ax", 2, -40.0)]:
            q = np.zeros(b.N)
            q[j::3] = w * F
            f[k] = q
        pts["eye"] = w
    elif name == "Bridge":
        # Fix the four M4 bores. Distribute load over the eight clamp holes.
        block = on(abs(np.hypot(abs(x) - 62.5, abs(y) - 20) - 2.2) < 1e-5)
        angles = np.radians(22.5 + 45 * np.arange(8))
        cx, cy = 27 * np.cos(angles), 27 * np.sin(angles)
        weights = np.array(
            [surface(abs(np.hypot(x - a, y - c) - 1.7) < 1e-5) for a, c in zip(cx, cy)]
        )
        pts["clamp"] = weights
        # N and N mm. Sample eight directions with both yaw torque signs.
        for i, t in enumerate(np.arange(8) * math.pi / 4):
            for yaw in (-400, 400):
                shear = yaw / (len(cx) * 27**2)
                fx = 12 * math.cos(t) / len(cx) - shear * cy
                fy = 12 * math.sin(t) / len(cx) + shear * cx
                lever = cx * math.cos(t) + cy * math.sin(t)
                fz = -35 / len(cx) - 1500 * lever / (lever @ lever)
                forces = np.column_stack((fx, fy, fz))
                np.testing.assert_allclose(
                    np.cross(np.column_stack((cx, cy, np.zeros_like(cx))), forces).sum(
                        0
                    ),
                    [-1500 * math.sin(t), 1500 * math.cos(t), yaw],
                    atol=1e-8,
                )
                f[f"heading-{i * 45}-yaw-{yaw}"] = (weights.T @ forces).ravel()
    else:
        block = on(abs(y + 37.5) < 0.00001)
        rc = 20.5 / math.sqrt(2)
        loc = np.array([[a * rc, c * rc] for a in [-1, 1] for c in [-1, 1]])
        W = np.array(
            [surface(abs(np.hypot(x - a, y - c) - 1.7) < 1e-5) for a, c in loc]
        )
        for key, F, T in [
            ("work", 20, 0.7),
            ("stall", 128, 3),
            ("overtravel", 255, 3),
            ("side", 0, 0),
        ]:
            q = np.zeros(b.N)
            if key == "side":
                q[2::3] = W.sum(0) * 1.25
            else:
                q[0::3] = loc[:, 1] @ W * T * 1000 / (4 * 20.5**2)
                q[1::3] = -loc[:, 0] @ W * T * 1000 / (4 * 20.5**2) - F * W.sum(0) / 4
            f[key] = q
        pts["holes"] = W
    assert len(block), name
    i = b.complement_dofs(b.get_dofs(facets=block))
    K = fe.asm(linear_elasticity(*mat), b)
    rhs = np.stack(list(f.values()), -1)
    u = np.zeros_like(rhs)
    reduced = K[i, :][:, i].tocsc()
    triangle = tril(reduced, format="coo")
    symmetric = spmatrix(
        triangle.data,
        triangle.row.astype("int64"),
        triangle.col.astype("int64"),
        size=triangle.shape,
    )
    solution = matrix(rhs[i])
    cholmod.linsolve(symmetric, solution)
    u[i] = np.asarray(solution)
    assert np.linalg.norm(reduced @ u[i] - rhs[i]) < 1e-6
    for k, v in zip(f, u.T):
        S = linear_stress(*mat)(sym_grad(b.interpolate(v)))
        tr = np.einsum("ii...->...", S)
        vm = np.sqrt(np.maximum(0, (3 * np.sum(S**2, axis=(0, 1)) - tr**2) / 2))
        peak = np.unravel_index(vm.argmax(), vm.shape)
        displacement = np.linalg.norm(v.reshape(-1, 3), axis=1)
        uprobe = next(iter(pts.values())) @ v.reshape(-1, 3)
        print(
            k,
            "um norm max %.3f loaded %.3f"
            % (displacement.max() * 1000, np.linalg.norm(uprobe, axis=-1).max() * 1000),
            "stress MPa max %.3f p99.9 %.3f" % (vm.max(), np.quantile(vm, 0.999)),
            "location",
            np.round(np.asarray(b.global_coordinates())[:, peak[0], peak[1]], 2),
            flush=True,
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Directory written by loads.py --solids")
    cli.add_argument("--sizes", type=float, nargs="+", default=[2.2, 1.65])
    args = cli.parse_args()
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Verbosity", 1)
        gmsh.option.setNumber("General.NumThreads", 2)
        for h in args.sizes:
            for name in ("Fork", "Saddle", "Bridge"):
                run(args.folder, name, h)
    finally:
        gmsh.finalize()
