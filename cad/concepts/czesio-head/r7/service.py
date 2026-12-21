"""Straight assembly paths at neutral and tool access at the relevant build stage."""

from itertools import pairwise, product

import numpy as np

import cable
import cassette
import check
import kinematics as g
import loom
from hardware import SIDES

# isort: split
import fit
from model import App, Part, V, X, Y, Z, loads, pose


def insert(moving, fixed, direction, travel, increment=0.5):
    one, two = fit.mesh(moving), fit.mesh(fixed)
    for step in np.arange(0, travel + 0.001, increment):
        fit.transform(one, pose(*(step * direction)))
        assert not check.touches(one, two), step


def tools(items, d):
    geometry = {n: fit.mesh([s]) for n, s in d.items()}
    fasteners = [i for i in items if i.part.startswith("SHCS-")]
    for i in fasteners:
        # The lower hangers are separate during rear clamping. The feet are
        # secured before the hangers and the yaw bench before the optical unit.
        omit = {i.name}
        if "Rear" in i.name:
            opposite = "Left" if i.name.startswith("Right") else "Right"
            omit.update(k for k in d if k.startswith(opposite))
        if "Foot" in i.name:
            omit.update(["LeftCase", "RightCase"])
        if i.name.startswith("YawMount"):
            # Install on the loose saddle before fitting the trunnions.
            omit.add("Bridge")
        if i.name.startswith("YawClamp"):
            omit.add("Oak")
        if "CameraBolt" in i.name or i.name.endswith(("FrontRail", "BackRail")):
            continue  # The short access tools are checked in jammed().
        if i.name.startswith("Pi") and "Lid" not in i.name:
            omit.update(("PiLid", "PiLidBolt0", "PiLidBolt1"))
        if i.name.startswith("Rbe"):
            omit.update(n for n in d if not n.startswith("Rbe") and n != "CardFrame")
        shape = d[i.name]
        point = shape.Placement.Base
        axis = shape.Placement.Rotation.multVec(Z)
        rel = [v.Point - point for v in shape.Vertexes]
        head = max(p.dot(axis) for p in rel)
        tip = min(p.dot(axis) for p in rel)
        radius = max(p.cross(axis).Length for p in rel)
        for r, length in [
            (radius + 0.04, head - tip + 1),
            (2 if "M4" in i.part else 1.5, 45),
        ]:
            probe = Part.makeCylinder(r, length, point + axis * (head + 0.01), axis)
            mesh = fit.mesh([probe])
            for name, m in geometry.items():
                if name not in omit and check.touches(mesh, m):
                    assert fit.penetration(probe, d[name]) < 0.001, (i.name, name)
    print("Fasteners across staged and stalled checks", len(fasteners))


def jammed(items):
    # The rail fasteners come out with the face and guard in place. On the bench
    # a failed drive need not move to release the head, link pins or camera.
    probes = []
    for side, sign in SIDES:
        for end, x, y, direction in [("Front", 62.5, 20, X), ("Back", -62.5, 30, -X)]:
            p = V(x, sign * y, 8.81)
            probes.append(
                (
                    side + end + "Rail",
                    "Base",
                    [
                        Part.makeCylinder(3.55, 11, p),
                        Part.makeCylinder(2.2, 54, p + 5 * Z, direction),
                    ],
                )
            )
        p = V(-10, sign * 37.5, 29.99)
        probes.append(
            (
                side + "CameraBolt",
                "Camera",
                [
                    Part.makeCylinder(3.55, 8.5, p, -Z),
                    Part.makeCylinder(2.1, 70, p - 6 * Z, sign * Y),
                ],
            )
        )
        for end, host in [("Lower", side + "Drive"), ("Upper", "Tilt")]:
            name = side + end + "Bolt"
            axis = sign * Y
            p = next(i for i in items if i.name == name).shape.Placement.Base
            probes.append(
                (name, host, [Part.makeCylinder(2.8, 45, p + axis * 3.01, axis)])
            )
    # Cache each group once, splitting out the fasteners and removable skin.
    special = {name for name, _, _ in probes}
    shapes = {}
    group = {}
    for i in items:
        key = i.name if i.name in special else i.group
        if i.name == "Mask" or "Skin" in i.name:
            key = "Skin"
        shapes.setdefault(key, []).append(i.shape)
        group[key] = i.group
    meshes = {k: fit.mesh(v) for k, v in shapes.items()}
    checks = [(name, host, fit.mesh(s)) for name, host, s in probes]
    poses = list(
        product(range(-60, 61, 15), (-15, -5, 0, 10, 20, 30, 40), (-15, -7, 0, 7, 15))
    )
    for q in poses:
        loc = check.at(q)
        for k, m in meshes.items():
            fit.transform(m, loc[group[k]])
        for name, host, tool in checks:
            fit.transform(tool, loc[host])
            for k, body in meshes.items():
                if name == k or (k == "Skin" and name.endswith("CameraBolt")):
                    continue
                assert not check.touches(tool, body), (name, k, q)
    print("Stalled poses and tools", len(poses), len(checks))


def independent(items, boards, chest, d):
    kit = {
        i.name
        for i in items
        if i.name.startswith(("Pi", "Rbe"))
        or i.name.endswith("CardRail")
        or i.name == "CardFrame"
    }
    robot = list(chest.values())
    pi = check.envelope(boards["Pi"])
    # The cover comes out first. The Pi then lifts off its bosses to the rear.
    frame = [d["PiFrame"], d["PiWall0"], d["PiWall1"]]
    insert([fit.moved(d["PiLid"], pose(-0.1))], frame + [pi] + robot, -X, 60, 1)
    insert([fit.moved(boards["Pi"], pose(-0.1))], frame + robot, -X, 60, 1)
    for name, plug in cassette.plugs().items():
        axis = -Z if name == "PiPower" else -Y
        insert([plug], frame + [d["PiLid"]] + robot, axis, 30, 1)
    # Remove the tie and disconnect the one torso feed. Keep all three
    # motors plugged into the head loom. The camera cable is detached.
    fixed = robot + [d[n] for n in kit] + [pi, check.envelope(boards["RBE"])]
    obstacle = fit.mesh(fixed)
    moving = {}
    for group in g.frames(0, 0, 0):
        solids = [
            i.shape
            for i in items
            if i.group == group
            and i.name not in kit
            and i.name != "JumperTie"
            and not i.name.endswith("Rail")
        ]
        if group == "Base":
            solids.extend(loom.trunk().values())
            solids.extend(loom.motor_drop(side) for side, _ in SIDES)
        solids.extend(
            plug
            for name, (host, plug) in loom.boots().items()
            if host == group and name != "Camera"
        )
        moving[group] = fit.mesh(solids)
    course = list(product((-60, 0, 60), (-15, 0, 40), (-15, 0, 15)))
    loops = loom.routes(np.asarray(course))[0]["Yaw"]
    for q, line in zip(course, loops, strict=True):
        loc = check.at(q)
        probes = [cable.capsule(a, b, loom.RADII["Yaw"]) for a, b in pairwise(line)]
        starts = [obj.getTranslation().copy() for obj in probes]
        for z in range(91):
            for group, m in moving.items():
                fit.transform(m, pose(z=z + 0.1) * loc[group])
                assert not check.touches(m, obstacle), (q, group, z)
            for origin, probe in zip(starts, probes, strict=True):
                probe.setTranslation(origin + [0, 0, z + 0.1])
                assert not check.touches(probe, obstacle), (q, "YawLead", z)
    print("Vertical extraction with the connected motor loom at 27 stalled poses")
    # Bench service. Remove one link and both of its fasteners. The two
    # captive screws back off 6 mm through the bottom keyways before extraction.
    for side, _ in SIDES:
        cartridge = {
            i.name
            for i in items
            if i.group == side + "Drive"
            or i.name.startswith((side + "Mount", side + "Rear"))
            or i.name in (side + "Case", side + "Hanger")
        }
        link = {
            i.name
            for i in items
            if i.group == side + "Rod"
            or i.name.startswith((side + "Upper", side + "Lower"))
        }
        # Keep the crank locked at each stalled angle. Hold the gimbal
        # separately once the selected link has been disconnected.
        fixed_groups = {}
        drop_groups = {}
        for i in items:
            if i.name in kit | link or i.name == "JumperTie":
                continue
            if i.name in cartridge:
                offset = -6 if "Mount" in i.name else 0
                drop_groups.setdefault(i.group, []).append(
                    fit.moved(i.shape, pose(z=offset))
                )
            else:
                fixed_groups.setdefault(i.group, []).append(i.shape)
        fixed = {k: fit.mesh(v) for k, v in fixed_groups.items()}
        drop = {k: fit.mesh(v) for k, v in drop_groups.items()}
        for q in product((-60, 0, 60), (-15, 0, 40), (-15, 0, 15)):
            loc = check.at(q)
            for k, obj in fixed.items():
                fit.transform(obj, loc[k])
            for z in range(81):
                for k, obj in drop.items():
                    fit.transform(obj, pose(z=-z - 0.1) * loc[k])
                    for name, body in fixed.items():
                        assert not check.touches(obj, body), (q, side, k, z, name)
        print(side, "drive independent drop at 27 stalled poses")
    print("Cover, plugs, Pi and head extraction")


def guide_release(d):
    # Only the camera cable is removed through a slot. The motor chain
    # comes up with the bridge once the tie around the jumper is removed.
    guide = fit.mesh([d["CardFrame"]])
    course = list(product((-60, 0, 60), (-15, 0, 40), (-15, 0, 15)))
    paths, _ = loom.routes(np.asarray(course))
    for q, path in zip(course, paths["Camera"], strict=True):
        for a, b in pairwise(path[-8:]):
            probe = cable.capsule(a, b, loom.RADII["Camera"])
            origin = probe.getTranslation().copy()
            for step in np.arange(0, 12.01, 0.25):
                probe.setTranslation(origin - [step, 0, 0])
                assert not check.touches(probe, guide), (q, step)
    print("Local camera lead release at", len(course), "poses")


def jumper_access(d, boards, chest):
    # The arm envelopes fill the access gap. Use the installed arm solids
    # at rest and leave the jumper tie in place as the target.
    doc = App.openDocument(str(loads.CAD / "assemblies/Czesio.FCStd"))
    try:
        arms = [
            fit.moved(doc.getObject(n).Shape, pose(z=-1060))
            for n in ("Component018", "Component020")
        ]
    finally:
        App.closeDocument(doc.Name)
    bodies = d | boards | chest | loom.neutral()
    tie = bodies.pop("JumperTie")
    for sign in (-1, 1):
        axis = V(0.25, sign, 0).normalize()
        tool = Part.makeCylinder(5, 270, V(3, -2 * sign, -71), axis)
        # The probe ends immediately in front of the buckle.
        assert tool.distToShape(tie)[0] < 0.5
        probe = fit.mesh([tool])
        for shape in [*arms, *bodies.values()]:
            if shape.BoundBox.intersect(tool.BoundBox):
                assert not check.touches(probe, fit.mesh([shape])), (
                    sign,
                    shape.BoundBox,
                )
    print("Side access to the jumper tie with both arms lowered")


def stop_access(d, boards, chest):
    # Centre of the 38 mm emergency actuator on the rear panel.
    p = V(-95.21, -42.75, -65.675861)
    gauge = Part.makeCylinder(23, 60, p, -X)
    stop = chest["Chest/Component011"]
    assert abs(stop.BoundBox.XMin - p.x - 0.01) < 1e-4
    for name, part in (d | boards | chest | loom.neutral()).items():
        if gauge.BoundBox.intersect(part.BoundBox):
            assert fit.penetration(gauge, part) < 0.001, name
    for name in ("PiPower", "PiData"):
        print(
            name,
            "gap to emergency stop",
            round(cassette.plugs()[name].distToShape(stop)[0], 3),
        )
    print("Rear approach to emergency stop, diameter 46 mm")


def service(items, boards, chest):
    d = fit.world(items, (0, 0, 0), g.frames)
    guide_release(d)
    stop_access(d, boards, chest)
    jumper_access(d, boards, chest)
    tools(items, d)
    jammed(items)
    independent(items, boards, chest, d)
    insert(
        [d[n] for n in ["YawCase", "Yoke", *(f"YawMount{i}" for i in range(4))]],
        [d["Gimbal"]],
        -Z,
        47,
    )
    # The bench ends slide against the flat inside of both cheeks. Verify that
    # seating separately by volume, since FCL also reports tangency as contact.
    # Once the links are disconnected both tilt axes can be levelled.
    # Preserve a seized yaw angle while sliding the face off the bench.
    skin = fit.mesh([d["Mask"]])
    fixed = fit.mesh(
        [
            i.shape
            for i in items
            if i.group == "Camera"
            and i.name not in ("Mask", "Bench")
            and "Skin" not in i.name
        ]
    )
    for step in np.arange(0, 120.1, 0.5):
        fit.transform(skin, pose(x=step))
        assert not check.touches(skin, fixed), step
    rest = fit.mesh([d[i.name] for i in items if i.group != "Camera"])
    for yaw in range(-60, 61, 5):
        loc = check.at((yaw, 0, 0))["Camera"]
        for step in range(121):
            fit.transform(skin, loc * pose(x=step))
            assert not check.touches(skin, rest), (yaw, step)
    b = d["Bench"].optimalBoundingBox(False)
    assert b.YMax == 77 and b.YMin == -77
    for step in np.arange(0, 85, 5):
        a = fit.moved(d["Mask"], pose(step))
        assert fit.penetration(a, d["Bench"]) < 0.001, step
    insert(
        [fit.moved(d["NeckGuard"], pose(0.1))],
        [s for n, s in d.items() if "Guard" not in n],
        X,
        80,
    )
    print("Saddle insertion, front skin and collar removal")


if __name__ == "__main__":
    service(*check.installed())
