"""Sample a discrete design space, then rank feasible linkages for the CAD checks."""

from itertools import product

import numpy as np

# Rearward, outboard and downward distances in the pivot frame, mm.
NAMES = ["crank", "rod", "shaft_x", "shaft_y", "drop", "lug_x", "lug_y", "bar_drop"]


def candidates(count, seed=5481):
    rng = np.random.default_rng(seed)
    options = [
        range(33, 43),
        (48, 53, 58, 63),
        range(52, 71),
        range(43, 51),
        range(57, 81),
        range(36, 51),
        range(42, 53),
        (2, 4, 6),
    ]
    return np.column_stack([rng.choice(v, count) for v in options])


def screen(designs):
    # Exploit mirror symmetry. Both links are solved for every roll direction.
    a, b, c, d, h, e, f, lower = designs.T[:, :, None, None]
    p, r = np.radians(list(product([-15, -5, 10, 25, 40], [-15, 0, 15]))).T[:, None, :]
    u = np.array([1, -1])[:, None]
    cp, sp, cr, sr = np.cos(p), np.sin(p), np.cos(r), np.sin(r)
    ax = -e * cp + sp * (u * f * sr - 23 * cr)
    ay = u * f * cr + 23 * sr
    az = e * sp + cp * (u * f * sr - 23 * cr)
    x, y, z = ax + c, ay - u * d, az + h
    cosine = (x * x + y * y + z * z + a * a - b * b) / (2 * a * np.hypot(x, z))
    angle = np.arctan2(z, x) - np.arccos(np.clip(cosine, -1, 1))
    ca, sa = np.cos(angle), np.sin(angle)
    dx, dz = x - a * ca, z - a * sa
    arm = a * (ca * dz - sa * dx)
    lateral = (dx * sp * sr + y * cr + dz * cp * sr) / b
    pin = np.degrees(
        np.arccos(np.clip((cr - y / b * lateral) / np.sqrt(1 - (y / b) ** 2), -1, 1))
    )
    # Axial force to pitch/roll moment, in mm. Invert this two by two map.
    mp = (az * dx - ax * dz) / b
    mr = (dx * sp * ay - y * (u * f * sr - 23 * cr) + dz * cp * ay) / b
    det = mp[:, 0] * mr[:, 1] - mp[:, 1] * mr[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        ip = mr[:, 1] / det
        ir = -mp[:, 1] / det
        rpm = ((abs(mp) * 60 + abs(mr) * 45) * b / np.maximum(arm, 1)).max((1, 2)) / 6
    keep = (
        (abs(cosine) < 0.997)
        & (arm > 13 * b)
        & (pin < 25)
        & (43.5 + a * sa >= 14.75)
        & (abs(angle) < 1.29)
    ).all((1, 2))
    keep &= (rpm < 58) & (abs(det) > 1700).all(1) & (h[:, 0, 0] >= b[:, 0, 0] + 4)
    # Approximate R4 tilt group and a 50 g point load. Roll, pitch and yaw
    # inertia budgets are refined with the actual B-reps in the final check.
    cgz = 49.44 * 1.074 - 8.71 * 0.198 + 60 * 0.05 - lower[:, 0] * 0.85
    force = np.zeros_like(ip)
    for yaw in np.radians([-60, 0, 60]):
        cgx = -0.91 - (0.48 * 1.074 + 50 * 0.05) * np.cos(yaw)
        cgy = -(0.48 * 1.074 + 50 * 0.05) * np.sin(yaw)
        cy = cr * cgy - sr * cgz
        cz = sr * cgy + cr * cgz
        gx = (cp * cz - sp * cgx) * ip + sp * cy * ir
        gy = -cz * ir
        gz = (-sp * cz - cp * cgx) * ip + cp * cy * ir
        effort = (
            9.81 * (1.5 * abs(gz) + 0.5 * np.hypot(gx, gy))
            + abs(ip) * 118
            + abs(ir) * 90
        )
        force = np.maximum(force, effort)
    torque = force * arm[:, 0] / b[:, 0] / 1000
    return np.column_stack(
        [
            designs,
            force.max(1),
            torque.max(1),
            rpm,
            pin.max((1, 2)),
            (b / np.maximum(arm, 1) * 1000).max((1, 2)),
        ]
    )[keep]


def refine(row, parts):
    """Reuse the measured assembly inertias for a local kinematics comparison."""
    from functools import partial

    import effort
    import loads
    import motion

    import geometry as g

    radius, length, x, y, h, e, f, lower = row[:8]
    shaft = np.array([[-x, y - 3, -h], [-x, -y + 3, -h]])
    anchor = np.array([[-x, y, -h], [-x, -y, -h]])
    lugs = np.array([[-e, f, -23], [-e, -f, -23]])
    solve = partial(
        motion.solve, length=length, lugs_at_zero=lugs, motor=anchor, radius=radius
    )
    frames = partial(motion.frames, solve=solve, shaft=shaft, rod=length, pivot=g.PIVOT)
    q = np.mgrid[-60:61:30, -15:40.1:5, -15:15.1:5]
    sol = solve(*q[1:])
    cam = parts["Camera"]
    cam = cam._replace(centre=cam.centre + [0, 0, (g.BAR_DROP - lower) * 0.77])

    def bound(m):
        head = loads.combine(
            [cam, loads.Body(m, np.array([-50.0, 0.0, 60.0]), np.zeros((3, 3)))]
        )
        x = effort.efforts(*effort.dynamics({**parts, "Camera": head}, q, frames), sol)
        return x["rod_N"].max(), x["both"][..., 1:].max()

    return [
        *row[:8],
        *bound(0),
        *bound(0.05),
        *row[10:],
        np.linalg.cond(sol.jacobian).max(),
    ]


def evaluate():
    import csv
    import io

    import design
    import geometry as g

    sample = candidates(320000)
    rows = np.vstack([screen(v) for v in np.array_split(sample, 90)])
    print("Random draws / kinematically screened", len(sample), len(rows))
    # Retain the R4 rail bolt pattern and 53 mm rod gauge in the final lattice.
    # This avoids new saddles and longer studs. Lowering the bar by 6 mm is
    # the last available position with a nominal 2 mm rear connector gap.
    grid = np.array(
        list(
            product(
                range(37, 43),
                [53],
                [63],
                [46],
                range(64, 73),
                range(39, 47),
                range(45, 50),
                [4, 6],
            )
        )
    )
    initial = screen(grid)
    shortlist = initial[
        (initial[:, 11] < 22) & (initial[:, 12] < 63) & (initial[:, 8] < 18)
    ]
    print("Local grid / feasible / refined", len(grid), len(initial), len(shortlist))
    parts = design.old.bodies(design.build())
    rows = np.array([refine(v, parts) for v in shortlist])
    # Pareto order on the two force cases, crank torques, speed and height.
    costs = rows[:, [8, 9, 10, 11, 12, 4]]
    best = [not np.any((costs <= v).all(1) & (costs < v).any(1)) for v in costs]
    chosen = [
        g.CRANK,
        g.ROD,
        -g.MOTOR[0, 0],
        g.MOTOR[0, 1],
        g.DROP,
        -g.LUG[0, 0],
        g.LUG[0, 1],
        g.BAR_DROP,
    ]
    chosen_mask = (rows[:, :8] == chosen).all(1)
    assert chosen_mask.sum() == 1
    print("Selected", rows[chosen_mask].round(5), "Pareto", np.array(best)[chosen_mask])
    table = io.StringIO()
    out = csv.writer(table, lineterminator="\n")
    out.writerow(
        [
            *(v + "_mm" for v in NAMES),
            "rod_N",
            "crank_Nm",
            "rod_50g_N",
            "crank_50g_Nm",
            "rpm",
            "pin_deg",
            "N_per_Nm",
            "condition",
            "pareto",
            "built",
        ]
    )
    for row, pareto, chosen in zip(rows, best, chosen_mask, strict=True):
        out.writerow(
            [
                *map(int, row[:8]),
                *[f"{v:.5f}" for v in row[8:]],
                int(pareto),
                int(chosen),
            ]
        )
    return table.getvalue()


if __name__ == "__main__":
    import argparse

    import geometry

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    table = evaluate()
    path = geometry.HERE / "candidates.csv"
    if parser.parse_args().write:
        path.write_text(table)
    else:
        assert path.read_text() == table
