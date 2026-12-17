"""Fit a constant-length Ethernet service loop, with clamped end tangents."""

from itertools import pairwise, product
from math import comb

import numpy as np
from scipy.optimize import minimize

from neck import BOOT, GUIDE, LIMITS, PIVOT, rotation

FREE_LENGTH = 370.0
OD = 6.4
UNIFORMITY_WEIGHT = 2.0


def basis(n, t):
    i = np.arange(n + 1)
    return [comb(n, j) for j in i] * t[:, None] ** i * (1 - t[:, None]) ** (n - i)


def matrices(t):
    return (
        basis(5, t),
        basis(4, t) @ np.diff(np.eye(6), axis=0) * 5,
        basis(3, t) @ np.diff(np.eye(6), 2, axis=0) * 20,
    )


def norm(x):
    return np.linalg.norm(x, axis=-1)


# The length constraint uses Gauss quadrature. Curvature includes both ends.
_nodes, _weights = np.polynomial.legendre.leggauss(32)
_, SPEED, _ = matrices((_nodes + 1) / 2)
_, V, A = matrices(np.linspace(0, 1, 65))
POS, TANGENT, ACC = matrices(np.linspace(0, 1, 401))


def route(yaw, pitch, roll):
    """Quintic Bézier with two adjustable tangent lengths and two free poles."""
    R = rotation(yaw, pitch, roll)
    a, u = PIVOT + R @ BOOT, -R[:, 0]
    b, v = GUIDE, np.array([1.0, 0.0, 0.0])

    # Optimise in units of 100 mm. Minimise a smooth approximation to peak
    # curvature. This is a geometric feasibility test, not a cable material law.
    def poles(x):
        return np.stack((a, a + u * x[0], x[2:5], x[5:8], b - v * x[1], b))

    def grad(g):
        return np.r_[g[1] @ u, -g[4] @ v, g[2], g[3]] * 100

    def length(x):
        dp = SPEED @ poles(100 * x)
        speed = norm(dp)
        return (_weights @ speed / 2 - FREE_LENGTH) / 100, grad(
            SPEED.T @ (dp * (_weights / speed)[:, None])
        ) / 200

    def cost(x):
        c = poles(100 * x)
        d, dd = V @ c, A @ c
        w = np.cross(d, dd)
        d2, w2 = norm(d) ** 2, norm(w) ** 2
        k2 = 60**2 * w2 / d2**3
        f = np.mean(k2**5) ** 0.2
        scale = (k2 / f) ** 4 / len(k2)
        dw = w * (2 * scale * 60**2 / d2**3)[:, None]
        dv = np.cross(dd, dw) - d * (6 * scale * k2 / d2)[:, None]
        # Limit non-uniform parameter speed to stay on the same loop branch
        # through successive poses.
        speed = np.sqrt(d2)
        scale = speed / FREE_LENGTH - 1
        dv += (
            d
            * (2 * UNIFORMITY_WEIGHT * scale / (len(d) * speed * FREE_LENGTH))[:, None]
        )
        return f + UNIFORMITY_WEIGHT * np.mean(scale**2), grad(
            V.T @ dv + A.T @ np.cross(dw, d)
        )

    seed = np.r_[75.0, 60.0, a + u * 200 + [0, 0, -12], b - v * 140 + [0, 0, 20]] / 100
    result = minimize(
        cost,
        seed,
        method="SLSQP",
        jac=True,
        bounds=[(0.25, 1.15)] * 2 + [(None, None)] * 6,
        constraints={
            "type": "eq",
            "fun": lambda x: length(x)[0],
            "jac": lambda x: length(x)[1],
        },
        options={"maxiter": 150, "ftol": 1e-9},
    )
    if not result.success:
        raise ValueError(f"{yaw, pitch, roll}: {result.message}")
    return poles(result.x * 100)


def evaluate(q):
    c = route(*q)
    path, dp, ddp = POS @ c, TANGENT @ c, ACC @ c
    length = norm(np.diff(path, axis=0)).sum()
    assert abs(length - FREE_LENGTH) < 0.02
    radius = norm(dp) ** 3 / np.maximum(norm(np.cross(dp, ddp)), 1e-12)
    # Parallel transport the head's up vector along the cable to the fixed
    # ferrule. The residual rotation there estimates total twist, not local strain.
    normal = rotation(*q)[:, 2].copy()
    tangents = dp / norm(dp)[:, None]
    for prev, t in pairwise(tangents):
        normal -= (normal @ t) / (1 + prev @ t) * (prev + t)
    return radius.min(), np.degrees(np.arctan2(normal[1], normal[2])), path


def grid():
    return product(
        np.linspace(*LIMITS[0], 13), np.linspace(*LIMITS[1], 12), [-15, 0, 15]
    )


def transitions():
    """Track material stations along two yaw sweeps and one nod."""
    worst = 0.0
    for i, base in [(0, [0, -15, -15]), (0, [0, -15, 15]), (1, [10, 0, 15])]:
        previous = None
        lo, hi = LIMITS[i]
        for a in np.arange(lo, hi + 0.1, 0.5):
            q = list(base)
            q[i] = a
            path = POS @ route(*q)
            distances = np.r_[0, norm(np.diff(path, axis=0)).cumsum()]
            stations = np.array(
                [
                    np.interp(np.linspace(0, FREE_LENGTH, 101), distances, c)
                    for c in path.T
                ]
            ).T
            if previous is not None:
                worst = max(worst, norm(stations - previous).max())
            previous = stations
    print(f"Largest sampled station displacement in a half-degree step: {worst:.2f} mm")
    assert worst < 4


def check():
    zero = evaluate((0, 0, 0))[1]
    stats = []
    for q in grid():
        radius, angle, pts = evaluate(q)
        twist = (angle - zero + 180) % 360 - 180
        stats.append(
            [*q, radius, twist, pts[:, 0].min(), abs(pts[:, 1]).max(), pts[:, 2].max()]
        )
    values = np.array(stats)
    print(
        f"{len(stats)} poses, yaw / pitch / roll, min radius, twist, min X, max |Y|, max Z"
    )
    for idx, sign in [(3, 1), (4, 1), (4, -1), (5, 1), (6, -1), (7, -1)]:
        print(values[np.argmin(sign * values[:, idx])].round(2))
    assert values[:, 3].min() >= 60
    print("Neutral poles (mm)", route(0, 0, 0).round(5))
    transitions()


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose", nargs=3, type=float, metavar=("YAW", "PITCH", "ROLL"))
    args = parser.parse_args()
    if args.pose:
        if any(
            not low <= value <= high
            for value, (low, high) in zip(args.pose, LIMITS, strict=True)
        ):
            parser.error(f"Pose outside {LIMITS}")
        print(json.dumps({"degrees": args.pose, "poles": route(*args.pose).tolist()}))
    else:
        check()
