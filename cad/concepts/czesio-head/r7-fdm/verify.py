"""Check the saved head and brackets against their geometry and the installed robot."""

import argparse
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools"))

from check_parts import App, Part, check_source_frame, compare_shapes, freecad_module
from parts_index import assembly_dependencies

import document
import optics
import stack
import support
import torso
from mechanics import Pose, R, V, X, Y, Z, box, cylinder, moved


def separate(a, b, label):
    if a.BoundBox.intersect(b.BoundBox):
        volume = abs(a.common(b).Volume)
        if volume > 0.001:
            raise ValueError(f"{label} overlap by {volume:.4f} mm³")


def generated_parts(head, scene):
    for group, expected in (
        (head.Prints, document.head()),
        (scene.Brackets, torso.brackets()),
    ):
        saved = {part.Name: part.Shape for part in group.Group}
        assert saved.keys() == expected.keys(), group.Name
        for name, source in expected.items():
            solid = saved[name]
            assert source.isValid() and len(source.Solids) == 1, name
            assert abs(source.Volume - solid.Volume) < 0.01, name
            compare_shapes(solid, source, name)
            check_source_frame(solid, source, name)


def optics_fit(head):
    # Independent reference, R7 Humanoid 5959750, in the rail frame.
    for i, (lens, y) in enumerate(
        zip(head.Lenses.Shape.Solids, (-37.5, 0, 37.5), strict=True)
    ):
        c = lens.BoundBox.Center
        front = V(lens.BoundBox.XMax, c.y, c.z)
        delta = front - V(65.67, y, 124.52)
        assert delta.Length < 0.895 and front.isEqual(optics.LENSES[i], 1e-5), front
        radius = 4.3 if i == 1 else 2.75
        cone = Part.makeCone(radius, radius + 16, 16, front - X, X)
        gap = min(cone.distToShape(p.Shape)[0] for p in head.Prints.Group)
        assert gap > 0.5
        print(f"Lens {i + 1}: {front}, error {delta.Length:.3f}, cone gap {gap:.2f} mm")
    face = max(
        (f for f in head.OakBoard.Shape.Faces if f.BoundBox.XMax < optics.SEAT + 0.001),
        key=lambda f: f.Area,
    )
    for y, z in optics.CORNERS:
        probe = cylinder(5, (optics.SEAT - 0.1, y, z), X, 0.1)
        tip = head.Carrier.Shape.common(probe)
        assert face.common(tip).Area > 6, (y, z)
    for a, b in [
        (head.OakUSB, head.CameraPlug),
        (head.HostPlug, head.HeadPi),
        (head.HeadPi, head.HeadSupply),
        (head.CameraLead, head.HostPlug),
        (head.CameraLead, head.CameraPlug),
        (head.HeadDrop, head.HeadSupply),
    ]:
        assert a.Shape.distToShape(b.Shape)[0] < 0.001, (a.Name, b.Name)
    assert head.CameraPlug.Shape.distToShape(head.Carrier.Shape)[0] > 0.8
    for x, y in support.FEET:
        # Keep every mounting axis through the slotted deck and the corresponding foot.
        post = cylinder(5.5, (x, y, support.TOP), Z, stack.STAND)
        assert head.StackFeet.Shape.common(post).Volume > 280
        assert (
            head.Deck.Shape.common(cylinder(5, (x, y, support.TOP - 1), Z, 1)).Volume
            > 6
        )
    print(
        f"USB jacket {stack.cable_path().Length:.2f} mm, radius {stack.RADIUS:.2f} mm"
    )


def heatsink_fit(head, path):
    """Keep the entire fin envelope clear while inserting the camera from the front."""
    sink = head.Heatsink.Shape
    b = sink.BoundBox
    # Independent measurements of the mounted OAK-SoM-IoT_wHS STEP in the rail frame.
    assert V(b.XMin, b.YMin, b.ZMin).isEqual(V(39.7073, -28.224522, 97.121611), 1e-4)
    assert V(b.XLength, b.YLength, b.ZLength).isEqual(V(15, 40, 30), 1e-4)
    assert sink.distToShape(head.ComputeModule.Shape)[0] < 0.001
    if path:
        # The supplier part uses the opposite corner of the module as its origin.
        board = Pose(optics.ORIGIN, R(Y, Z, X, "ZXY"))
        mount = Pose(V(11.84, 2.65, -5.6727), R(-Y, -X, -Z, "ZXY"))
        (fins,) = Part.read(str(path)).Solids
        fins = moved(fins, board * mount)
        assert abs(fins.cut(sink).Volume) < 0.001
    sweep = box(b.XMin, optics.LIP, b.YMin, b.YMax, b.ZMin, b.ZMax)
    for part, minimum in [(head.Carrier, 1.2), (head.Deck, 1.7), (head.FlangeMount, 5.7)]:
        gap = sweep.distToShape(part.Shape)[0]
        assert gap > minimum, (part.Name, gap)
        print(f"Heatsink to {part.Name} during insertion: {gap:.2f} mm")


def bare_step(head, path):
    """Optional comparison against the local Luxonis STEP without saving vendor geometry."""
    raw = Part.read(str(path))
    assert len(raw.Solids) == 499
    place = Pose(optics.ORIGIN, R(Y, Z, X, "ZXY"))
    bodies = [moved(s, place) for s in raw.Solids]
    for i, p in zip((427, 86, 423), optics.LENSES, strict=True):
        b = bodies[i].optimalBoundingBox(False)
        assert p.isEqual(V(b.XMax, b.Center.y, b.Center.z), 0.0001)
    for part in (head.Carrier, head.Visor, head.OakMount):
        gap = 100
        for i, s in enumerate(bodies):
            if not s.BoundBox.intersect(part.Shape.BoundBox):
                continue
            if i == 431:
                separate(part.Shape, s, part.Name)
            else:
                gap = min(gap, part.Shape.distToShape(s)[0])
        assert gap > 0.8, (part.Name, gap)
        print(f"{part.Name} to components in the STEP: {gap:.2f} mm")


def waveshare_step(head, path):
    """Check all four through bolts and both sides of the network board against the vendor STEP."""
    raw = Part.read(str(path))
    assert len(raw.Solids) == 486
    neighbours = [
        *head.Prints.Group,
        *head.Hardware.Group,
        *head.Wiring.Group,
        *head.Access.Group,
        head.HeadPi,
        head.PiSpacers,
        head.StackFeet,
        head.PcieFold,
    ]
    shapes = [(obj.Name, obj.Shape, obj.Shape.BoundBox) for obj in neighbours]
    for i, body in enumerate(raw.Solids):
        part = moved(body, stack.WAVE)
        bounds = part.BoundBox
        for name, shape, other in shapes:
            if other.intersect(bounds):
                separate(part, shape, (name, "33364", i))
    print("33364 STEP, through bolts, spacers, head Pi and plug allowances")


def edge_clamp(head, rest):
    backing, nut, sleeve = rest
    # The wide washer must bridge the sleeve and a real bearing area on the flange.
    contact = Part.makeCompound(backing.Faces).common(
        Part.makeCompound(head.Deck.Shape.Faces)
    )
    assert contact.Area > 35 and contact.BoundBox.YLength > 3.9
    assert sleeve.distToShape(head.Deck.Shape)[0] > 0.4
    for a, b in [(nut, backing), (backing, sleeve), (sleeve, head.Carrier.Shape)]:
        assert a.distToShape(b)[0] < 0.001
    driver = cylinder(9, nut.CenterOfMass, -X, 100)
    for part in (head.Deck, head.DeckMount, head.Pedestal):
        separate(driver, part.Shape, ("Clamp nut driver", part.Name))


def hardware(head, scene):
    attrs = {
        "OakMount": (head.OakBoard, head.Carrier, 4),
        "VisorMount": (head.Visor, head.Carrier, 4),
        "FlangeMount": (head.Carrier, head.Deck, 3),
        "JawMount": (head.Jaw, head.Carrier, 2),
        "NeckRail": (head.Pedestal, None, 4),
        "DeckMount": (head.Deck, head.Pedestal, 4),
        "HoodMount": (head.Hood, head.Deck, 4),
        "StackMount": (head.HeadPi, None, 4),
        "RbeRail": (scene.RbeFrame, None, 2),
        "RbeMount": (scene.RbeBoard.Shape.Solids[0], scene.RbeFrame, 4),
        "RobotPiWall": (scene.RobotPiFrame, None, 2),
        "RobotPiMount": (scene.RobotPi, scene.RobotPiFrame, 4),
    }
    for group in head.Hardware.Group + scene.Fixings.Group:
        seat, nut, n = attrs.pop(group.Name)
        stacks = group.Shape.childShapes()
        assert len(stacks) == n
        for joint in stacks:
            screw, washer, *rest = joint.Solids
            assert washer.distToShape(screw)[0] < 0.001, group.Name
            if group.Name == "StackMount":
                seat = head.HeadPi if washer.CenterOfMass.y < 0 else head.BoardBushes
                backing, lock = rest
                assert backing.distToShape(head.Deck.Shape)[0] < 0.001
                assert lock.distToShape(backing)[0] < 0.001
            if group.Name == "RobotPiWall":
                assert rest[0].distToShape(seat.Shape)[0] < 0.001
                assert abs(rest[0].BoundBox.XMax + 65.5) < 0.001
            surface = seat.Shape if hasattr(seat, "Shape") else seat
            assert washer.distToShape(surface)[0] < 0.001, group.Name
            if group.Name == "FlangeMount" and washer.CenterOfMass.y < 0:
                edge_clamp(head, rest)
            elif nut:
                assert rest[0].distToShape(nut.Shape)[0] < 0.001, group.Name
                if len(rest) > 1:
                    assert rest[1].distToShape(nut.Shape)[0] < 0.001
                    assert rest[1].distToShape(surface)[0] < 0.001
            for a, b in combinations(joint.Solids, 2):
                separate(a, b, group.Name)
    assert not attrs


def installation(head, scene):
    parts = {
        o.Name: o.Shape
        for group in [
            head.Prints,
            head.Hardware,
            head.Compute,
            head.Wiring,
            head.Camera,
            head.Access,
            scene.Brackets,
            scene.Boards,
            scene.Fixings,
            scene.Service,
        ]
        for o in group.Group
    }
    # Work in the parent rail coordinates. Split the dense populated board for broad-phase rejection.
    board = parts.pop("RbeBoard")
    for (n, a), (m, b) in combinations(parts.items(), 2):
        separate(a, b, (n, m))
    # Bound the PCB and components as a single vertical prism during installation.
    # Split the L-shaped bracket at its bend so the ears stay inside the fork.
    fork = head.Pedestal.Shape
    frame = scene.RbeFrame.Shape
    for part in [
        frame.common(box(-70, -53.5, -60, 60, -45, 40)),
        frame.common(box(-53.5, -48, -60, 60, -45, 40)),
        scene.RbeRail.Shape,
        scene.RbeMount.Shape,
        board,
    ]:
        b = part.BoundBox
        sweep = box(b.XMin, b.XMax, b.YMin, b.YMax, -1, b.ZMax)
        separate(fork, sweep, "RBE installation")
    board_box = board.BoundBox
    details = [(s, s.BoundBox) for s in board.Solids]
    for n, a in parts.items():
        if n == "Pedestal" or not a.BoundBox.intersect(board_box):
            continue
        for body in a.Solids:
            bounds = body.BoundBox
            for solid, other in details:
                if bounds.intersect(other):
                    separate(body, solid, (n, "RBE"))
    print("Installed interfaces, board seats, plug volumes and pedestal insertion")


def tool_access(head, scene):
    # Straight approach from the head of the screw. Fit the deck and carrier
    # before the electronics, then close the jaw, visor and hood.
    parts = {
        obj.Name: obj.Shape
        for doc in (scene, head)
        for obj in doc.Objects
        if obj.TypeId == "Part::Feature" or obj.Name == "RobotPi"
    }
    for fasteners, diameter, nearby in [
        ("NeckRail", 9, ["Pedestal", "RbeFrame", "RbeMount", "RbeRail"]),
        ("RobotPiWall", 9, ["RobotPiFrame", "RobotPi"]),
        ("RobotPiMount", 5, ["RobotPi"]),
        ("RbeRail", 9, ["RbeFrame", "RbeMount"]),
        ("DeckMount", 7, ["Deck"]),
        ("FlangeMount", 7, ["Carrier"]),
        ("OakMount", 4.7, ["Carrier", "Sensors", "Radio", "Ribbons", "MicroUSB"]),
        ("StackMount", 5, ["HeadPi", "Carrier", "HeadSupply", "CameraLead"]),
        ("JawMount", 7, ["Jaw", "Carrier", "Pedestal", "Deck"]),
        ("VisorMount", 7, ["Visor", "Jaw", "Hood"]),
        ("HoodMount", 7, ["Hood", "Jaw"]),
    ]:
        for joint in parts[fasteners].childShapes():
            screw, washer = joint.Solids[:2]
            centre = washer.CenterOfMass
            axis = (centre - screw.CenterOfMass).normalize()
            driver = cylinder(diameter, centre + axis * (diameter / 2 + 0.9), axis, 170)
            for name in nearby:
                separate(driver, parts[name], (fasteners, "driver", name))
    for x, y in support.FEET:
        separate(parts["Pedestal"], cylinder(6, (x, y, 40), Z, 51), "Stack nut driver")


def chest(head, scene):
    robot = scene.Robot.LinkedObject.Document
    assert scene.Rail.Placement.isSame(Pose(V(0, 0, 1060), R()), 0.001)
    assert scene.RobotPi.Placement.isSame(torso.ROBOT_PI, 1e-6)
    assert scene.RbeBoard.Placement.isSame(torso.RBE, 1e-6)
    members = [
        o
        for g in [scene.Boards, scene.Brackets, scene.Service, scene.Fixings]
        for o in g.Group
    ]
    members.extend([head.Pedestal, head.NeckRail, head.HeadDrop])
    shapes = {p.Name: p.Shape for p in members}
    bounds = {n: p.BoundBox for n, p in shapes.items()}
    board = [(s, s.BoundBox) for s in shapes["RbeBoard"].Solids]
    taps = {
        "NeckRail": {"Component001", "Component009"},
        "RobotPiWall": {"Component009"},
        "RbeRail": {"Component009"},
    }
    seats = []
    for arm in (robot.Component017, robot.Component020, robot.Component018):
        base = (
            scene.Rail.Placement.inverse()
            * arm.getParentGeoFeatureGroup().getGlobalPlacement()
            * arm.Placement
        )
        for obj in arm.LinkedObject.Document.Objects:
            if (
                obj.TypeId not in ("App::Link", "Part::Feature", "Part::Sweep")
                or not obj.Visibility
            ):
                continue
            parent = obj.getParentGeoFeatureGroup()
            s = moved(obj.Shape, base * parent.getGlobalPlacement() if parent else base)
            if s.isNull():
                continue
            bbox = s.BoundBox
            if bbox.ZMax < -190:
                continue
            rail = arm == robot.Component017 and obj.Name in (
                "Component001",
                "Component009",
            )
            if rail:
                assert s.distToShape(head.Pedestal.Shape)[0] < 0.001
                for p in support.RAILS + torso.RAIL:
                    if s.BoundBox.XMin < p.x < s.BoundBox.XMax:
                        seats.append((s, p, -Z, 5.2))
                if obj.Name == "Component009":
                    seats.extend((s, p, X, 5.4) for p in torso.REAR)
            for name, part in shapes.items():
                if rail and obj.Name in taps.get(name, ()):
                    continue
                if bbox.intersect(bounds[name]):
                    if name == "RbeBoard":
                        for solid, sub in board:
                            if bbox.intersect(sub):
                                separate(solid, s, (name, obj.Label))
                    else:
                        separate(part, s, (name, obj.Label))
    assert len(seats) == 8
    for solid, p, axis, length in seats:
        separate(solid, cylinder(3.2, p, axis, length), "M4 pilot")
        assert solid.common(cylinder(4, p, axis, length)).Volume > 15
    print("Chest, shoulders, service plugs and eight M4 pilots")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("camera_step", type=Path, nargs="?")
    parser.add_argument("waveshare_step", type=Path, nargs="?")
    parser.add_argument("--heatsink-step", type=Path, help="Luxonis OAK-SoM-IoT_wHS.step")
    args = parser.parse_args()
    freecad_module("AssemblyApp")
    freecad_module("JointObject")
    assert not assembly_dependencies(document.HEAD, check=True)
    assert assembly_dependencies(document.INSTALLED, check=True) == {
        document.HEAD,
        document.CAD / "assemblies/Czesio.FCStd",
        document.CAD / "assemblies/RBE-Board-Assembly.FCStd",
        document.CAD / "components/electronics/Raspberry-Pi-5.FCStd",
    }
    scene = App.openDocument(str(document.INSTALLED))
    head = scene.Head.LinkedObject.Document
    for doc in (scene, head):
        for obj in doc.Objects:
            assert obj.isValid(), obj.Label
    generated_parts(head, scene)
    optics_fit(head)
    heatsink_fit(head, args.heatsink_step)
    hardware(head, scene)
    installation(head, scene)
    tool_access(head, scene)
    chest(head, scene)
    if args.camera_step:
        bare_step(head, args.camera_step)
    if args.waveshare_step:
        waveshare_step(head, args.waveshare_step)


if __name__ == "__main__":
    main()
