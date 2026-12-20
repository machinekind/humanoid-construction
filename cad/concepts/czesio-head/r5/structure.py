"""Two meshes per cut plate and bearing carrier. Length mm, force N, time s."""

import argparse
import csv
import logging
from pathlib import Path

import gmsh
import numpy as np
import skfem as fe
from cvxopt import cholmod, matrix, spmatrix
from scipy.sparse import diags, tril
from scipy.sparse.linalg import LinearOperator, eigsh
from skfem.helpers import dot, sym_grad
from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress


def mesh(path, h):
    gmsh.clear()
    model = gmsh.model
    model.occ.importShapes(str(path))
    model.occ.synchronize()
    assert len(model.getEntities(3)) == 1
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.option.setNumber("Mesh.MeshSizeMin", h * 0.42)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 15)
    model.mesh.generate(3)
    tags, vertices, _ = model.mesh.getNodes()
    ids = np.zeros(tags.max() + 1, dtype=int)
    ids[tags] = np.arange(len(tags))
    t = ids[model.mesh.getElementsByType(4)[1]].reshape(-1, 4)
    return fe.MeshTet(vertices.reshape(-1, 3).T.copy(), t.T.copy())


def supports(m, name):
    x, y, z = m.p

    def band(u, r):
        return abs(u - r) < 1e-5

    def bore(a, b, r):
        return band(np.hypot(a, b), r)

    if name == "Bridge":
        return bore(abs(x) - 62.5, abs(y) - 20, 2.2), [
            (bore(abs(x - 10) - 12, abs(y) - 54, 1.7), [0, 12, -40], 1.3),
            (bore(abs(x + 53) - 10.5, abs(y) - 45, 1.7), [0, 0, -12], 0.4),
        ]
    if name == "LeftPost":
        return band(z, 6), [(bore(x - 10, z - z.max() + 9, 6), [5, 5, -40], 0.65)]
    if name == "Gimbal":
        return bore(x, z, 2.5), [(bore(y, z, 6), [12, 0, -60], 1.2)]
    if name == "Housing":
        return bore(y, z, 2.5), [
            (bore(x, y, 31) & (z > 0), [80, 0, -19], 0.52),
            (bore(x, y, 31) & (z < 0), [-80, 0, 0], 0.52),
        ]
    if name == "Bar":
        return bore(abs(x) - 20.5 / np.sqrt(2), abs(y) - 20.5 / np.sqrt(2), 1.7), [
            (bore(x + 10, abs(y) - 37.5, 2.2), [0, 0, -18], 0.75)
        ]
    if name == "Reaction":
        return bore(abs(x) - 23.8, abs(y) - 23.8, 1.7), [
            (bore(x - x.min() - 5, z + 23, 1.5), [0, 0, -32], 0.0)
        ]
    if name == "LeftCrank":
        return band(y, 0), [(bore(x - x.max() + 5, z, 1.5), [0, 2, -16], 0.0)]
    raise ValueError(name)


def run(file, h, load_case=supports):
    m = mesh(file, h)
    basis = fe.Basis(m, fe.ElementVector(fe.ElementTetP2()), intorder=2)
    boundary = m.boundary_facets()

    def faces(condition):
        selection = boundary[np.all(condition[m.facets[:, boundary]], axis=0)]
        if not len(selection):
            raise ValueError(f"No loaded faces on {file}")
        return selection

    support, loads = load_case(m, file.stem)
    free = basis.complement_dofs(basis.get_dofs(facets=faces(support)))
    force = np.zeros(basis.N)
    attached = np.zeros_like(force)
    for condition, load, kg in loads:
        fb = fe.FacetBasis(m, basis.elem, facets=faces(condition), intorder=3)

        @fe.LinearForm
        def unit(v, w):
            return v[0]

        weights = fe.asm(unit, fb)[::3]
        weights /= weights.sum()
        force += (weights[:, None] * load).ravel()
        attached += np.repeat(abs(weights) / abs(weights).sum() * kg / 1000, 3)
    mat = lame_parameters(69000.0, 0.33)
    k = fe.asm(linear_elasticity(*mat), basis)[free, :][:, free].tocsc()
    triangle = tril(k, format="coo")
    sparse = spmatrix(
        triangle.data,
        triangle.row.astype("int64"),
        triangle.col.astype("int64"),
        size=triangle.shape,
    )
    factor = cholmod.symbolic(sparse)
    cholmod.numeric(sparse, factor)

    def inverse(v):
        b = matrix(v)
        cholmod.solve(factor, b)
        return np.asarray(b).ravel()

    displacement = np.zeros_like(force)
    displacement[free] = inverse(force[free])
    assert np.linalg.norm(k @ displacement[free] - force[free]) < 1e-6
    stress = linear_stress(*mat)(sym_grad(basis.interpolate(displacement)))
    trace = np.einsum("ii...->...", stress)
    vm = np.sqrt(np.maximum(0, (3 * np.sum(stress**2, axis=(0, 1)) - trace**2) / 2))
    peak = np.linalg.norm(displacement.reshape(-1, 3), axis=1).max() * 1000

    # Consistent quadratic mass needs a fourth-order rule. The added mass is
    # distributed on contact nodes with no assumed rigid diaphragm between them.
    @fe.BilinearForm
    def mass(u, v, w):
        return 2.7e-9 * dot(u, v)

    mb = fe.Basis(m, basis.elem, intorder=4)
    inertia = (fe.asm(mass, mb) + diags(attached))[free, :][:, free]
    eigen = eigsh(
        k,
        k=3,
        M=inertia,
        sigma=0,
        OPinv=LinearOperator(k.shape, matvec=inverse, dtype=float),
        tol=1e-6,
        v0=np.ones(len(free)),
        return_eigenvectors=False,
    )
    assert eigen.min() > 0
    freq = np.sqrt(eigen) / (2 * np.pi)
    return [
        file.parent.name,
        file.stem,
        h,
        len(m.t.T),
        round(basis.dx.sum() * 0.0027, 3),
        round(peak, 3),
        round(vm.max(), 3),
        round(np.quantile(vm, 0.999), 3),
        *(round(v, 2) for v in freq),
    ]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--sizes", type=float, nargs="+", default=[2.6, 1.9])
    cli.add_argument("--out", type=Path, required=True)
    opt = cli.parse_args()
    logging.getLogger("skfem").setLevel(logging.ERROR)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.option.setNumber("General.Verbosity", 1)
        with opt.out.open("w", newline="") as file:
            table = csv.writer(file, lineterminator="\n")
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
            for h in opt.sizes:
                for path in sorted(opt.folder.glob("r?/*.brep")):
                    print(path, h, flush=True)
                    row = run(path, h)
                    table.writerow(row)
                    file.flush()
                    print(row, flush=True)
    finally:
        gmsh.finalize()
