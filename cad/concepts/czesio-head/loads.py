"""Estimate flange loads and holding efforts from the linked working head."""

import sys
from pathlib import Path

import numpy as np

CAD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CAD.parent / "tools"))
from check_parts import App, freecad_module

freecad_module("AssemblyApp")
freecad_module("JointObject")
from neck import MOTOR, PIVOT, ROD, poses, rotation, solve
from placement import V, frames

G = 9.81
DRIVE = 0.150
CAMERA = 0.674
FLANGE = np.array([0, 0, 23])
# A sizing scenario. No motor commands or operating limits are set here.
EXTRA = np.array([0.152, 0.090])
YAW_ALLOWANCE = 0.020 * 6 + 0.12


def component(body):
    """Kilograms and local centre in mm. Each complete drive is counted once."""
    if body.Name == "Rotor":
        return 0.0, V()
    if body.PartNumber == "DM-J3507-2EC":
        return DRIVE, V(0, 0, -18.95)
    if body.PartNumber == "OAK-4-D-Wide":
        return CAMERA, V(14.28, 0, 21.25)
    if body.PartNumber.startswith(("SHCS-", "LowHead-")):
        density = 7.8
    else:
        density = body.NominalDensity  # g/cm³
    return density * body.Shape.Volume / 1e6, body.Shape.CenterOfGravity


def weigh(doc):
    """Mass and centre in each rigid group. Exclude the fixed bridge and its lead."""
    result = {}
    for name in frames(0, 0, 0):
        group = doc.getObject(name)
        total = 0.0
        moment = np.zeros(3)
        for link in group.Group:
            if link.TypeId == "App::Link":
                kg, point = component(link.LinkedObject)
                total += kg
                moment += kg * np.array(link.Placement.multVec(point)[:])
        result[name] = total, moment / total
    return result


def first_moment(parts, pitch, roll):
    """First moment about the yaw output, in kg m, with yaw factored out."""
    p, r = np.radians(np.broadcast_arrays(pitch, roll))
    sol = solve(pitch, roll)
    md, deck = parts["Deck"]
    mx, cross = parts["Cross"]
    np.testing.assert_allclose(cross, 0, atol=1e-5)
    mf, (x, y, z) = parts["Face"]
    h = y * np.sin(r) + z * np.cos(r)
    face = np.stack(
        (
            x * np.cos(p) + h * np.sin(p),
            y * np.cos(r) - z * np.sin(r),
            h * np.cos(p) - x * np.sin(p),
        ),
        axis=-1,
    )
    pivot = PIVOT - FLANGE
    moment = md * deck + mx * pivot + mf * (pivot + face)
    for i, side in enumerate(("Left", "Right")):
        m, (x, y, z) = parts[side + "Drive"]
        a = np.radians(sol.angles[..., i])
        crank = np.stack(
            (
                x * np.cos(a) - z * np.sin(a),
                np.full_like(a, y),
                x * np.sin(a) + z * np.cos(a),
            ),
            axis=-1,
        )
        shaft = MOTOR[i] + [0, (1 - 2 * i) * 18, 0]
        moment += m * (pivot + shaft + crank)
        m, centre = parts[side + "Rod"]
        np.testing.assert_allclose(centre, [0, 0, ROD / 2], atol=1e-5)
        moment += m * (pivot + 0.5 * (sol.tips[..., i, :] + sol.lugs[..., i, :]))
    return moment / 1000


def loads(parts, pitch, roll):
    m = first_moment(parts, pitch, roll)
    # Isolate the moved drive mass. All remaining masses and geometry stay fixed.
    offset = 2 * DRIVE * (-5 - MOTOR[0, 0]) / 1000
    before = G * np.hypot(m[..., 0] + offset, m[..., 1])
    bending = G * np.linalg.norm(m[..., :2], axis=-1)
    # Differentiate the first moments, including the two cranks and both rods.
    # Each column gives holding effort for one g of acceleration along an axis.
    h = 1e-4
    gradient = G * np.stack(
        [
            (
                first_moment(parts, pitch + dp, roll + dr)
                - first_moment(parts, pitch - dp, roll - dr)
            )
            / (2 * np.radians(h))
            for dp, dr in ((h, 0), (0, h))
        ],
        axis=-2,
    )
    hold = gradient[..., 2]
    s = solve(pitch, roll)
    jt = np.linalg.inv(s.jacobian).swapaxes(-1, -2)
    effort = jt @ gradient
    steady = abs(effort[..., 2])
    peak = steady + abs(jt) @ EXTRA
    lateral = peak + 0.5 * np.linalg.norm(effort[..., :2], axis=-1)
    return {
        "reference": before,
        "bending": bending,
        "lateral_bending": bending + 0.5 * G * m[..., 2],
        "yaw": YAW_ALLOWANCE + 0.5 * bending,
        "pitch": abs(hold[..., 0]),
        "roll": abs(hold[..., 1]),
        "steady": steady.max(axis=-1),
        "crank": peak.max(axis=-1),
        "lateral_crank": lateral.max(axis=-1),
        "vertical": (1.5 * steady + abs(jt) @ EXTRA).max(axis=-1),
        "rod_force": (s.force_per_nm * peak).max(axis=-1),
    }


def check(parts):
    total = sum(m for n, (m, _) in parts.items() if n != "Bridge")
    print(f"Moving mass {total:.4f} kg, axial force {G * total:.2f} N")
    print(f"Installed mass without wiring {total + parts['Bridge'][0]:.4f} kg")
    print("Moving centre from flange, mm", first_moment(parts, 0, 0) * 1000 / total)
    print("Face mass and centre from cross", parts["Face"])
    for angles in [(0, 0, 0), (-60, -15, 15), (30, 18, -12), (60, 40, 15)]:
        expected = np.zeros(3)
        for name, pose in frames(*angles).items():
            if name == "Bridge":
                continue
            mass, centre = parts[name]
            expected += mass * (np.array(pose.multVec(V(*centre))[:]) - FLANGE)
        actual = rotation(angles[0], 0, 0) @ first_moment(parts, *angles[1:])
        np.testing.assert_allclose(actual, expected / 1000, atol=1e-8)
    p, r = poses()
    results = loads(parts, p, r)
    print(
        "Nm except rod force in N. Columns are up, level, down, down with roll, maximum, pose."
    )
    for key, values in results.items():
        i = np.unravel_index(values.argmax(), values.shape)
        print(
            f"{key:18} {values[0, 60]:.4f} {values[60, 60]:.4f} {values[-1, 60]:.4f}"
            f" {values[-1, -1]:.4f} {values[i]:.4f} at {p[i]:g}, {r[i]:g}"
        )
    assert results["bending"].max() < results["reference"].max()
    for key in ("crank", "vertical", "lateral_crank", "yaw"):
        assert results[key].max() < 0.8


if __name__ == "__main__":
    head = App.openDocument(str(CAD / "assemblies/Head.FCStd"))
    try:
        check(weigh(head))
    finally:
        App.closeDocument(head.Name)
