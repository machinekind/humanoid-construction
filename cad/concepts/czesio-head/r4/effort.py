"""Recompute R3 and R4 under the same translation, drag and acceleration budgets."""

import argparse
import csv
import io

import numpy as np

from model import HERE, App, bodies, build, loads, placement
from motion import LIMITS, frames, rotation, solve

G, ACCEL, DRAG = loads.G, loads.ACCEL, loads.DRAG
SPEED = np.radians([90, 60, 45])


def matrices(parts, angles, frames=frames):
    """COM Jacobians and angular velocities in body axes per unit joint speed."""
    h = 1e-4
    q = np.array(np.broadcast_arrays(*angles))
    steps = np.eye(3).reshape((3, 3) + (1,) * (q.ndim - 1)) * h
    current = frames(*q)
    neighbours = [(frames(*(q + d)), frames(*(q - d))) for d in steps]
    for name, (r, t) in current.items():
        if name == "Base":
            continue
        body = parts[name]
        linear = []
        angular = []
        for plus, minus in neighbours:
            rp, tp = plus[name]
            rm, tm = minus[name]
            dr = (rp - rm) / (2 * np.radians(h))
            linear.append((dr @ body.centre + (tp - tm) / (2 * np.radians(h))) / 1000)
            spin = r.swapaxes(-1, -2) @ dr
            angular.append(spin[..., [2, 0, 1], [1, 2, 0]])
        yield body, np.stack(linear, axis=-2), np.stack(angular, axis=-2)


def dynamics(parts, angles, frames=frames):
    gradient = 0
    inertia = 0
    for b, v, w in matrices(parts, angles, frames):
        gradient += b.mass * v
        inertia += b.mass * (v @ v.swapaxes(-1, -2)) + w @ (
            b.inertia / 1e6
        ) @ w.swapaxes(-1, -2)
    return gradient, inertia


def mapping(solution):
    size = solution.angles.shape[:-1]
    result = np.broadcast_to(np.eye(3), size + (3, 3)).copy()
    result[..., 1:, 1:] = np.linalg.inv(solution.jacobian).swapaxes(-1, -2)
    return result


def efforts(gradient, inertia, sol):
    """Motor order Z, left, right. Bound each direction after torque mapping."""
    inv = mapping(sol)
    weights = G * (inv @ gradient)
    gravity = abs(weights[..., 2])
    horizontal = np.linalg.norm(weights[..., :2], axis=-1)
    movement = gravity + abs(inv @ inertia) @ ACCEL + abs(inv) @ DRAG
    both = movement + 0.5 * (gravity + horizontal)
    return {
        "hold": gravity,
        "move": movement,
        "both": both,
        "rod_N": both[..., 1:] * sol.force_per_nm,
        "joint_hold": G * abs(gradient[..., 2]),
    }


def dynamics_with_rates(parts, angles, frames=frames, solve=solve):
    """Bound speed-dependent terms by summing absolute Christoffel coefficients."""
    q = np.array(np.broadcast_arrays(*angles))
    h = 0.005
    derivatives = []
    for step in np.eye(3).reshape((3, 3) + (1,) * (q.ndim - 1)) * h:
        derivatives.append(
            (
                dynamics(parts, q + step, frames)[1]
                - dynamics(parts, q - step, frames)[1]
            )
            / (2 * np.radians(h))
        )
    # dM[...,i,j,k] = partial M_ij / partial q_k, all angles in radians.
    dm = np.stack(derivatives, axis=-1)
    gamma = 0.5 * (dm + dm.swapaxes(-1, -2) - np.moveaxis(dm, -1, -3))
    sol = solve(*angles[1:])
    mapped = np.einsum("...ai,...ijk->...ajk", mapping(sol), gamma)
    bound = abs(mapped) @ SPEED @ SPEED
    results = efforts(*dynamics(parts, angles, frames), sol)
    demand = results["both"] + bound
    return {
        "velocity": bound,
        "loaded": demand,
        "loaded_rod_N": demand[..., 1:] * sol.force_per_nm,
    }


def peak(results):
    return {k: np.max(v.reshape(-1, v.shape[-1]), axis=0) for k, v in results.items()}


def rate_peaks(parts):
    grid = np.mgrid[-60:61:10, -15:40.1:2.5, -15:15.1:2.5]
    return peak(dynamics_with_rates(parts, grid))


def sensitivity(parts):
    """Vary the rotating group without changing the order or the nominal joint loads."""
    head = parts["Camera"]
    variants = {}
    for grams in (50, 100):
        extra = loads.Body(grams / 1000, np.array([-50.0, 0.0, 60.0]), np.zeros((3, 3)))
        variants[f"{grams} g aft"] = loads.combine([head, extra])
    for shift in (-5, 5):
        variants[f"centre X {shift:+d} mm"] = head._replace(
            centre=head.centre + [shift, 0, 0]
        )
    for name, body in variants.items():
        case = rate_peaks({**parts, "Camera": body})
        force = case["loaded_rod_N"].max()
        print(name, "Z, left, right Nm", case["loaded"], "rod N", force)


def report(parts):
    p, r = loads.poses()
    sol = solve(p, r)
    peaks = {}
    for y in range(-60, 61, 10):
        g, m = dynamics(parts, (y, p, r))
        values = efforts(g, m, sol)
        for key, v in peak(values).items():
            peaks[key] = np.maximum(peaks.get(key, 0), v)
        assert np.linalg.eigvalsh(m).min() > 0
    for k, v in peaks.items():
        print(k, v)
    for k, v in efforts(*dynamics(parts, (0, 0, 0)), solve(0, 0)).items():
        print("neutral", k, v)
    rates = rate_peaks(parts)
    assert rates["loaded"].max() < 0.8 and rates["loaded_rod_N"].max() < 20
    for k, v in rates.items():
        print(k, v)
    print("R4 inertia", dynamics(parts, (0, 0, 0))[1])
    # Check parallel-axis inertia and static work independently of the speed Jacobian.
    t = parts["Camera"]
    np.testing.assert_allclose(
        dynamics(parts, (0, 0, 0))[1][0, 0],
        (t.inertia + t.mass * loads.transfer(t.centre))[2, 2] / 1e6,
        atol=1e-10,
    )
    q = np.array([40.0, 18.0, -10.0])
    grad, mass_matrix = dynamics(parts, q)

    def potential(q):
        return (
            G
            * sum(
                b.mass * (r @ b.centre + t)[2]
                for key, (r, t) in frames(*q).items()
                for b in [parts[key]]
            )
            / 1000
        )

    delta = np.eye(3) * 0.0005
    numeric = np.array(
        [
            (potential(q + d) - potential(q - d)) / (2 * np.radians(0.0005))
            for d in delta
        ]
    )
    np.testing.assert_allclose(G * grad[:, 2], numeric, atol=1e-7)
    sol = solve(*q[1:])
    motor_speed = np.r_[SPEED[0], sol.jacobian @ SPEED[1:]]
    torque = mass_matrix @ ACCEL + numeric
    np.testing.assert_allclose(motor_speed @ (mapping(sol) @ torque), SPEED @ torque)
    assert peaks["both"].max() < 0.8 and peaks["rod_N"].max() < 20
    return peaks, rates


def reference():
    doc = App.openDocument(str(loads.CAD / "assemblies/Head.FCStd"))
    try:
        parts = loads.weigh(doc)
        p, r = loads.poses()
        _, g, m = loads.dynamics(parts, p, r)
        results = efforts(g, m, loads.solve(p, r))
        r3 = loads.loads(parts, p, r)
        for key, source in (
            ("hold", "steady"),
            ("move", "crank"),
            ("both", "both"),
            ("rod_N", "rod_N"),
        ):
            np.testing.assert_allclose(
                results[key][..., -2:].max(axis=-1), r3[source], atol=1e-8
            )
        np.testing.assert_allclose(results["both"][..., 0], r3["yaw"], atol=1e-8)
        for k, v in peak(results).items():
            print("R3", k, v)
        return parts, peak(results)
    finally:
        App.closeDocument(doc.Name)


def orientations(old, new):
    """Match the full orientation including optical roll, not the pupil position."""
    y, p, r = np.mgrid[-60:61:10, -15:41:5, -15:16:5].reshape(3, -1)
    target = rotation(y, 2) @ rotation(p, 1) @ rotation(r, 0)
    # Decompose R_y R_x R_z on the small-roll branch.
    q = np.degrees(
        [
            np.arctan2(target[:, 1, 0], target[:, 1, 1]),
            np.arctan2(target[:, 0, 2], target[:, 2, 2]),
            -np.arcsin(target[:, 1, 2]),
        ]
    )
    lo, hi = np.array(LIMITS).T
    matched = ((q.T >= lo - 1e-9) & (q.T <= hi + 1e-9)).all(axis=1)
    print(
        "Matched orientations",
        matched.sum(),
        "of",
        len(y),
        "corner",
        q[:, (y == 60) & (p == 40) & (r == 0)].ravel(),
    )
    actual = frames(60, 40, 0)["Camera"][0][:, 0]
    print("Same commands, R4 depression", np.degrees(-np.arcsin(actual[2])))
    level = q[:, r == 0].T
    q = q[:, matched]
    np.testing.assert_allclose(frames(*q)["Camera"][0], target[matched], atol=1e-9)
    _, g, m = loads.dynamics(old, p[matched], r[matched])
    before = efforts(g, m, loads.solve(p[matched], r[matched]))
    after = efforts(*dynamics(new, q), solve(*q[1:]))
    print("Matched hold", peak(before)["hold"], peak(after)["hold"])
    # Optical roll is a free variable if only the gaze ray matters.
    rays = target[r == 0, :, 0]
    free = np.radians(np.arange(-15.0, 15.01, 0.25))[:, None]
    yaw = np.arcsin(rays[:, 1] / np.cos(free))
    pitch = np.arctan2(-rays[:, 2], rays[:, 0]) + np.arctan2(
        np.sin(free) * np.sin(yaw), np.cos(yaw)
    )
    angles = np.degrees(np.stack(np.broadcast_arrays(yaw, pitch, free), axis=-1))
    # Also admit the exact zero-bank solution between sampled rolls.
    angles = np.concatenate((level[None, :, :], angles))
    feasible = ((angles >= lo - 1e-9) & (angles <= hi + 1e-9)).all(axis=-1)
    reached = feasible.any(axis=0)
    print(
        "Gaze only",
        reached.sum(),
        "of",
        len(rays),
        "missing yaw and pitch",
        np.stack([y[r == 0], p[r == 0]], axis=-1)[~reached],
    )
    y4, p4, r4 = np.moveaxis(angles, -1, 0)
    attitude = rotation(p4, 1) @ rotation(r4, 0) @ rotation(y4, 2)
    bank = np.degrees(np.arctan2(attitude[..., 2, 1], attitude[..., 2, 2]))
    best = np.where(feasible, abs(bank), np.inf).argmin(axis=0)
    index = best, np.arange(len(rays))
    selected = angles[index]
    np.testing.assert_allclose(
        frames(*selected[reached].T)["Camera"][0][..., 0], rays[reached], atol=1e-9
    )
    a, e = y[r == 0], p[r == 0]
    _, g, m = loads.dynamics(old, e, e * 0)
    previous = efforts(g, m, loads.solve(e, e * 0))
    poses = selected[reached].T
    current = efforts(*dynamics(new, poses), solve(*poses[1:]))
    table = io.StringIO()
    out = csv.writer(table, lineterminator="\n")
    labels = [
        f"{v}_{case}_{axis}_Nm"
        for v in ("R3", "R4")
        for case in ("hold", "both")
        for axis in ("Z", "left", "right")
    ]
    out.writerow(
        [
            "azimuth_deg",
            "down_deg",
            "R4_status",
            "R4_yaw_deg",
            "R4_pitch_deg",
            "R4_roll_deg",
            "image_roll_deg",
            *labels,
        ]
    )

    def fields(values, i):
        return [f"{v:.5f}" for case in ("hold", "both") for v in values[case][i]]

    j = 0
    for i, ok in enumerate(reached):
        if ok:
            roll = bank[index][i]
            status = "level" if abs(roll) < 1e-7 else "banked"
            out.writerow(
                [
                    a[i],
                    e[i],
                    status,
                    *[f"{v:.5f}" for v in (*selected[i], roll)],
                    *fields(previous, i),
                    *fields(current, j),
                ]
            )
            j += 1
        else:
            out.writerow(
                [a[i], e[i], "outside", *([""] * 4), *fields(previous, i), *([""] * 6)]
            )
    return int(matched.sum()), int(reached.sum()), table.getvalue()


def supports(parts, rates, solve=solve, radius=38.0, rod_length=53.0):
    """Upper bound screen. Treat a single torque pin as an unbalanced side load."""
    head = parts["Camera"]
    offset = np.linalg.norm(head.centre[:2]) / 1000
    w = SPEED.sum()
    alpha = ACCEL.sum() + sum(SPEED[i] * SPEED[j] for i, j in [(0, 1), (0, 2), (1, 2)])
    a = (alpha + w * w) * np.linalg.norm(head.centre) / 1000
    tilt = np.arccos(np.cos(np.radians(40)) * np.cos(np.radians(15)))
    axial = head.mass * (G * np.hypot(1.5, 0.5) + a)
    radial = head.mass * (G * (1.5 * np.sin(tilt) + 0.5 * np.cos(tilt)) + a)
    moment = (
        radial * abs(head.centre[2] - 0.6) / 1000
        + axial * offset
        + np.linalg.eigvalsh(head.inertia).max() * (alpha + w * w) / 1e6
    )
    pin = rates["loaded"][0] / 0.007
    reaction = (radial + pin) / 2 + (moment + pin * 0.0226) / 0.0228
    print(
        "Axial, radial, bending, single-pin force, radial per bearing",
        axial,
        radial,
        moment,
        pin,
        reaction,
    )
    print(
        "Upper M3 nominal bending MPa",
        32 * rates["loaded_rod_N"].max() * 5.5 / (np.pi * 2.39**3),
    )
    print("Pin pressure MPa", pin / 16)
    p, r = loads.poses()
    sol = solve(p, r)
    side = abs(sol.lugs[..., 1] - sol.tips[..., 1]).max() / rod_length
    force = rates["loaded_rod_N"].max()
    print(
        "Crank rod contribution: radial N, axial N, overturning Nm",
        force,
        force * side,
        force * (0.003 + radius / 1000 * side),
    )
    print(
        "Single pin stall force N",
        3 / 0.007,
        "crank stall proxy N",
        3 * sol.force_per_nm.max(),
    )
    print("Crank torque at 20 N proxy, Nm", 20 / sol.force_per_nm.max())
    return axial, radial, moment, reaction


def comparison():
    old, previous = reference()
    new = bodies(build())
    current, rates = report(new)
    matched, gazes, gaze_table = orientations(old, new)
    supports(new, rates)
    sensitivity(new)
    data = io.StringIO()
    out = csv.writer(data, lineterminator="\n")
    out.writerow(["measure", "unit", "R3", "R4", "R4_minus_R3"])

    def row(name, unit, before, after):
        out.writerow(
            [name, unit, *[f"{a:.6f}" for a in (before, after, after - before)]]
        )

    def total(parts):
        return sum(v.mass for v in parts.values())

    row("Installed before wiring", "kg", total(old), total(new))
    row(
        "All moving groups",
        "kg",
        total(old) - old["Bridge"].mass,
        total(new) - new["Base"].mass,
    )
    row("Yaw payload", "kg", total(old) - old["Bridge"].mass, new["Camera"].mass)
    row("Roll payload", "kg", old["Face"].mass, new["Camera"].mass + new["Tilt"].mass)
    row(
        "Pitch payload including gimbal",
        "kg",
        old["Face"].mass + old["Cross"].mass,
        new["Camera"].mass + new["Tilt"].mass + new["Pitch"].mass,
    )
    old_inertia = loads.dynamics(old, 0, 0)[2]
    new_inertia = dynamics(new, (0, 0, 0))[1]
    for i, axis in enumerate(("Yaw", "Pitch", "Roll")):
        row(axis + " neutral inertia", "kg m^2", old_inertia[i, i], new_inertia[i, i])
        row(
            axis + " joint gravity",
            "Nm",
            previous["joint_hold"][i],
            current["joint_hold"][i],
        )
    for key in ["hold", "move", "both"]:
        for i, motor in enumerate(("Z", "Left", "Right")):
            row(motor + " " + key, "Nm", previous[key][i], current[key][i])
    row("Rod proxy, both", "N", previous["rod_N"].max(), current["rod_N"].max())
    p, r = loads.poses()

    def rpm(sol):
        return (abs(sol.jacobian) @ [60.0, 45.0]).max() / 6

    row("Crank speed", "rpm", rpm(loads.solve(p, r)), rpm(solve(p, r)))
    row("Z speed", "rpm", 15.0, 15.0)
    row("R3 orientation sample in range", "poses", 1092, matched)
    row("R3 gaze sample in range", "rays", 156, gazes)
    body = loads.combine(
        [loads.located(new[k], placement(t)) for k, t in frames(0, 0, 0).items()]
    )
    print("Neutral centre", body.centre)
    return {"comparison.csv": data.getvalue(), "gaze.csv": gaze_table}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    for name, table in comparison().items():
        path = HERE / name
        if args.write:
            path.write_text(table, encoding="utf-8")
        else:
            assert path.read_text(encoding="utf-8") == table, f"Regenerate {name}"
