"""Check the native head, selected moving clearances and the recessed yaw installation."""

from itertools import combinations, product

import fcl
import numpy as np
from loads import CAD, App
from neck import LIMITS, PIVOT, SHAFT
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
    print(f"Neck width {width:.2f} mm, rear cover gap {gap:.2f} mm")


def check_pins(doc):
    """The lower pin must pass through the full web outboard of each ball."""
    for side in ("Left", "Right"):
        crank = doc.getObject(side + "Crank")
        (stud,) = (
            link
            for link in doc.getObject(side + "Drive").Group
            if link.TypeId == "App::Link"
            and getattr(link.LinkedObject, "PartNumber", "") == "Neck-Stud"
        )
        shape = stud.Shape.copy()
        shape.Placement = crank.Placement.inverse() * shape.Placement
        pin = shape.optimalBoundingBox(False)
        centre = crank.LinkedObject.Document.CrankPinFrame.Placement.Base
        np.testing.assert_allclose(
            [pin.Center.x, pin.Center.y], [centre.x, centre.y], atol=1e-5
        )
        if pin.ZMin > 1e-5 or pin.ZMax < max(4, centre.z) - 1e-5:
            raise ValueError(f"{side} pin does not span the ball and crank web")


def mechanism(doc):
    check_pins(doc)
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
    entry = solids["TorsoEntry"]
    if entry.distToShape(solids["EthernetLoop"])[0] > 1e-5:
        raise ValueError("The fixed Ethernet bend is detached from the service loop")
    gap = entry.distToShape(solids["BridgePlate"])[0]
    print(f"Ethernet entry to bridge {gap:.2f} mm")
    if gap <= 1e-5:
        raise ValueError("The Ethernet entry touches the bridge")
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
    print(f"Neutral solid check on {links} links and {len(solids) - links} wiring solids")


def torso(doc):
    chest = App.openDocument(str(CAD / "assemblies/czesio/Chest.FCStd"))
    try:
        # The eight low heads engage the rail threads and are excluded here.
        below = [
            o.Shape
            for o in doc.Bridge.Group
            if o.TypeId == "App::Link"
            and o.Shape.BoundBox.ZMin < -0.01
            and not o.LinkedObject.PartNumber.startswith("LowHead-")
        ]
        for component in (
            chest.Component001,
            chest.Component009,
            chest.Component007,
            chest.Component008,
            chest.Controls,
            chest.Component015,
        ):
            ref = component.Shape.copy()
            ref.translate(V(0, 0, -237.17586101649))
            gap = min(ref.distToShape(s)[0] for s in below)
            print(f"Recess to {component.Label} {gap:.2f} mm")
            assert gap > 2
    finally:
        App.closeDocument(chest.Name)


def sweep(doc):
    # Each mesh stays in its rigid group's coordinates. Exclude intended mating
    # surfaces at the cranks, rods and cross from their respective pair checks.
    groups = {}
    for name in frames(0, 0, 0):
        for o in doc.getObject(name).Group:
            if o.TypeId != "App::Link":
                continue
            key = name
            number = getattr(o.LinkedObject, "PartNumber", "")
            if o.LinkedObject.Name == "Rotor":
                continue  # The actuator internal clearances belong to the manufacturer.
            if name.endswith("Drive") and number not in ("Neck-Ball", "Neck-Stud"):
                groups.setdefault((name, name + "Web"), []).append(o.Shape)
            if name == "Deck":
                if number == "Neck-Fork":
                    key = "Forks"
                elif number == "DM-J3507-2EC":
                    key = "Drives"
                else:
                    key = "Platform"
            elif name == "Face":
                if o.Name == "Oak":
                    key = "Camera"
                elif number.startswith("Neck-"):
                    if number not in {
                        "Neck-Yoke",
                        "Neck-Ball",
                        "Neck-Shaft",
                        "Neck-LugPin",
                    }:
                        key = "Shell"
                elif number.startswith("SHCS-") and "Yoke" not in str(
                    o.ExpressionEngine
                ):
                    key = "Shell"
            groups.setdefault((name, key), []).append(o.Shape)
    objects = {key: (name, mesh(shapes)) for (name, key), shapes in groups.items()}
    minima = {}

    def compare(first, second, pose):
        distance = fcl.distance(objects[first][1], objects[second][1])
        if distance <= 0:
            raise ValueError(f"Contact between {first} and {second} at {pose}")
        pair = first, second
        if pair not in minima or distance < minima[pair][0]:
            minima[pair] = distance, pose

    def place(pose):
        transforms = frames(*pose)
        for group, obj in objects.values():
            transform(obj, transforms[group])

    rods = ["LeftRod", "RightRod"]
    cranks = ["LeftDrive", "RightDrive"]
    for p, r in product(range(-15, 41, 5), range(-15, 16, 5)):
        pose = (0, p, r)
        place(pose)
        for group in ("Shell", "Camera", "Face"):
            for other in ["Drives", "Forks", "Platform", *cranks, *rods]:
                if group == "Face" and other in rods:
                    continue
                compare(group, other, pose)
        for group in [*rods, *cranks]:
            compare(group, "Forks", pose)
            compare(group, "Platform", pose)
        for side in ("Left", "Right"):
            compare(side + "Rod", side + "DriveWeb", pose)
            compare(side + "Rod", "Drives", pose)
            compare(side + "Drive", "Drives", pose)
    import Part

    # Conservative boxes around the four lifting eyes, washers and nuts.
    eyes = [
        Part.makeBox(27, 13, 37, V(x, y, 0))
        for x, y in product((-38.8, 11.8), (-119, 106))
    ]
    objects["Eyes"] = "Bridge", mesh(eyes)
    for yaw in range(-60, 61):
        pose = (yaw, 0, 0)
        place(pose)
        compare("Bridge", "Platform", pose)
        compare("Eyes", "Platform", pose)
        compare("Eyes", "Drives", pose)
    for pair, (gap, pose) in sorted(minima.items(), key=lambda item: item[1][0]):
        if gap < 15 or pair[0] == "Eyes":
            print(f"{pair} {gap:.2f} mm at {pose}")


if __name__ == "__main__":
    head = App.openDocument(str(CAD / "assemblies/Head.FCStd"))
    try:
        mechanism(head)
        neutral(head)
        torso(head)
        sweep(head)
    finally:
        App.closeDocument(head.Name)
