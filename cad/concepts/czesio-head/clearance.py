"""Check the native head, selected moving clearances and the recessed yaw installation."""

from itertools import combinations, product

import fcl
import numpy as np
from loads import CAD, App
from neck import LIMITS, PIVOT, ROD, SHAFT
from placement import V, frames, position


def mesh(shapes):
    vertices, faces = [], []
    for shape in shapes:
        vs, fs = shape.tessellate(0.11)
        faces.extend(np.asarray(fs) + len(vertices))
        vertices.extend(v[:] for v in vs)
    model = fcl.BVHModel()
    model.beginModel(len(faces), len(vertices))
    model.addSubModel(np.array(vertices), np.array(faces))
    model.endModel()
    return fcl.CollisionObject(model)


def transform(obj, pose):
    matrix = np.array(pose.toMatrix().A).reshape(4, 4)
    obj.setTransform(fcl.Transform(matrix[:3, :3], matrix[:3, 3]))


def check_layout(doc):
    """Measure the neutral neck including screw heads, in the yaw frame."""
    for drive in (doc.YawCase, doc.LeftCase, doc.RightCase):
        body = drive.LinkedObject
        if (
            body.RatedVoltage != "48 V"
            or drive.OrderCode != f"{body.PartNumber} (48 V)"
        ):
            raise ValueError(f"{drive.Name} has a different supply or order code")
    for i, side in enumerate(("Left", "Right")):
        case = doc.getObject(side + "Case")
        flange = doc.getObject(side + "Flange")
        output = doc.getObject(side + "Drive").Placement * flange.Placement
        housing = doc.Deck.Placement * case.Placement
        for mount in (housing, output):
            np.testing.assert_allclose(mount.Base[:], SHAFT[i] + PIVOT, atol=1e-5)
            if mount.Rotation.multVec(V(0, 0, 1)).y * (1 - 2 * i) < 0.99999:
                raise ValueError(f"{side} drive must face outwards")
    bounds = [
        group.Shape.optimalBoundingBox(False)
        for group in (
            doc.Deck,
            doc.LeftDrive,
            doc.RightDrive,
            doc.LeftRod,
            doc.RightRod,
        )
    ]
    width = max(b.YMax for b in bounds) - min(b.YMin for b in bounds)
    gap = doc.LeftCase.Shape.BoundBox.YMin - doc.RightCase.Shape.BoundBox.YMax
    assert width <= 116.01 and gap >= 10
    print(f"Neck width {width:.2f} mm, rear cover gap {gap:.2f} mm")


def check_pins(doc):
    """Check all four swivel centres, their grips and the installed stud."""
    for side in ("Left", "Right"):
        for member, joint, sign in [("Drive", "Lower", -1), ("Face", "Upper", 1)]:
            group = doc.Face if member == "Face" else doc.getObject(side + member)
            rod = doc.getObject(side + "Rod")
            socket = doc.getObject(side + joint + "Socket")
            target = (rod.Placement * socket.Placement).Base
            balls = []
            screws = []
            for link in group.Group:
                if link.TypeId != "App::Link":
                    continue
                part = getattr(link.LinkedObject, "PartNumber", "")
                pose = group.Placement * link.Placement
                if part == "igubal-Ball" and pose.Base.isEqual(target, 1e-5):
                    balls.append(link)
                if part == ("SHCS-M3x16" if sign > 0 else "SHCS-M3x12"):
                    grip = 5.5 if sign > 0 else 3
                    if pose.multVec(V(0, 0, -grip)).isEqual(target, 1e-5):
                        screws.append(link)
            if len(balls) != 1 or len(screws) != 1:
                raise ValueError(f"{side} {joint} ball centre or grip changed")
            if sign < 0:
                arm = doc.getObject(side + "Crank")
                local = arm.Placement.inverse() * screws[0].Placement
                if abs(local.multVec(V(0, 0, -12)).z) > 1e-5:
                    raise ValueError("Lower screw misses the full crank thickness")
        centre = doc.getObject(
            side + "Link"
        ).LinkedObject.Document.OppositeFrame.Placement.Base
        np.testing.assert_allclose(centre[:], [0, 0, ROD], atol=1e-6)

        stud = doc.getObject(side + "Link").Shape.optimalBoundingBox(False)
        lower = doc.getObject(side + "LowerSocket").Shape.optimalBoundingBox(False)
        upper = doc.getObject(side + "UpperSocket").Shape.optimalBoundingBox(False)
        np.testing.assert_allclose(
            [lower.ZMax - stud.ZMin, stud.ZMax - upper.ZMin], [7, 7], atol=1e-5
        )


def installed(group, part):
    """Locate a catalogue number in the torso frame, including group placement."""
    return [
        transformed(o.Shape, group.Placement)
        for o in group.Group
        if o.TypeId == "App::Link" and getattr(o.LinkedObject, "PartNumber", "") == part
    ]


def check_stack(doc):
    """Probe the actual steps and axial clearances in the neutral assembly."""
    import Part

    def section(link, radius, angle=0):
        a = np.radians(angle)
        point = V(radius * np.cos(a), radius * np.sin(a), 0)
        axis = Part.makeLine(point, point + V(0, 0, 36))
        body = transformed(link.Shape, link.getParentGeoFeatureGroup().Placement)
        return body.common(axis).optimalBoundingBox(False)

    for lower, upper, race, flange, angle in (
        (doc.Seat, doc.FaceMount, 31, 26, 0),
        (doc.Rim, doc.Ring, 36.5, 40.5, 22.5),
    ):
        bearing = section(doc.YawBearing, race)
        np.testing.assert_allclose(
            [
                section(lower, race).ZMax - bearing.ZMin,
                section(upper, race).ZMin - bearing.ZMax,
                section(upper, flange, angle).ZMin - section(lower, flange, angle).ZMax,
            ],
            [0, 0, 0.50],
            atol=1e-5,
        )

    for group, shaft, seats in (
        (doc.Cross, doc.CrossBlock, [doc.LeftPitchBearing, doc.RightPitchBearing]),
        (doc.Face, doc.RollShaft, [doc.Spine]),
    ):
        washers = installed(group, "Washer-M3")
        assert len(washers) == 2
        journal = transformed(shaft.Shape, group.Placement)
        for washer in washers:
            gap = min(
                washer.distToShape(
                    transformed(seat.Shape, seat.getParentGeoFeatureGroup().Placement)
                )[0]
                for seat in seats
            )
            np.testing.assert_allclose(
                [washer.distToShape(journal)[0], gap], [0, 0.05], atol=1e-5
            )

    pins = installed(doc.Deck, "Pin-4x12")
    bushes = installed(doc.Deck, "Neck-Coupler")
    assert len(pins) == len(bushes) == 2
    for pin in pins:
        bounds = pin.optimalBoundingBox(False)
        x, y = bounds.Center.x, bounds.Center.y
        axis = Part.makeLine(V(x, y, 20), V(x, y, 36))
        (cap,) = (b.common(axis) for b in bushes if b.BoundBox.intersect(axis.BoundBox))
        np.testing.assert_allclose(
            [
                bounds.ZMin,
                bounds.ZMax - doc.Deck.Placement.Base.z,
                cap.BoundBox.ZMin - bounds.ZMax,
            ],
            [20.5, 4, 1],
            atol=1e-5,
        )

    (moving,) = installed(doc.Deck, "Neck-StopSleeve")
    fixed = installed(doc.Bridge, "Neck-StopSleeve")
    assert len(fixed) == 2
    angle = 76.25 - 2 * np.degrees(np.arcsin(10 / 102))
    for sign, delta in product((-1, 1), (-0.05, 0.05)):
        stop = moving.copy()
        stop.rotate(V(), V(0, 0, 1), float(sign * (angle + delta)))
        hits = sum(penetration(stop, post) > 0.001 for post in fixed)
        assert hits == int(delta > 0), (sign, delta, hits)
    print(f"Yaw contact ±{angle:.3f} deg, race gaps 0.50 mm, end clearances 0.05 mm")


def socket_clearance(doc):
    """Disturb each rod about its own axis while both balls stay on their pins."""
    from placement import P, R, Z

    def hardware(group, numbers):
        return mesh(
            [
                link.Shape
                for link in group.Group
                if link.TypeId == "App::Link"
                and getattr(link.LinkedObject, "PartNumber", "") in numbers
            ]
        )

    lugs = hardware(doc.Face, {"Neck-Yoke", "Neck-Spacer", "SHCS-M3x16"})
    spacers = installed(doc.Face, "Neck-Spacer")
    np.testing.assert_allclose(
        sorted(s.optimalBoundingBox(False).Center.y for s in spacers),
        [-50.25, -41.75, 41.75, 50.25],
        atol=1e-5,
    )
    pairs = []
    for side in ("Left", "Right"):
        arm = hardware(doc.getObject(side + "Drive"), {"Neck-Crank", "SHCS-M3x12"})
        lower = mesh([doc.getObject(side + "LowerSocket").Shape])
        upper = mesh([doc.getObject(side + "UpperSocket").Shape])
        pairs.append((side, arm, lower, upper))

    # Each comparison involves only one rod, so the two length errors are independent.
    limits = ((-65, 65), (-17.5, 43), (-17.9, 17.9))
    for label, pitches, rolls in (
        ("working", range(-15, 41, 5), range(-15, 16, 5)),
        ("overtravel", (-17.5, 0, 43), (-17.9, 0, 17.9)),
    ):
        gaps = {0: np.inf, 5: np.inf, 10: np.inf}
        for pitch, roll, delta in product(pitches, rolls, (-0.125, 0, 0.125)):
            poses = frames(0, pitch, roll, limits=limits, rod_length=ROD + delta)
            transform(lugs, poses["Face"])
            for side, arm, lower, upper in pairs:
                transform(arm, poses[side + "Drive"])
                for spin in (-10, -5, 0, 5, 10):
                    rod = poses[side + "Rod"] * P(V(), R(Z, spin))
                    transform(lower, rod)
                    transform(upper, rod * P(V(0, 0, delta), R()))
                    gap = min(fcl.distance(lower, arm), fcl.distance(upper, lugs))
                    if gap <= 0:
                        raise ValueError(
                            f"{side} cup contact at {pitch}, {roll}, length error {delta}, spin {spin}"
                        )
                    gaps[abs(spin)] = min(gaps[abs(spin)], gap)
        print(
            f"Socket gaps (mm), {label}, by spin (deg)",
            {k: round(v, 3) for k, v in gaps.items()},
        )
        assert min(gaps.values()) > (0.3 if label == "working" else 0.1)


def mechanism(doc):
    for pose in product(*[(lo, 0, hi) for lo, hi in LIMITS]):
        doc.Pose.YawAngle, doc.Pose.PitchAngle, doc.Pose.RollAngle = pose
        position(doc)
        for side in ("Left", "Right"):
            link = doc.getObject(side + "Link")
            crank = doc.getObject(side + "Crank")
            rod = link.getParentGeoFeatureGroup().Placement * link.Placement
            input_frame = crank.getParentGeoFeatureGroup().Placement * crank.Placement
            lower = input_frame * crank.LinkedObject.Document.CrankPinFrame.Placement
            lug = doc.Yoke.LinkedObject.Document.getObject(side + "LugFrame")
            upper = doc.Face.Placement * doc.Yoke.Placement * lug.Placement
            for seat, datum in [(lower, "MountFrame"), (upper, "OppositeFrame")]:
                end = rod * link.LinkedObject.Document.getObject(datum).Placement
                if (end.Base - seat.Base).Length > 1e-5:
                    raise ValueError(f"{side} rod misses {datum} at {pose}")
    doc.Pose.YawAngle = doc.Pose.PitchAngle = doc.Pose.RollAngle = 0
    position(doc)
    check_layout(doc)
    check_pins(doc)
    check_stack(doc)
    socket_clearance(doc)


def neutral(doc):
    """Check the linked parts, seated screws and the neutral Ethernet route."""
    solids = {}
    for name in frames(0, 0, 0):
        group = doc.getObject(name)
        for link in group.Group:
            if link.TypeId == "App::Link":
                shape = link.Shape.copy()
                shape.Placement = group.Placement * shape.Placement
                solids[link.Name] = shape
    links = len(solids)
    for item in doc.Wiring.Group:
        shape = item.Shape.copy()
        shape.Placement = doc.Wiring.Placement * shape.Placement
        solids[item.Name] = shape
    loop = solids["EthernetLoop"]
    if loop.distToShape(solids["Relief"])[0] > 1e-5:
        raise ValueError("Ethernet loop is detached from the strain relief")
    for name in ("Platform", "RightSaddle"):
        gap = loop.distToShape(solids[name])[0]
        print(f"Ethernet loop to {name} {gap:.2f} mm")
        if gap <= 1e-5:
            raise ValueError(f"Ethernet loop touches {name}")
    for a, b in combinations(solids, 2):
        s, t = solids[a], solids[b]
        if not s.BoundBox.intersect(t.BoundBox):
            continue
        overlap = s.BoundBox.united(t.BoundBox)
        if any(
            getattr(s.BoundBox, k) + getattr(t.BoundBox, k) - getattr(overlap, k) < 1e-5
            for k in ("XLength", "YLength", "ZLength")
        ):
            continue
        volume = sum(abs(k.Volume) for k in s.common(t).Solids)
        if volume > 0.001:
            raise ValueError(f"{a} intersects {b} by {volume:g} mm³")
    print(f"Neutral solid check on {links} links and the Ethernet lead")


def transformed(shape, pose):
    copy = shape.copy()
    copy.Placement = pose * copy.Placement
    return copy


def penetration(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0
    return sum(abs(s.Volume) for s in a.common(b).Solids)


def service(doc):
    """Check axial driver and extraction space in the intended assembly order."""
    import Part

    links = {
        o.Name: (key, o)
        for key in frames(0, 0, 0)
        for o in doc.getObject(key).Group
        if o.TypeId == "App::Link"
    }
    screws = {
        n: link
        for n, (_, link) in links.items()
        if getattr(link.LinkedObject, "PartNumber", "").startswith(
            ("SHCS-", "Shoulder-")
        )
    }
    assert len(screws) == 89
    stages = {}
    for name, link in screws.items():
        host = str(link.ExpressionEngine)
        # Some screws enter before their subassembly meets the next module.
        stage = "complete"
        yaw = 0
        if link.LinkedObject.PartNumber == "SHCS-M4x10":
            p = link.Placement.Base
            if p.x < 0:
                yaw = 60 if p.y > 0 else -60
        if link.LinkedObject.PartNumber == "Shoulder-5x16-M4":
            stage = "posts" if "BridgePlate" in host else "feet"
        elif "FaceMount" in host or "YawHub" in host:
            stage = "yaw"
        elif "Platform" in host and link.Placement.Rotation.multVec(V(0, 0, 1)).z < 0:
            stage = "feet"
        elif "RollShaft" in host:
            stage = "shaft"
        elif "Rail" in host and link.LinkedObject.PartNumber == "SHCS-M3x6":
            stage = "rail"
        stages.setdefault((stage, yaw), []).append(name)
    for (stage, yaw), names in stages.items():
        locations = frames(yaw, 0, 0)
        solid = {}
        for name, (group, link) in links.items():
            if (
                stage == "yaw"
                and group != "Bridge"
                and not (name in names or name in ("YawHub", "YawOutput"))
                and not (
                    group == "Deck"
                    and getattr(link.LinkedObject, "PartNumber", "")
                    in ("Pin-3x7", "Pin-4x12")
                )
            ):
                continue
            if stage == "posts" and group != "Bridge":
                continue
            if stage == "feet" and (
                group != "Deck"
                or name in ("YawHub", "YawOutput")
                or "YawHub" in str(link.ExpressionEngine)
                or getattr(link.LinkedObject, "PartNumber", "")
                in ("Neck-Ring", "Neck-Rim", "Pin-3x7", "Pin-4x12")
            ):
                continue
            if stage == "shaft" and name == "Yoke":
                continue
            if stage == "rail" and name in ("Oak", "Crown"):
                continue
            solid[name] = transformed(link.Shape, locations[group])
        for name in names:
            link = screws[name]
            pose = locations[links[name][0]] * link.Placement
            axis = pose.Rotation.multVec(V(0, 0, 1))
            number = link.LinkedObject.PartNumber
            length = -link.LinkedObject.Shape.optimalBoundingBox(False).ZMin
            top = max((v.Point - pose.Base).dot(axis) for v in solid[name].Vertexes)
            radius = max(
                (v.Point - pose.Base).cross(axis).Length for v in solid[name].Vertexes
            )
            for radius_mm, reach in [
                (radius + 0.04, length + 1),
                (
                    2 if "M4" in number else 1.5,
                    118 if number == "SHCS-M4x10" else 35,
                ),
            ]:
                path = Part.makeCylinder(
                    radius_mm, reach, pose.Base + axis * (top + 0.01), axis
                )
                for other, shape in solid.items():
                    if name != other and penetration(path, shape) > 0.001:
                        raise ValueError(
                            f"{name} blocked by {other} at {stage}, yaw {yaw}"
                        )
    print(f"Driver and withdrawal paths for {len(screws)} screws")


def torso(doc):
    """Check both controller layouts against the underside of the neck."""
    from placement import P, R

    chest = App.openDocument(str(CAD / "assemblies/czesio/Chest.FCStd"))
    controllers = App.openDocument(str(CAD / "assemblies/Controllers.FCStd"))
    stock = App.openDocument(str(CAD / "assemblies/Chest.FCStd"))
    try:
        # Component links inside Chest are relative to Frame or Controls.
        def relative(link):
            pose = link.getParentGeoFeatureGroup().getGlobalPlacement()
            return transformed(link.Shape, P(V(0, 0, -237.17586101649), R()) * pose)

        tray, pi = controllers.Tray.Shape, controllers.Pi.Shape
        pcb = controllers.RBE.LinkedObject.Shape
        pcb_pose = controllers.RBE.Placement
        board = transformed(pcb, pcb_pose)
        reference = relative(stock.Component016)
        under = [
            o.Shape
            for o in doc.Bridge.Group
            if o.TypeId == "App::Link"
            and o.Shape.BoundBox.ZMin < -0.01
            and o.LinkedObject.PartNumber != "SHCS-M4x10"
        ]
        assert under
        for name, obj in [("RBE", board), ("Stock RBE", reference)]:
            gap = min(s.BoundBox.ZMin for s in under) - obj.BoundBox.ZMax
            print(f"{name} vertical separation {gap:.2f} mm")
            assert gap > 3
        for item in [controllers.Pi, controllers.RBE]:
            frame = controllers.Tray.LinkedObject.Document.getObject(
                "PiFrame" if item == controllers.Pi else "BoardFrame"
            )
            assert (controllers.Tray.Placement * frame.Placement).isSame(
                item.Placement, 1e-6
            )
        for obj in [
            chest.Component007,
            chest.Component008,
            chest.Component010,
            chest.Component011,
            chest.Component012,
            chest.Component013,
            chest.Component015,
        ]:
            ref = relative(obj)
            for part in (tray, pi):
                distance = part.distToShape(ref)[0]
                if distance < 1:
                    raise ValueError(
                        f"{obj.Label} has only {distance:g} mm to controller module"
                    )
                if distance < 16:
                    print(
                        f"{obj.Label} to {'tray' if part is tray else 'Pi'} {distance:.2f} mm"
                    )
        for src in [chest.Component001, chest.Component009]:
            rail = relative(src)
            assert penetration(rail, tray) < 0.001
            for body in under:
                assert penetration(rail, body) < 0.001
        # The RBE assembly contains unrelated fine PCB detail. Work per solid.
        check = [
            o
            for o in controllers.Controllers.Group
            if o.TypeId == "App::Link" and o.Name != "RBE"
        ]
        for a, b in combinations(check, 2):
            assert penetration(a.Shape, b.Shape) < 0.001, (a.Name, b.Name)
        obstacles = [(o.Name, o.Shape) for o in check]
        for s in board.Solids:
            for name, other in obstacles:
                if s.BoundBox.intersect(other.BoundBox):
                    assert penetration(s, other) < 0.001, name
        for obj in doc.Bridge.Group:
            if obj.TypeId == "App::Link" and obj.Shape.BoundBox.ZMin < 8.1:
                for other in check:
                    assert penetration(obj.Shape, other.Shape) < 0.001, (
                        obj.Name,
                        other.Name,
                    )
        # Check the two plug bodies in the installed orientation.
        import Part

        usb = Part.makeBox(20, 12, 7, V(-28.6, -15.3, -67.1))
        ethernet = Part.makeBox(15, 35, 13, V(-4.3, 67.6, -76.1))
        for plug in (usb, ethernet):
            for fixed in [chest.Component007, chest.Component010, chest.Component011]:
                assert plug.distToShape(relative(fixed))[0] > 1, fixed.Label
            assert penetration(plug, tray) < 0.001
        # Unplug and unbolt. Slide 6 mm towards -Y before lifting the tray.
        stop = relative(chest.Component011).optimalBoundingBox(False)
        motor = relative(chest.Component007).optimalBoundingBox(False)
        battery = relative(chest.Component010).optimalBoundingBox(False)
        # The complete part below the main tray lies ahead of the stop.
        rear = Part.makeBox(100 + stop.XMax, 160, 100 + stop.ZMax, V(-100, -80, -100))
        assert penetration(rear, tray) < 0.001
        assert pi.BoundBox.XMin > stop.XMax
        assert pi.BoundBox.ZMin > battery.ZMax + 7
        assert pi.BoundBox.YMax - 6 < motor.YMin - 2
        assert tray.BoundBox.YMin - 6 > -65 and board.BoundBox.YMin - 6 > -65
        shoulder = relative(chest.Component007)
        for step in (0, -2, -4, -6):
            offset = P(V(0, step, 0), R())
            for moving in (pi, tray):
                assert transformed(moving, offset).distToShape(shoulder)[0] > 1
        # Straight upward battery removal is obstructed even without the tray.
        # Check the alternative lateral translation past the new components.
        for _, shape in obstacles:
            assert shape.BoundBox.ZMin > battery.ZMax
        # Shift the battery to the left through the removed side plate.
        # The arms, flexible strap and harness are outside the chest subassembly.
        path = Part.makeBox(
            battery.XLength,
            battery.YLength + 180,
            battery.ZLength,
            V(battery.XMin, battery.YMin, battery.ZMin),
        )
        for obj in chest.Objects:
            if obj.TypeId != "App::Link" or obj in (
                chest.Component005,
                chest.Component010,
            ):
                continue
            shape = relative(obj)
            if shape.BoundBox.YMin > 65 and obj.Label.startswith("SHCS-M4x10"):
                continue  # Side plate attachment row
            assert penetration(path, shape) < 0.001, obj.Label
        # Check the four screw axes of each board.
        for link, x, y, size in [
            (controllers.Pi, 29, 24.5, 2.5),
            (controllers.RBE, 43.542, 24.604, 3),
        ]:
            for a, b in product([-x, x], [-y, y]):
                v = link.Placement.multVec(V(a, b, 0))
                seat = [
                    o
                    for o in check
                    if getattr(o.LinkedObject, "PartNumber", "").startswith(
                        f"SHCS-M{size}x"
                    )
                    and (o.Placement.Base - v).cross(V(0, 0, 1)).Length < 1e-4
                ]
                assert len(seat) == 1
    finally:
        for model in (stock, controllers, chest):
            App.closeDocument(model.Name)


def sweep(doc):
    """Internal motion is yaw-invariant. Test the full face against fixed obstacles too."""
    import Part

    objects = {}
    members = {}

    def add(key, group, shape):
        members.setdefault(key, []).append(shape)
        objects[key] = group

    for name in frames(0, 0, 0):
        for link in doc.getObject(name).Group:
            if link.TypeId != "App::Link":
                continue
            n = (
                link.LinkedObject.PartNumber
                if hasattr(link.LinkedObject, "PartNumber")
                else "Output"
            )
            if n == "Output":
                continue
            key = name
            seat = str(link.ExpressionEngine)
            if name == "Bridge":
                if n == "THK-RAU6008":
                    continue
                if link.Name == "FaceMount":
                    add("MotorPlate", name, link.Shape)
                key = "Fixed"
            if name == "Deck":
                if n == "NMB-L-1260ZZ":
                    continue
                if n == "DM-J3507-2EC":
                    key = "Drives"
                elif n in ("Neck-Brace", "Neck-Fork") or "Brace" in seat:
                    key = "Fork"
                elif "Saddle" in seat or n == "Neck-Saddle":
                    key = "Saddle"
                elif n in ("Neck-Hub", "Pin-3x7", "Pin-4x12") or "YawHub" in seat:
                    key = "Coupling"
                else:
                    key = "Platform"
            if name == "Face":
                if n == "OAK-4-D-Wide":
                    key = "Camera"
                elif n == "igubal-Ball":
                    continue
                elif (
                    n
                    in ("Neck-Jaw", "Neck-Crown", "Neck-LeftTemple", "Neck-RightTemple")
                    or "Temple" in seat
                    or "Jaw" in seat
                ):
                    key = "Shell"
            if name.endswith("Drive"):
                if n not in ("igubal-Ball", "SHCS-M3x12"):
                    add(name + "Web", name, link.Shape)
            if name == "Cross" and link.Name == "CrossBlock":
                add("Follower", name, link.Shape)
            if link.Name == "Brace" or n == "Neck-PitchPad":
                add("PitchStops", name, link.Shape)
            if link.Name in ("Spine", "RollPad"):
                add("RollStop", name, link.Shape)
            add(key, name, link.Shape)
    for x, y in product((-38.8, 11.8), (-119, 106)):
        add("Torso", "Bridge", Part.makeBox(27, 13, 37, V(x, y, 0)))
    # Bounds of shoulder caps, handle and stop button from the installed torso.
    for y in [-125, 95]:
        add("Torso", "Bridge", Part.makeBox(131, 30, 66, V(-65.5, y, -60)))
    add("Torso", "Bridge", Part.makeBox(38, 120, 19, V(-103.5, -60, -39.5)))
    add("Torso", "Bridge", Part.makeBox(83, 47, 40, V(-96, -65, -85.5)))
    models = {k: mesh(v) for k, v in members.items()}
    minima = {}

    def compare(a, b, q):
        gap = fcl.distance(models[a], models[b])
        if gap <= 0:
            raise ValueError(f"{a} and {b} touch at {q}")
        minima[a, b] = min(minima.get((a, b), (1e6, q)), (gap, q))

    def place(q, keys=None):
        transforms = frames(*q)
        for k in keys or models:
            transform(models[k], transforms[objects[k]])

    rods = ["LeftRod", "RightRod"]
    arms = ["LeftDrive", "RightDrive"]
    face = ["Camera", "Shell", "Face"]
    for p, r in product(range(-15, 41, 5), range(-15, 16, 5)):
        q = 0, p, r
        place(q)
        for a, b in product(
            face, ["Drives", "Saddle", "Fork", "Platform", *arms, *rods]
        ):
            compare(a, b, q)
        for a, b in product(arms + rods, ["Fork", "Saddle", "Platform"]):
            compare(a, b, q)
        for rod, arm in zip(rods, arms):
            compare(rod, arm + "Web", q)
            compare(rod, "Drives", q)
        compare("Follower", "PitchStops", q)
        compare("Follower", "RollStop", q)
        # Check the combined extremes against the fixed torso throughout yaw.
        for y in range(-60, 61, 10):
            q = y, p, r
            place(q, face)
            for a in face:
                compare(a, "Torso", q)
                compare(a, "Fixed", q)
    for y in range(-60, 61):
        q = y, 0, 0
        place(q, ["Platform", "Drives", "Saddle", "Coupling"])
        compare("Coupling", "MotorPlate", q)
        compare("Platform", "Fixed", q)
        for a in ("Platform", "Drives", "Saddle"):
            compare(a, "Torso", q)
    print(
        "Working gaps (mm)",
        {str(key): round(gap, 3) for key, (gap, _) in minima.items() if gap < 6},
    )
    assert min(gap for gap, _ in minima.values()) > 0.3
    # Follow the moving sleeve almost to contact. Check the entire platform
    # here so a screw head cannot hit the foundation before the sleeve.
    for sign, y in product((-1, 1), (61, 62, 63, 64, 64.9)):
        extended = frames(sign * y, 0, 0, limits=((-65, 65), *LIMITS[1:]))
        transform(models["Platform"], extended["Deck"])
        assert fcl.distance(models["Platform"], models["Fixed"]) > 0
    # Check unintended contacts beyond the software stops, including an
    # allowance for fully compressed pads. Omit only the actual stop pairs.
    for p, r in product((-17.5, 0, 43), (-17.9, 0, 17.9)):
        q = (0, p, r)
        limits = ((-65, 65), (-17.5, 43), (-17.9, 17.9))
        beyond = frames(*q, limits=limits)
        for key in models:
            transform(models[key], beyond[objects[key]])
        for a, b in product(
            face, ["Drives", "Saddle", "Fork", "Platform", *arms, *rods]
        ):
            compare(a, b, q)
        for a, b in product(arms + rods, ["Fork", "Saddle", "Platform"]):
            compare(a, b, q)
        for rod, arm in zip(rods, arms):
            compare(rod, arm + "Web", q)
            compare(rod, "Drives", q)
    print("Including pad compression")
    for pair, (gap, q) in sorted(minima.items(), key=lambda i: i[1]):
        if gap < 6 or "Torso" in pair:
            print(f"{pair} {gap:.3f} mm at {q}")


if __name__ == "__main__":
    head = App.openDocument(str(CAD / "assemblies/Head.FCStd"))
    try:
        mechanism(head)
        service(head)
        neutral(head)
        sweep(head)
        torso(head)
    finally:
        App.closeDocument(head.Name)
