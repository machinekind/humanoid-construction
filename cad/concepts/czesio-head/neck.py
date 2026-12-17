"""Czesio neck. Millimetres, degrees, left then right. Offline analysis only."""

from dataclasses import dataclass
from itertools import product

import numpy as np
from numpy import cos, sin

# Coordinates relative to the centre of the two rows on top of the torso.
DECK = 28.5
PIVOT = np.array([8.0, 0.0, 115.0])
EYES = np.array([54.0, 0.0, 44.0])  # Front lip at the housing centre
LIMITS = ((-60, 60), (-15, 40), (-15, 15))
SIDE = np.array([1.0, -1.0])  # Left, right
CRANK, ROD = 38.0, 53.0
# Flanges point outboard. Rod centres are 3 mm outboard of the flanges.
FLANGE_Y = 43.0 * SIDE
MOTOR = np.array([[-63.0, 46.0, -43.0], [-63.0, -46.0, -43.0]])
LUG = np.array([[-32.0, 46.0, 0.0], [-32.0, -46.0, 0.0]])
SHAFT = MOTOR.copy()
SHAFT[:, 1] = FLANGE_Y


def rotation(yaw, pitch, roll):
    y, p, r = np.radians([yaw, pitch, roll])
    return (
        np.array([[cos(y), -sin(y), 0], [sin(y), cos(y), 0], [0, 0, 1]])
        @ np.array([[cos(p), 0, sin(p)], [0, 1, 0], [-sin(p), 0, cos(p)]])
        @ np.array([[1, 0, 0], [0, cos(r), -sin(r)], [0, sin(r), cos(r)]])
    )


@dataclass
class Solution:
    angles: np.ndarray  # Degrees relative to forward horizontal, positive tip up
    jacobian: np.ndarray
    tips: np.ndarray
    lugs: np.ndarray
    force_per_nm: np.ndarray
    misalignment: np.ndarray


def solve(pitch, roll, *, rod_length=ROD):
    """Solve both rear cranks on the neutral branch, including the lateral offset."""
    p, r = np.broadcast_arrays(
        np.radians(pitch)[..., None], np.radians(roll)[..., None]
    )
    lx, ly, _ = LUG.T
    ax = lx * cos(p) + ly * sin(r) * sin(p)
    ay = ly * cos(r) + 0 * p
    az = -lx * sin(p) + ly * sin(r) * cos(p)
    lugs = np.stack((ax, ay, az), axis=-1)
    x, y, z = np.moveaxis(lugs - MOTOR, -1, 0)
    ratio = (x * x + y * y + z * z + CRANK**2 - rod_length**2) / (
        2 * CRANK * np.hypot(x, z)
    )
    if not np.all(np.abs(ratio) < 1):
        raise ValueError("Unreachable pose or crank toggle")
    a = np.arctan2(z, x) - np.arccos(ratio)
    tips = MOTOR + CRANK * np.stack((cos(a), np.zeros_like(a), sin(a)), axis=-1)
    dx, dy, dz = np.moveaxis(lugs - tips, -1, 0)

    # Differentiate |A-D|^2 = L^2. The denominator is (A-D) dot dD/da.
    lever = CRANK * (-dx * sin(a) + dz * cos(a))
    if np.any(lever < 1e-6):
        raise ValueError("Crank axis at dead centre")
    # Housing Y is the projection of the lower pin axis onto the plane
    # normal to the rod. Include clocking error relative to the upper pin.
    lateral = dx * sin(p) * sin(r) + dy * cos(r) + dz * cos(p) * sin(r)
    cosine = (cos(r) - dy * lateral / rod_length**2) / np.sqrt(
        1 - (dy / rod_length) ** 2
    )
    jp = (dx * az - dz * ax) / lever
    jr = ly * (dx * cos(r) * sin(p) - dy * sin(r) + dz * cos(p) * cos(r)) / lever
    return Solution(
        np.degrees(a),
        np.stack((jp, jr), axis=-1),
        tips,
        lugs,
        1000 * rod_length / lever,
        np.degrees(np.arccos(np.clip(cosine, -1, 1))),
    )


def poses():
    return np.mgrid[-15:40.01:0.25, -15:15.01:0.25]


def forward(angles, seed=(0.0, 0.0)):
    """Reconstruct pitch and roll from the two calibrated crank angles."""
    a = np.asarray(angles, dtype=float)
    if a.shape[-1:] != (2,) or not np.isfinite(a).all():
        raise ValueError("Expected two finite angles per sample")
    q = np.broadcast_to(np.asarray(seed, dtype=float), a.shape).copy()
    bounds = np.array(LIMITS[1:]).T
    if not np.isfinite(q).all() or (q < bounds[0]).any() or (q > bounds[1]).any():
        raise ValueError("Invalid pose seed")
    for _ in range(15):
        s = solve(q[..., 0], q[..., 1])
        residual = a - s.angles
        if abs(residual).max() < 1e-8:
            return q
        step = np.linalg.solve(s.jacobian, residual[..., None])[..., 0]
        q = np.clip(q + step, *bounds)
    raise ValueError("Inconsistent crank pair or pose outside the bench limits")


def gravity(pitch, roll, mass, x, z):
    """Holding torque (Nm) for a level base. COM in metres from the cross."""
    p, r = np.radians(pitch), np.radians(roll)
    return (
        -9.81
        * mass
        * np.stack((x * cos(p) + z * sin(p) * cos(r), z * cos(p) * sin(r)), axis=-1)
    )


def joint_pd(angles, rates, desired, kp, kd, hold, torque_limit, seed=(0.0, 0.0)):
    """Offline ankle-style mapping. Calibrated crank rates in rad/s, target in degrees."""
    values = np.asarray([angles, rates, desired, kp, kd, hold], dtype=float)
    if (
        values.shape != (6, 2)
        or not np.isfinite(values).all()
        or np.any(values[3:5] < 0)
    ):
        raise ValueError("Invalid joint parameters")
    if not np.isfinite(torque_limit) or torque_limit <= 0:
        raise ValueError("Expected a positive torque limit")
    if not all(lo <= angle <= hi for angle, (lo, hi) in zip(desired, LIMITS[1:])):
        raise ValueError("Target outside the bench limits")
    q = forward(angles, seed)
    j = solve(*q).jacobian
    dq = np.linalg.solve(j, rates)
    effort = np.multiply(kp, np.radians(desired - q)) - np.multiply(kd, dq) + hold
    pair = np.linalg.solve(j.T, effort)
    if abs(pair).max() > torque_limit:
        raise ValueError("Reject both crank targets on overload")
    return q, dq, pair


@dataclass
class PairGuard:
    """Offline, fail-together check. Recreate only after a deliberate reset."""

    max_age: float
    max_skew: float
    torque_limit: float
    force_limit: float
    fault: str = ""

    def __post_init__(self):
        if not all(
            np.isfinite(v) and v > 0
            for v in (self.max_age, self.max_skew, self.torque_limit, self.force_limit)
        ):
            raise ValueError("Expected finite positive pair limits")

    def evaluate(self, now, timestamps, healthy, *args, seed=(0.0, 0.0)):
        """Use a common monotonic clock in seconds. Return a complete pair or raise."""
        if self.fault:
            raise ValueError(self.fault)
        try:
            status = np.asarray(healthy)
            ages = float(now) - np.asarray(timestamps, dtype=float)
            if (
                status.shape != (2,)
                or status.dtype != np.dtype(bool)
                or not status.all()
            ):
                raise ValueError("Missing or faulted crank")
            if (
                ages.shape != (2,)
                or not np.isfinite(ages).all()
                or ages.min() < 0
                or ages.max() > self.max_age
                or np.ptp(ages) > self.max_skew
            ):
                raise ValueError("Stale or unsynchronised crank feedback")
            q, dq, effort = joint_pd(*args, torque_limit=self.torque_limit, seed=seed)
            if np.any(abs(effort) * solve(*q).force_per_nm > self.force_limit):
                raise ValueError("Rod force bound exceeded")
            return q, dq, effort
        except (ValueError, TypeError, np.linalg.LinAlgError) as error:
            self.fault = str(error) or "Invalid crank pair"
            raise ValueError(self.fault) from error


def check():
    pitch, roll = poses()
    s = solve(pitch, roll)
    j = s.jacobian
    np.testing.assert_allclose(
        np.linalg.norm(s.lugs - s.tips, axis=-1), ROD, atol=1e-9, rtol=0
    )
    np.testing.assert_allclose(
        forward(s.angles), np.stack((pitch, roll), axis=-1), atol=1e-7
    )
    h = 1e-4
    for i, (dp, dr) in enumerate([(h, 0), (0, h)]):
        numeric = (
            solve(pitch + dp, roll + dr).angles - solve(pitch - dp, roll - dr).angles
        ) / (2 * h)
        np.testing.assert_allclose(j[..., i], numeric, atol=1e-8)
    cond = np.linalg.cond(j).max()
    assert cond < 2 and abs(s.misalignment).max() < 20
    print(
        f"{pitch.size} poses, cond {cond:.3f}, neutral {solve(0, 0).angles}, "
        f"range {s.angles.min():.2f} to {s.angles.max():.2f} deg, "
        f"upper tilt {abs(s.misalignment).max():.2f} deg, "
        f"force {s.force_per_nm.max():.2f} N/Nm, "
        f"speed {(abs(j) @ [60.0, 45.0]).max() / 6:.2f} rpm"
    )
    # An M3x0.5 socket can be re-clocked by half a turn in the assembly jig.
    drift = condition = tilt = 0.0
    for errors in product((-0.125, 0.125), repeat=2):
        lengths = ROD + np.array(errors)
        trial = solve(pitch, roll, rod_length=lengths)
        closure = np.linalg.norm(trial.lugs - trial.tips, axis=-1)
        np.testing.assert_allclose(closure - lengths, 0, atol=1e-9)
        drift = max(drift, abs(trial.angles - s.angles).max())
        condition = max(condition, np.linalg.cond(trial.jacobian).max())
        tilt = max(tilt, trial.misalignment.max())
    print(
        f"Stud length ±0.125 mm: crank shift {drift:.3f} deg, cond {condition:.3f}, tilt {tilt:.3f} deg"
    )
    assert drift < 0.5 and condition < 2 and tilt < 20

    # Velocity and torque must preserve power, including a combined, asymmetric pose.
    case = solve(18, -12)
    w = case.jacobian @ np.array([0.25, -0.6])
    args = (case.angles, w, [21, -10], [2, 3], [0.2, 0.1], [-0.18, 0.05])
    q, dq, pair = joint_pd(*args, 0.8)
    np.testing.assert_allclose(q, [18, -12])
    np.testing.assert_allclose(dq, [0.25, -0.6])
    np.testing.assert_allclose(pair @ w, (np.radians([6, 6]) + [-0.23, 0.11]) @ dq)
    np.testing.assert_raises(ValueError, joint_pd, *args, 0.001)
    np.testing.assert_raises(ValueError, forward, [80, -50])
    np.testing.assert_raises(ValueError, forward, [np.nan, 1])
    np.testing.assert_raises(ValueError, forward, solve(41, 0).angles, (41, 0))
    valid = (1.0, [0.998, 0.999], [True, True])
    for times, health in [
        ([0.98, 0.999], [True, True]),
        ([0.996, 0.999], [True, True]),
        ([0.999, 0.999], [True, False]),
        ([1.001, 1.0], [True, True]),
    ]:
        guard = PairGuard(0.008, 0.002, 0.8, 20)
        np.testing.assert_allclose(guard.evaluate(*valid, *args)[2], pair)
        np.testing.assert_raises(ValueError, guard.evaluate, 1.0, times, health, *args)
        np.testing.assert_raises(ValueError, guard.evaluate, *valid, *args)
    limited = PairGuard(0.008, 0.002, 0.8, 0.01)
    np.testing.assert_raises(ValueError, limited.evaluate, *valid, *args)
    assert limited.fault == "Rod force bound exceeded"


if __name__ == "__main__":
    check()
