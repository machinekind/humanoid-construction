"""Locate first mechanical contact, link toggles, an unpowered drop and a jam."""

from itertools import product

import numpy as np

import design
import geometry as g

# isort: split
import effort
import fit
import motion


def limits(items):
    items = {i.name: i for i in items}
    stops = [
        (["YawStop", "YawPillar"], ["Link111", "Link114"]),
        (["LeftPostStop", "RightPostStop"], ["Gimbal"]),
        (["Reaction"], ["Gimbal"]),
    ]
    result = []
    for axis, (static, moving) in enumerate(stops):

        def distance(angle, axis=axis, static=static, moving=moving):
            q = np.eye(3)[axis] * angle
            # The stop pairs have serial coordinates, independent of the cranks.
            t = g.frames(*q)

            def solid(key):
                i = items[key]
                return design.moved(i.shape, design.old.placement(t[i.group]))

            return min(
                solid(a).distToShape(solid(b))[0] for a, b in product(static, moving)
            )

        output = []
        for a in motion.LIMITS[axis]:
            b = a + np.sign(a) * (9 if axis == 0 else 2.6)
            gap = distance(a)
            assert gap > 0.02 and distance(b) < 1e-6, (axis, a, gap, b, distance(b))
            for _ in range(10):
                mid = (a + b) / 2
                if distance(mid) > 1e-6:
                    a = mid
                else:
                    b = mid
            print(
                "Stop",
                axis,
                "contact deg",
                round(b, 3),
                "gap mm",
                round(gap, 3),
                flush=True,
            )
            output.append(a)
        result.append(output)
    return np.array(result)


def faults(parts, angles):
    p, r = np.mgrid[
        angles[1, 0] : angles[1, 1] : 121j, angles[2, 0] : angles[2, 1] : 81j
    ]
    for err in [-0.125, 0, 0.125]:
        s = g.solve(p, r, g.ROD + err)
        print(
            "At stops, length error",
            err,
            "N/Nm",
            s.force_per_nm.max(),
            "socket tilt",
            s.misalignment.max(),
            "bottom ball Z",
            s.tips[..., 2].min() + g.PIVOT[2],
        )
    s = g.solve(*np.mgrid[-15:40.1:0.25, -15:15.1:0.25])
    ratio = s.force_per_nm.max()
    print(
        "Blocked crank N at 0.5/0.8/3 Nm",
        np.array([0.5, 0.8, 3]) * ratio,
        "Nm at 20 N",
        20 / ratio,
    )
    # Solve the constrained case. One output locks, while the other moves one
    # degree. Even a small differential error changes both body angles.
    for offset in ([1.0, 0.0], [0.0, 1.0]):
        print(
            "Single-crank displacement",
            offset,
            motion.forward(g.solve(0, 0).angles + offset, g.solve),
        )
    # Power loss from a forward nod, roll and yaw held. Integrate in sqrt(angle)
    # coordinates to remove the rest singularity at the first time step.
    u = (np.arange(1000) + 0.5) / 1000
    q = 5 + (angles[1, 1] - 5) * u**2

    def potential(p):
        return (
            effort.G
            / 1000
            * sum(
                parts[k].mass * (r @ parts[k].centre + t)[..., 2]
                for k, (r, t) in g.frames(0, p, 0).items()
            )
        )

    energy = potential(5) - potential(q)
    assert (energy > 0).all()
    inertia = effort.dynamics(parts, (np.zeros_like(q), q, np.zeros_like(q)), g.frames)[
        1
    ][..., 1, 1]
    rate = np.sqrt(2 * energy / inertia)
    time = (np.radians(angles[1, 1] - 5) * 2 * u / rate).mean()
    work = potential(5) - potential(angles[1, 1])
    print(
        "Frictionless pitch drop s, rad/s, J, mean N over .5 mm",
        time,
        rate[-1],
        work,
        work / 0.0005,
    )
    print(
        "Brake distance at 10 ms and design decelerations, deg",
        np.degrees(0.01 * effort.SPEED + effort.SPEED**2 / (2 * effort.ACCEL)),
    )


if __name__ == "__main__":
    items = design.build()
    angles = limits(items)
    faults(design.old.bodies(items), angles)
    fit.sockets(
        items,
        g.solve,
        g.frames,
        g.PIVOT,
        g.SHAFT,
        g.ROD,
        extra=angles[1:],
        spins=(-10, -5, 0, 5, 10),
    )
