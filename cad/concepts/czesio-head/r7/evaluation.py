"""Reproduce the common effort cases. Screen the actual R7 shaft and pin geometry."""

import argparse
import csv
import io
import sys
from collections import defaultdict
from contextlib import redirect_stdout

import numpy as np

import cassette
import head
import kinematics as g
import loom
from hardware import catalogue

sys.path.insert(0, str(g.HERE.parent / "r5"))
import effort
import model
import performance


def shaft_bounds(group, force):
    """Reaction at the yaw output face, including a pull at the actual M12 centre."""
    w = effort.SPEED
    alpha = effort.ACCEL.sum() + sum(w[i] * w[j] for i, j in [(0, 1), (0, 2), (1, 2)])
    factor = alpha + w.sum() ** 2
    a = factor * np.linalg.norm(group.centre) / 1000
    tilt = np.arccos(np.cos(np.radians(40)) * np.cos(np.radians(15)))
    axial = group.mass * (effort.G * np.hypot(1.5, 0.5) + a) + force
    radial = (
        group.mass * (effort.G * (1.5 * np.sin(tilt) + 0.5 * np.cos(tilt)) + a) + force
    )
    offset = np.linalg.norm(group.centre[:2])
    arm = np.linalg.norm(g.PORT - [0, 0, g.YAW_SEAT])
    bending = (
        (radial - force) * abs(group.centre[2] - g.YAW_SEAT)
        + (axial - force) * offset
        + force * arm
    ) / 1000
    bending += np.linalg.eigvalsh(group.inertia).max() * factor / 1e6
    return np.array([axial, radial, bending])


def comparison(parts):
    # Use only the shared rigid-body rows. The printed R4 bearing reaction assumes
    # a different journal and pin spacing and is inapplicable to this direct mount.
    with redirect_stdout(io.StringIO()):
        data = performance.report("R7", parts, g, port=g.PORT)
    text = io.StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow(["metric", "unit", "R6", "R7", "difference"])
    with (g.HERE.parent / "r6" / "comparison.csv").open() as reference:
        for row in csv.DictReader(reference):
            metric, unit = row["metric"], row["unit"]
            value = data.pop((metric, unit))
            before = float(row["R6"])
            table.writerow(
                [
                    metric,
                    unit,
                    row["R6"],
                    f"{value:.6f}",
                    f"{round(value, 6) - before:.6f}",
                ]
            )
    assert not data
    return text.getvalue()


def tether(parts, group, point, q, sol):
    """Worst motor forces per newton of pull at a body-fixed cable exit."""
    body = parts[group]._replace(centre=point)
    jacobian = next(
        v
        for b, v, _ in effort.matrices({**parts, group: body}, q, g.frames)
        if b is body
    )
    return np.linalg.norm(effort.mapping(sol) @ jacobian, axis=-1)


def paired_leads(parts, q, sol):
    # Independent directions. The yaw housing moves only in pitch and roll.
    motor = model.loads.Body(0.015, loom.MOTOR_EXIT, np.zeros((3, 3)))
    tilt = model.loads.combine([parts["Tilt"], motor])
    gain = tether(parts, "Camera", g.PORT, q, sol) + tether(
        parts, "Tilt", loom.MOTOR_EXIT, q, sol
    )
    for dx in (-5, 0, 5):
        kit = performance.payload({**parts, "Tilt": tilt}, 50, dx)
        load = effort.dynamics_with_rates(kit, q, g.frames, g.solve)["loaded"]
        full = load + 0.5 * gain
        peak = full.reshape(-1, 3).max(axis=0)
        rod = (full[..., 1:] * sol.force_per_nm).max()
        limit = performance.ROD_GOAL / sol.force_per_nm
        budget = ((limit - load[..., 1:]) / gain[..., 1:]).min()
        print(
            "Two leads, offset mm",
            dx,
            "motor Nm",
            peak,
            "rod N",
            rod,
            "equal pull N per lead at 16 N",
            budget,
        )


def reactions(parts):
    frames = g.frames(0, 0, 0)
    body = model.loads.combine(
        [model.loads.located(b, model.placement(frames[k])) for k, b in parts.items()]
    )
    print(
        "Neutral centre in mm, torso My in Nm",
        body.centre,
        body.mass * effort.G * body.centre[0] / 1000,
    )
    q = np.mgrid[-60:61:10, -15:40.1:2.5, -15:15.1:2.5]
    sol = g.solve(*q[1:])
    for grams, pull in ((0, 0), (50, 0.5)):
        payload = performance.payload(parts, grams)
        camera = payload["Camera"]
        print("Yaw group kg and centre mm", camera.mass, camera.centre)
        print(
            "Yaw face bounds, axial N, radial N, bending Nm", shaft_bounds(camera, pull)
        )
        load = effort.dynamics_with_rates(payload, q, g.frames, g.solve)["loaded"]
        load += pull * tether(payload, "Camera", g.PORT, q, sol)
        rod = load[..., 1:] * sol.force_per_nm
        case = np.unravel_index(rod.argmax(), rod.shape)
        force = rod.max()
        print(
            "Worst rod", force, "N at", q[(slice(None), *case[:-1])], "side", case[-1]
        )
        print("M3 root bending MPa at 5 mm", 32 * force * 5 / (np.pi * 2.39**3))
        side = abs(sol.lugs[..., 1] - sol.tips[..., 1]) / g.ROD
        print(
            "Lower flange, rod only, axial N and bending Nm",
            (rod * side).max(),
            (rod * (0.009 + g.CRANK * side / 1000)).max(),
        )
    paired_leads(parts, q, sol)
    p, r = model.loads.poses()
    sol = g.solve(p, r)
    print(
        "Rod force at 3 Nm and torque at 20 N",
        3 * sol.force_per_nm.max(),
        20 / sol.force_per_nm.max(),
    )
    # Pinned steel stud, conservative full ball spacing and a 2.39 mm thread root.
    print("Stud Euler load N", np.pi**2 * 200000 * np.pi * 2.39**4 / (64 * g.ROD**2))


def bill(items):
    with catalogue() as kit:
        cassette.vertical(kit)
        cassette.rear(kit)
    text = io.StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow(["module", "part", "quantity", "installed_g", "members"])
    for module, group in [("Head", items), ("Cassette", kit.items)]:
        rows = defaultdict(list)
        for i in group:
            code = i.part
            if code == "Output":
                code = "Output (included in drive)"
            elif code == "igubal-Ball":
                code = "igubal-Ball (part of KBRM-03)"
            rows[code].append(i)
        for code, members in sorted(rows.items()):
            grams = sum(i.body.mass for i in members) * 1000
            table.writerow(
                [
                    module,
                    code,
                    len(members),
                    f"{grams:.3f}",
                    " ".join(i.name for i in members),
                ]
            )
        print(
            module,
            len(group),
            "modelled items",
            sum(i.body.mass for i in group) * 1000,
            "g",
        )
    for k in ("Pi", "RBE"):
        table.writerow(["Cassette", k + " (reuse)", 1, "", k])
    return text.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    items = head.build()
    parts = model.bodies(items)
    reactions(parts)
    for name, value in [
        ("bom.csv", bill(items)),
        ("comparison.csv", comparison(parts)),
    ]:
        path = g.HERE / name
        if args.write:
            path.write_text(value)
        else:
            assert path.read_text() == value, name
