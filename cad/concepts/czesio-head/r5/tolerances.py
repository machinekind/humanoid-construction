"""Seeded manufacturing sensitivity. Each draw is one assembly, not a measured yield."""

import numpy as np

import geometry as g


def study(scale=1.0, count=50000):
    rng = np.random.default_rng(5500)

    def pm(bound, sensitivity=1.0):
        return rng.uniform(-bound, bound, (count, 2)) * sensitivity

    # In-plane location relative to the axis, ground thickness and screw head radius.
    x = -2.45 + pm(0.1, scale)
    z = -11.47 + pm(0.1, scale)
    bottom = 7.5 + pm(0.05, scale)
    radius = 2.75 + pm(0.05, scale)
    centre = np.arctan2(-x, -z)
    contact = np.arccos((bottom + radius) / np.hypot(x, z))
    pitch_up = (centre - contact).max(axis=1)
    pitch_down = (centre + contact).min(axis=1)
    y = 42.25 + pm(0.10, scale)
    depth = 20 + pm(0.10, scale)
    roll = np.arccos(bottom / np.hypot(depth, y)) - np.arctan2(y, depth)
    print("errors scale", scale, "assemblies", count)
    for name, q, bound in (
        ("up", -pitch_up, 15),
        ("down", pitch_down, 40),
        ("roll", roll.min(1), 15),
    ):
        print(
            name,
            "min,p1,median,p99,max deg",
            np.percentile(np.degrees(q), [0, 1, 50, 99, 100]).round(3),
            "short",
            int((q < np.radians(bound)).sum()),
        )
    # Both critical corners. Coordinates reflect the right side into the left one.
    rod = g.ROD + pm(0.125)
    motor_x = g.MOTOR[0, 0] + pm(0.1)
    motor_y = g.MOTOR[0, 1] + pm(0.1)
    motor_z = g.MOTOR[0, 2] + pm(0.1)
    x_error = pm(0.10)
    ly = g.LUG[0, 1] + pm(0.10)
    lz = g.LUG[0, 2] + pm(0.10)
    crank = g.CRANK + pm(0.05)
    for setback in (39.0, 40.0, 41.0):
        lx = -setback + x_error

        def close(p, r, lx=lx):
            cp, sp = np.cos(p), np.sin(p)
            cr, sr = np.cos(r), np.sin(r)
            dx = cp * lx + sp * (sr * ly + cr * lz) - motor_x
            dy = cr * ly - sr * lz - motor_y
            dz = -sp * lx + cp * (sr * ly + cr * lz) - motor_z
            c = (dx * dx + dy * dy + dz * dz + crank**2 - rod**2) / (
                2 * crank * np.hypot(dx, dz)
            )
            return c, np.arctan2(dz, dx) - np.arccos(c.clip(-1, 1))

        cmd, alpha = close(np.radians(40), np.radians(15))
        stop, _ = close(pitch_down[:, None], roll)
        print(
            "setback",
            setback,
            "toggle before command / metal limits",
            *[np.any(abs(q) >= 1, axis=1).sum() for q in (cmd, stop)],
        )
        if setback == -g.LUG[0, 0]:
            deviation = abs(np.degrees(alpha) - g.solve(40, 15).angles[0])
            print(
                "combined corner max calibration shift deg",
                np.percentile(deviation.max(1), [50, 99, 100]),
            )
        # Clearance to the base at the opposite diagonal corner. Bound the rotating
        # lower eye by a 6.5 x 2.25 half-cylinder diagonal plus placement stack.
        _, low = close(pitch_up[:, None], -roll)
        gap = (
            43.5
            + motor_z
            - g.MOTOR[0, 2]
            + crank * np.sin(low)
            - 6
            - np.hypot(6.5, 2.25)
        )
        print("lower eye bound at stops mm", np.percentile(gap.min(1), [0, 1, 50]))


if __name__ == "__main__":
    study()
    study(0.25)
