"""Cross-check R4 and R5 bounds with time-domain rigid-body reactions."""

import argparse
import csv
import io

import numpy as np

import design
import geometry as g

# isort: split
import effort
import model
import motion

RATED = 0.8
CRANK_GOAL = 0.5
ROD_GOAL = 16.0


def payload(parts, grams, offset=0):
    body = parts["Camera"]
    head = model.loads.combine(
        [
            body._replace(centre=body.centre + [offset, 0.0, 0.0]),
            model.loads.Body(
                grams / 1000, np.array([-50.0, 0.0, 60.0]), np.zeros((3, 3))
            ),
        ]
    )
    return {**parts, "Camera": head}


def time_series(parts, k):
    """Newton-Euler using the COM and angular Jacobians as virtual displacements."""
    t = np.linspace(0, 10 * np.pi, 6284, endpoint=False)
    dt = t[1]
    omega = np.array([1.6, 2.0, 2.6])[:, None]
    amp = np.array([50, 24, 12])[:, None]
    phase = omega * t + np.array([0, 0, 0.4])[:, None]
    q = amp * np.sin(phase) + np.array([0, 12, 0])[:, None]
    speed = np.radians(amp * omega * np.cos(phase))

    def diff(a):
        return (np.roll(a, -1, axis=0) - np.roll(a, 1, axis=0)) / (2 * dt)

    def mv(a, b):
        return np.einsum("...ij,...j->...i", a, b)

    # Torso acceleration in the fixed frame, in addition to the gravity reaction.
    base = effort.G * np.stack(
        [0.5 * np.sin(2 * t), 0.5 * np.cos(2 * t), 1 + 0.5 * np.cos(4 * t)], -1
    )
    sol = k.solve(*q[1:])
    transform = effort.mapping(sol)
    tau = mv(transform, np.sign(speed.T) * effort.DRAG)
    frames = k.frames(*q)
    cranks = np.zeros((len(t), 2))
    link = {}
    for b, v, w in effort.matrices(parts, q, k.frames):
        name = next(key for key, body in parts.items() if b is body)
        velocity = np.einsum("tij,it->tj", v, speed)
        angular = np.einsum("tij,it->tj", w, speed)
        force = b.mass * (base + diff(velocity))
        momentum = angular @ (b.inertia / 1e6)
        couple = diff(momentum) + np.cross(angular, momentum)
        mapped = mv(transform, mv(v, force) + mv(w, couple))
        tau += mapped
        if name.endswith("Drive"):
            cranks += mapped[:, 1:]
        if name.endswith("Rod"):
            link[name] = (force, mv(frames[name][0], couple))
    # Resolve actual ball resultants. The link is symmetric. The small torque
    # about the stud axis from prescribed clocking is omitted at the ball seats.
    reactions = []
    for index, name in enumerate(("LeftRod", "RightRod")):
        force, moment = link[name]
        u = frames[name][0][:, :, 2]
        side = 0.5 * (force - (force * u).sum(1)[:, None] * u) - np.cross(moment, u) / (
            k.ROD * 0.001
        )
        a = np.radians(sol.angles[:, index])
        tangent = (
            k.CRANK
            * 0.001
            * np.stack([-np.sin(a), np.zeros_like(a), np.cos(a)], axis=-1)
        )
        axial = (tau[:, 1 + index] - cranks[:, index] - (tangent * side).sum(1)) / (
            tangent * u
        ).sum(1)
        at_tip = side + axial[:, None] * u
        at_lug = force - at_tip
        np.testing.assert_allclose(
            (at_tip * tangent).sum(1), tau[:, 1 + index] - cranks[:, index], atol=1e-8
        )
        reactions.extend(
            [np.linalg.norm(at_tip, axis=-1), np.linalg.norm(at_lug, axis=-1)]
        )
    return (
        np.max(abs(tau), axis=0),
        np.sqrt(np.mean(tau**2, axis=0)),
        np.max(reactions, axis=1),
    )


def report(name, parts, k, *, port=None):
    data = {}

    def write(label, unit, v):
        data[label, unit] = float(v)

    def motors(label, v):
        for axis, x in zip(("Yaw", "Left", "Right"), v, strict=True):
            write(axis + " " + label, "Nm", x)

    neutral = model.loads.combine(
        [
            model.loads.located(b, model.placement(k.frames(0, 0, 0)[key]))
            for key, b in parts.items()
        ]
    )
    write("Unwired mass", "kg", neutral.mass)
    write("Neutral COM height", "mm", neutral.centre[2])
    write("Moving mass", "kg", neutral.mass - parts["Base"].mass)
    total = 0.0
    for key, axis in zip(("Camera", "Tilt", "Pitch"), ("Z", "X", "Y"), strict=True):
        total += parts[key].mass
        write("Payload " + axis, "kg", total)
    for axis, value in zip(
        "ZYX", effort.dynamics(parts, (0, 0, 0), k.frames)[1].diagonal(), strict=True
    ):
        write("Neutral inertia " + axis, "kg m^2", value)
    p, r = model.loads.poses()
    sol = k.solve(p, r)
    write("Peak crank speed", "rpm", (abs(sol.jacobian) @ [60, 45]).max() / 6)
    bounds = {}
    for y in range(-60, 61, 10):
        dyn = effort.dynamics(parts, (y, p, r), k.frames)
        assert np.linalg.eigvalsh(dyn[1]).min() > 0
        for key, v in effort.peak(effort.efforts(*dyn, sol)).items():
            bounds[key] = np.maximum(bounds.get(key, 0), v)
    for key in ("hold", "move", "both"):
        motors(key, bounds[key])
    write("Rod estimate both", "N", max(bounds["rod_N"]))
    grid = np.mgrid[-60:61:10, -15:40.1:2.5, -15:15.1:2.5]
    sol = k.solve(*grid[1:])
    # Optional 0.5 N extra tether pull at the nominal M12 socket, any direction.
    if port is None:
        port = np.array([-28.89, 18.38, 52.81 - (g.BAR_DROP if k is g else 0)])
    dummy = parts["Camera"]._replace(centre=port)
    j = next(
        v
        for b, v, w in effort.matrices({**parts, "Camera": dummy}, grid, k.frames)
        if b is dummy
    )
    arm = np.linalg.norm(effort.mapping(sol) @ j, axis=-1)
    for grams, dx in ((0, 0), (50, 0), (100, 0), (50, -5), (50, 5)):
        head = payload(parts, grams, dx)
        values = effort.dynamics_with_rates(head, grid, k.frames, k.solve)
        case = f"rates {grams}g offset {dx}mm"
        peak = effort.peak(values)
        motors(case, peak["loaded"])
        write("Rod " + case, "N", peak["loaded_rod_N"].max())
        if not grams:
            print(name)
            effort.supports(parts, peak, k.solve, k.CRANK, k.ROD)
            assert max(peak["loaded"]) < RATED
        if grams == 50 and dx == 0:
            # Maximum extra pull for every direction, pose and both lower drives.
            # A zero budget means the unloaded tether already misses a goal.
            demand = values["loaded"][..., 1:]
            for label, budget in (
                ("crank", CRANK_GOAL),
                ("rod", ROD_GOAL / sol.force_per_nm),
            ):
                margin = (budget - demand) / arm[..., 1:]
                limit = max(0.0, margin.min())
                write(f"Extra pull at {label} goal 50g", "N", limit)
                if limit:
                    ratio = (demand + limit * arm[..., 1:]) / budget
                    np.testing.assert_allclose(ratio.max(), 1)
        if grams == 50:
            tension = values["loaded"] + 0.5 * arm
            motors(case + " + tether", tension.reshape(-1, 3).max(axis=0))
            write(
                "Rod " + case + " + tether",
                "N",
                (tension[..., 1:] * sol.force_per_nm).max(),
            )
    maximum, rms, reactions = time_series(payload(parts, 50), k)
    motors("scan peak 50g", maximum)
    motors("scan RMS 50g", rms)
    # Copper loss proxy with a constant torque/current ratio and resistance.
    # Seconds with equivalent I²t at rated torque over 30 minutes.
    for label, torque in (("hold 0g", bounds["hold"]), ("scan 50g", rms)):
        for axis, value in zip(("Yaw", "Left", "Right"), torque, strict=True):
            write(
                f"{axis} rated loss equivalent {label}",
                "s",
                1800 * (value / RATED) ** 2,
            )
    for key, u in zip(
        ["left lower", "left upper", "right lower", "right upper"],
        reactions,
        strict=True,
    ):
        write("Ball " + key + " scan 50g", "N", u)
    return data


def comparison():
    before = report("R4", model.bodies(model.build()), motion)
    after = report("R5", model.bodies(design.build()), g)
    stream = io.StringIO()
    table = csv.writer(stream, lineterminator="\n")
    table.writerow(["metric", "unit", "R4", "R5", "difference"])
    for key, v in before.items():
        table.writerow([*key, *[f"{a:.6f}" for a in (v, after[key], after[key] - v)]])
    return stream.getvalue()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    options = cli.parse_args()
    result = comparison()
    path = g.HERE / "comparison.csv"
    if options.write:
        path.write_text(result)
    else:
        assert result == path.read_text()
