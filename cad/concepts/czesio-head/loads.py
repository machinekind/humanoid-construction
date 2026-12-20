"""Estimate group inertias, bearing loads and linkage efforts from the native assembly."""

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import NamedTuple

import numpy as np

CAD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CAD.parent / "tools"))
from check_parts import App, freecad_module

freecad_module("AssemblyApp")
freecad_module("JointObject")
from neck import DECK, PIVOT, ROD, SHAFT, poses, solve
from placement import frames

G = 9.81
DRIVE = 0.150
CAMERA = 0.674
BEARING = np.array([0, 0, 15.5])
# Angular acceleration and dry drag budgets in yaw, pitch, roll order.
ACCEL = np.array([6.0, 6.0, 5.0])
DRAG = np.array([0.12, 0.08, 0.05])


class Body(NamedTuple):
    mass: float
    centre: np.ndarray  # mm
    inertia: np.ndarray  # kg mm² at the centre, in parent axes


def matrix(rotation):
    return np.array(rotation.toMatrix().A).reshape(4, 4)[:3, :3]


def transfer(delta):
    return np.eye(3) * np.dot(delta, delta) - np.outer(delta, delta)


def combine(items):
    mass = sum(b.mass for b in items)
    centre = sum(b.mass * b.centre for b in items) / mass
    return Body(
        mass,
        centre,
        sum(b.inertia + b.mass * transfer(b.centre - centre) for b in items),
    )


def located(body, pose):
    r = matrix(pose.Rotation)
    return Body(body.mass, r @ body.centre + pose.Base[:], r @ body.inertia @ r.T)


def component(obj):
    """Treat sealed devices as mass envelopes. Do not assign metal density to a casing."""
    if obj.PartNumber == "DM-J3507-2EC":
        side = (3 * 23**2 + 37.9**2) / 12
        return Body(
            DRIVE, np.array([0, 0, -18.95]), DRIVE * np.diag([side, side, 23**2 / 2])
        )
    if obj.PartNumber == "OAK-4-D-Wide":
        dims = np.square([67.3, 144.8, 42.5])
        return Body(
            CAMERA,
            np.array([14.28, 0, 21.25]),
            CAMERA * np.diag(dims.sum() - dims) / 12,
        )
    shape = obj.Shape
    density = getattr(obj, "NominalDensity", 7.8) * 1e-6
    if obj.PartNumber == "THK-RAU6008":
        density = obj.CatalogueMass.getValueAs("kg").Value / shape.Volume
    solids = []
    for solid in shape.Solids:
        inertia = np.asarray(solid.MatrixOfInertia.A).reshape(4, 4)[:3, :3]
        solids.append(
            Body(
                density * solid.Volume,
                np.array(solid.CenterOfGravity[:]),
                inertia * density,
            )
        )
    return combine(solids)


def weigh(doc):
    groups = {name: [] for name in frames(0, 0, 0)}
    cache = {}
    for name in groups:
        for link in doc.getObject(name).Group:
            if link.TypeId != "App::Link" or link.LinkedObject.Name == "Rotor":
                continue
            obj = link.LinkedObject
            if obj.PartNumber not in cache:
                cache[obj.PartNumber] = component(obj)
            body = located(cache[obj.PartNumber], link.Placement)
            if link.Name == "YawBearing":
                # Approximate the rotating share of the unitised ring by half its mass.
                body = Body(body.mass / 2, body.centre, body.inertia / 2)
                groups["Deck"].append(body._replace(centre=body.centre - [0, 0, DECK]))
            groups[name].append(body)
    return {k: combine(v) for k, v in groups.items()}


def installed(parts, angles=(0, 0, 0)):
    return combine(
        [located(parts[name], pose) for name, pose in frames(*angles).items()]
    )


def rotate(angle, axis):
    a = np.broadcast_to(np.eye(3), angle.shape + (3, 3)).copy()
    i, j = (axis + 1) % 3, (axis + 2) % 3
    a[..., i, i] = a[..., j, j] = np.cos(angle)
    a[..., i, j] = -np.sin(angle)
    a[..., j, i] = np.sin(angle)
    return a


def transforms(pitch, roll):
    """Vectorised rigid groups in the yaw frame, relative to the bearing centre."""
    p, r = np.broadcast_arrays(np.radians(pitch), np.radians(roll))
    sol = solve(pitch, roll)
    pivot = PIVOT - BEARING
    cross = rotate(p, 1)
    yield "Deck", rotate(p * 0, 1), [0, 0, DECK - BEARING[2]]
    yield "Cross", cross, pivot
    yield "Face", cross @ rotate(r, 0), pivot
    for i, side in enumerate(("Left", "Right")):
        yield (
            side + "Drive",
            rotate(-np.radians(sol.angles[..., i]), 1),
            pivot + SHAFT[i],
        )
        z = (sol.lugs[..., i, :] - sol.tips[..., i, :]) / ROD
        x = np.cross([0, 1, 0], z)
        x /= np.linalg.norm(x, axis=-1, keepdims=True)
        yield (
            side + "Rod",
            np.stack((x, np.cross(z, x), z), axis=-1),
            pivot + sol.tips[..., i, :],
        )


def dynamics(parts, pitch, roll):
    """Kinetic energy matrix via COM and angular Jacobians, in kg m²."""
    h = 1e-4
    states = [
        transforms(pitch + a, roll + b)
        for a, b in [(0, 0), (h, 0), (-h, 0), (0, h), (0, -h)]
    ]
    first = 0
    gradient = 0
    inertia = 0
    for (name, r, t), (_, rp, tp), (_, rm, tm), (_, sp, up), (_, sm, um) in zip(
        *states, strict=True
    ):
        body = parts[name]
        point = r @ body.centre + t
        first += body.mass * point
        dr = np.stack(
            (
                np.cross([0, 0, 1], r, axisb=-2, axisc=-2),
                (rp - rm) / (2 * np.radians(h)),
                (sp - sm) / (2 * np.radians(h)),
            ),
            axis=-3,
        )
        v = dr @ body.centre
        v[..., 0, :] = np.cross([0, 0, 1], point)
        v[..., 1, :] += (np.asarray(tp) - tm) / (2 * np.radians(h))
        v[..., 2, :] += (np.asarray(up) - um) / (2 * np.radians(h))
        gradient += body.mass * v
        rt = r.swapaxes(-1, -2)
        spin = rt[..., None, :, :] @ dr
        w = spin[..., [2, 0, 1], [1, 2, 0]]
        inertia += body.mass * (v @ v.swapaxes(-1, -2)) + w @ body.inertia @ w.swapaxes(
            -1, -2
        )
    return first / 1000, gradient / 1000, inertia / 1e6


def loads(parts, pitch, roll):
    moment, jac, inertia = dynamics(parts, pitch, roll)
    jt = np.linalg.inv(solve(pitch, roll).jacobian).swapaxes(-1, -2)
    effort = G * (jt @ jac[..., 1:, :])
    steady = abs(effort[..., 2])
    lateral = np.linalg.norm(effort[..., :2], axis=-1)
    allowance = abs(jt @ inertia[..., 1:, :]) @ ACCEL + abs(jt) @ DRAG[1:]
    moving = steady + allowance
    both = moving + 0.5 * (steady + lateral)
    bend = G * np.linalg.norm(moment[..., :2], axis=-1)
    return {
        "pitch": G * abs(jac[..., 1, 2]),
        "roll": G * abs(jac[..., 2, 2]),
        "bending": bend,
        "lateral_bending": bend + 0.5 * G * abs(moment[..., 2]),
        "combined_bending": 1.5 * bend + 0.5 * G * abs(moment[..., 2]),
        "yaw": abs(inertia[..., 0, :]) @ ACCEL + DRAG[0] + 0.5 * bend,
        "steady": steady.max(axis=-1),
        "crank": moving.max(axis=-1),
        "vertical": (moving + 0.5 * steady).max(axis=-1),
        "lateral_crank": (moving + 0.5 * lateral).max(axis=-1),
        "both": both.max(axis=-1),
        "rod_N": (solve(pitch, roll).force_per_nm * both).max(axis=-1),
    }


def frozen_link(parts, angles):
    """Return one fixed-link inertial snapshot for a 23-action torso model."""
    body = installed(parts, angles)
    root = ET.Element("robot", name="czesio_head_fixture")
    ET.SubElement(root, "link", name="torso_link")
    joint = ET.SubElement(root, "joint", name="head_mount", type="fixed")
    ET.SubElement(joint, "parent", link="torso_link")
    ET.SubElement(joint, "child", link="head_locked")
    ET.SubElement(joint, "origin", xyz="0 0 0.237175861")
    link = ET.SubElement(root, "link", name="head_locked")
    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "mass", value=f"{body.mass:.8f}")
    ET.SubElement(
        inertial, "origin", xyz=" ".join(f"{v:.9f}" for v in body.centre / 1000)
    )
    ET.SubElement(
        inertial,
        "inertia",
        **{
            "i" + a + b: f"{body.inertia[i, j] / 1e6:.10f}"
            for i, a in enumerate("xyz")
            for j, b in enumerate("xyz")
            if j >= i
        },
    )
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def articulated(parts):
    """MJCF subtree for gait sensitivity. Hold the crank/rod masses on the deck."""
    neutral = frames(0, 0, 0)
    platform = combine(
        [
            located(v, neutral[k])
            for k, v in parts.items()
            if k not in ("Face", "Bridge", "Cross")
        ]
    )

    def vector(v):
        return " ".join(f"{x:.11g}" for x in v)

    def segment(parent, name, origin, body, axis=None, limits=None):
        attrs = dict(name="neck_" + name, pos=vector(origin))
        node = (
            ET.Element("body", **attrs)
            if parent is None
            else ET.SubElement(parent, "body", **attrs)
        )
        inertia = body.inertia / 1e6
        ET.SubElement(
            node,
            "inertial",
            mass=f"{body.mass:.11g}",
            pos=vector(body.centre / 1000),
            fullinertia=vector(inertia[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]),
        )
        if axis:
            ET.SubElement(
                node,
                "joint",
                name="neck_" + name,
                type="hinge",
                axis=axis,
                limited="true",
                range=vector(np.radians(limits)),
                damping="0",
                armature="0",
                frictionloss="0",
            )
        return node

    from neck import LIMITS

    base = segment(None, "base", [0, 0, 0.237175861], parts["Bridge"])
    yaw = segment(base, "yaw", [0, 0, 0], platform, "0 0 1", LIMITS[0])
    pitch = segment(yaw, "pitch", PIVOT / 1000, parts["Cross"], "0 1 0", LIMITS[1])
    segment(pitch, "roll", [0, 0, 0], parts["Face"], "1 0 0", LIMITS[2])
    ET.indent(base)
    return ET.tostring(base, encoding="unicode") + "\n"


def sensitivity(parts):
    """Move one mass at a time. This does not resize the mount or change the IK."""
    p, r = poses()
    moment, jac, _ = dynamics(parts, p, r)
    jt = np.linalg.inv(solve(p, r).jacobian).swapaxes(-1, -2)
    hold = jac[..., 1:, 2] * G

    def bend(m):
        return G * np.linalg.norm(m[..., :2], axis=-1).max()

    def peak(v):
        return abs(jt @ v[..., None]).max()

    rate, bias = np.polyfit(np.radians(p).flatten(), -hold[..., 0].flatten(), 1)
    spring = hold.copy()
    spring[..., 0] += rate * np.radians(p) + bias
    print(
        f"Pitch spring {rate:.4f} Nm/rad, {bias:.4f} Nm preload, crank {peak(spring):.4f} Nm"
    )
    rotation = rotate(np.radians(p), 1) @ rotate(np.radians(r), 0)
    for setback, drop in [(5, 0), (10, 0), (15, 0), (20, 0), (10, 5)]:
        dx, dz = (10 - setback) / 1000, -drop / 1000
        offset = rotation @ np.array([dx, 0, dz])
        effort = hold.copy()
        effort[..., 0] -= G * CAMERA * offset[..., 0]
        effort[..., 1] -= (
            G * CAMERA * dz * np.cos(np.radians(p)) * np.sin(np.radians(r))
        )
        print(
            f"Camera setback {setback}, drop {drop} mm, bending {bend(moment + CAMERA * offset):.4f}, crank {peak(effort):.4f} Nm"
        )
    for x in [-65, -58, -55, -50, -45]:
        shifted = moment.copy()
        shifted[..., 0] += 2 * DRIVE * (x - SHAFT[0, 0] - PIVOT[0]) / 1000
        print(f"Rear cases at {x} mm, bending {bend(shifted):.4f} Nm")
    p, r = np.mgrid[-17.5:43.001:0.25, -17.9:17.91:0.25]
    first, _, inertia = dynamics(parts, p, r)
    speed = np.radians([90, 60, 45])
    print("Overtravel potential swing (J)", np.ptp(first[..., 2]) * G)
    print("Kinetic bound (J)", (abs(inertia) @ speed @ speed).max() / 2)
    print("Overtravel force per Nm", solve(p, r).force_per_nm.max())


def check(parts):
    mass = sum(v.mass for k, v in parts.items() if k != "Bridge")
    print("Moving kg, axial N", mass, mass * G)
    print("Installed", installed(parts))
    print("Face", parts["Face"])
    for angles in [(0, 0, 0), (-60, -15, 15), (30, 18, -12), (60, 40, 15)]:
        poses3 = frames(*angles)
        moment, _, inertia = dynamics(parts, *angles[1:])
        if not any(angles):
            print("Centre from bearing, mm", moment * 1000 / mass)
            print("Neutral inertia, kg m²", inertia)
        expected = combine(
            [located(parts[k], v) for k, v in poses3.items() if k != "Bridge"]
        )
        np.testing.assert_allclose(
            matrix(poses3["Deck"].Rotation) @ moment,
            mass * (expected.centre - BEARING) / 1000,
            atol=1e-8,
        )
        np.testing.assert_allclose(
            inertia[0, 0],
            (expected.inertia + mass * transfer(expected.centre))[2, 2] / 1e6,
            atol=1e-8,
        )
    p, r = poses()
    results = loads(parts, p, r)
    for k, v in results.items():
        i = np.unravel_index(v.argmax(), v.shape)
        print(f"{k:20} neutral {v[60, 60]:.4f} max {v[i]:.4f} at {p[i]:g}, {r[i]:g}")
    assert results["rod_N"].max() < 20  # Stay within the saddle working load screen.
    assert results["steady"].max() < 0.4
    for k in ("yaw", "crank", "vertical", "lateral_crank", "both"):
        assert results[k].max() < 0.8, k


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--urdf", type=Path)
    cli.add_argument("--mjcf", type=Path)
    cli.add_argument("--solids", type=Path)
    cli.add_argument("--sensitivity", action="store_true")
    cli.add_argument(
        "--angles",
        type=float,
        nargs=3,
        default=[0, 0, 0],
        metavar=("YAW", "PITCH", "ROLL"),
    )
    args = cli.parse_args()
    head = App.openDocument(str(CAD / "assemblies/Head.FCStd"))
    try:
        parts = weigh(head)
        check(parts)
        if args.sensitivity:
            sensitivity(parts)
        if args.solids:
            args.solids.mkdir(parents=True, exist_ok=True)
            for name, link in (
                ("Fork", head.LeftFork),
                ("Saddle", head.LeftSaddle),
                ("Bridge", head.BridgePlate),
                ("MotorPlate", head.FaceMount),
                ("Ring", head.Ring),
            ):
                part = link.LinkedObject
                part.Shape.exportBrep(str(args.solids / f"Neck-{name}.brep"))
        if args.mjcf:
            args.mjcf.write_text(articulated(parts), encoding="utf-8")
        if args.urdf:
            args.urdf.write_text(frozen_link(parts, args.angles), encoding="utf-8")
    finally:
        App.closeDocument(head.Name)
