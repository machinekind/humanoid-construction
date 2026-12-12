"""Check FreeCAD parts, assemblies and drawings, including those that use a selected part."""

import argparse
import importlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def freecad_module(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError:
        pass
    # Workbenches and their Python dependencies can live outside the library directory.
    freecad = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    if freecad is None:
        sys.exit(f"Cannot load {name}. Install FreeCAD and put freecadcmd on your PATH.")
    query = "import FreeCAD, json, sys; print(json.dumps([sys.version_info[:2], FreeCAD.getLibraryDir(), *sys.path]))"
    result = subprocess.run([freecad, "-c", query], capture_output=True, text=True, check=True)
    version, *paths = json.loads(result.stdout.strip().splitlines()[-1])
    if tuple(version) != sys.version_info[:2]:
        if __name__ != "__main__":
            raise ImportError("Use FreeCAD's Python interpreter to import its native modules.")
        command = (f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); "
                   f"from check_parts import main; main({sys.argv[1:]!r})")
        raise SystemExit(subprocess.run([freecad, "-c", command]).returncode)
    sys.path.extend(p for p in paths if p and p not in sys.path)
    return importlib.import_module(name)


App = freecad_module("FreeCAD")
import Mesh
import Part

from cad_frames import in_source_frame
from parts_index import CAD, assembly_dependencies, assembly_files, drawing_files, model_files, model_properties, read_document
from prepare_solidworks import SOLIDWORKS_METHODS


def solid_from_shell(shell):
    if not shell.isClosed():
        raise ValueError("open shell")
    solid = Part.makeSolid(shell)
    if solid.Volume < 0:
        solid.reverse()
    return solid


def pcb_substrate(path, label):
    import Import

    active = App.ActiveDocument
    doc = App.newDocument("SourcePCB")
    try:
        Import.insert(str(path), doc.Name)
        matches = [o for o in doc.Objects if o.Label == label and hasattr(o, "Shape")]
        if len(matches) != 1 or len(matches[0].Shape.Solids) != 1:
            raise ValueError(f"{path}: missing or ambiguous PCB substrate {label}")
        return matches[0].Shape.Solids[0].copy()
    finally:
        App.closeDocument(doc.Name)
        if active:
            App.setActiveDocument(active.Name)


def mesh_solid(path):
    mesh = Mesh.Mesh(str(path))
    shape = Part.Shape()
    shape.makeShapeFromMesh(mesh.Topology, 0.00001)
    if len(shape.Shells) != 1 or not mesh.isSolid():
        raise ValueError(f"{path}: expected one closed mesh")
    solid = solid_from_shell(shape.Shells[0]).removeSplitter()
    # Mesh.Volume accumulates in single precision, notably on offset parts.
    points, facets = mesh.Topology
    local = [p - points[0] for p in points]
    volume = abs(math.fsum(local[a].dot(local[b].cross(local[c]))
                           for a, b, c in facets)) / 6
    if not math.isclose(solid.Volume, volume, rel_tol=1e-5):
        raise ValueError(f"{path}: mesh volume changed")
    return solid


def source_shapes(properties, source, converted):
    """Read the selected geometry in its original coordinate frame."""
    method = properties["Representation"]
    if method in SOLIDWORKS_METHODS:
        if converted is None:
            raise ValueError("SolidWorks imports need --converted. See cad/migration.md.")
        suffix = ".stl" if method == "sw-faceted" else ".step"
        name = properties["PartNumber"]
        if method == "mirror-master":
            name += "-master"
        path = converted / (name + suffix)
    else:
        path = source / properties["Source"]
    if path.suffix.lower() == ".stl":
        return [mesh_solid(path)], None

    element = properties.get("SourceElement", "")
    if element.startswith("product:"):
        return [pcb_substrate(path, element.removeprefix("product:"))], None
    shape = Part.read(str(path))
    if method == "mirror-master":
        shape = shape.mirror(App.Vector(), App.Vector(0, 0, 1))
    if element:
        return [shape.Solids[int(element) - 1]], None

    solids = shape.Solids or [solid_from_shell(s) for s in shape.Shells if s.isClosed()]
    sheets = [s for s in shape.Shells if not s.isClosed()]
    if not solids or sum(len(s.Faces) for s in [*solids, *sheets]) != len(shape.Faces):
        raise ValueError(f"{path}: could not account for all source geometry")
    return solids, Part.makeCompound(sheets) if sheets else None


def compare_shapes(actual, source, name):
    """Compare live geometry in millimetres, including the original placement."""
    if actual.isNull() or not actual.isValid() or len(actual.Solids) != len(source.Solids):
        raise ValueError(f"{name}: solid geometry differs from the source")
    for prop in ("Area", "Volume"):
        if not math.isclose(getattr(actual, prop), getattr(source, prop), rel_tol=2e-6, abs_tol=0.001):
            raise ValueError(f"{name}: {prop.lower()} differs from the source")
    a, b = actual.optimalBoundingBox(False), source.optimalBoundingBox(False)
    for bound in ("XMin", "YMin", "ZMin", "XMax", "YMax", "ZMax"):
        if abs(getattr(a, bound) - getattr(b, bound)) > 0.005:
            raise ValueError(f"{name}: {bound} differs from the source")


def check_source_frame(actual, source, name):
    """Detect a reversed part even when its envelope and volume are symmetric."""
    if source.ShapeType == "Solid" and (actual.Solids[0].CenterOfMass - source.CenterOfMass).Length > 0.005:
        raise ValueError(f"{name}: centre of mass differs in the source frame")

    def points(shape):
        return {tuple(round(x, 5) for x in v.Point) for v in shape.Vertexes}

    # Most vertices match exactly after rounding. Keep the same 5 µm tolerance
    # as the envelope check for points that straddle a rounding boundary.
    a, b = points(actual), points(source)
    for left, right in ((a, b), (b, a)):
        for point in left - right:
            if not any(math.dist(point, other) <= 0.005 for other in right):
                raise ValueError(f"{name}: vertex {point} differs in the source frame")


def vertical_cylinders(shape):
    """Return each vertical cylinder once, even when STEP splits its wall into two faces."""
    return {(round(s.Center.x, 5), round(s.Center.y, 5), round(s.Radius, 5))
            for face in shape.Faces if isinstance(s := face.Surface, Part.Cylinder)
            and abs(s.Axis.z) > 1 - 1e-8}


def check_rbe_connector(doc):
    links = doc.findObjects("App::Link")
    original = hasattr(doc.Assembly, "Source")
    if original:
        boards = [o for o in links if getattr(o.LinkedObject, "PartNumber", "") == "RBE-Board-design"]
    else:
        boards = [o for o in links if o.LinkedObject.Document.getObject("CN2Drill")]
    plugs = [o for o in links if o.LinkedObject.Label.startswith("CONN-TH_XT60PW-M")]
    if len(boards) != 1 or len(plugs) != 1:
        raise ValueError(f"{doc.Label}: expected one RBE substrate and one XT60 connector")

    def placement(link):
        parent = link.getParentGeoFeatureGroup()
        return parent.getGlobalPlacement() * link.Placement if parent else link.Placement

    board, plug = boards[0], plugs[0]
    connector = plug.LinkedObject.Shape.copy()
    connector.Placement = placement(board).inverse() * placement(plug) * connector.Placement
    pins = [(x, y) for x, y, r in vertical_cylinders(connector) if abs(r - 1.30) < 0.001]
    holes = [(x, y) for x, y, r in vertical_cylinders(board.LinkedObject.Shape) if abs(r - 1.45) < 0.001]
    if not original:
        if not connector.Solids or sum(abs(s.Volume) for s in connector.common(board.LinkedObject.Shape).Solids) > 0.0001:
            raise ValueError(f"{doc.Label}: expected a solid XT60 clear of the laminate")
        top = board.LinkedObject.Shape.optimalBoundingBox(False).ZMax
        if abs(connector.Placement.Base.z - top) > 0.001:
            raise ValueError(f"{doc.Label}: XT60 is not seated on the PCB")
        contacts = [face for face in connector.Faces if isinstance(face.Surface, Part.Cylinder)
                    and abs(face.Surface.Radius - 1.30) < 0.001 and abs(face.Surface.Axis.z) > 0.99999]
        if not contacts or any(f.BoundBox.ZMin >= top or f.BoundBox.ZMax < top - 0.001 for f in contacts):
            raise ValueError(f"{doc.Label}: XT60 pins do not enter the PCB")
        check_rbe_sockets(doc, board, links)
        # Check the footprint in the current design, including edits to the connector location.
        dimensions = board.LinkedObject.Document.Dimensions
        x, y = dimensions.CN2X.Value, dimensions.CN2Y.Value
        expected = [(x, y - 3.59992), (x, y + 3.59992)]
        if len(holes) != 2 or any(math.dist(h, p) > 0.001 for h, p in zip(sorted(holes), expected)):
            raise ValueError(f"{doc.Label}: the drill pattern does not follow CN2")
    if len(pins) != 2 or len(holes) != 2 or any(math.dist(h, p) > 0.005 for h, p in zip(sorted(holes), sorted(pins))):
        raise ValueError(f"{doc.Label}: XT60 pins do not line up with the CN2 holes")


def check_rbe_sockets(doc, board, links):
    """Measure the four USB stakes and the seating planes in substrate coordinates."""
    pcb = board.LinkedObject.Shape
    top = pcb.optimalBoundingBox(False).ZMax
    slots = vertical_cylinders(pcb)
    offsets = {"USB1": 0, "CN3": 0.05, "U2": 0, "U3": 0, "U5": 0, "U6": 0}
    for link in links:
        ref = link.Label.split(" · ")[0]
        if ref not in offsets:
            continue
        pose = board.Placement.inverse() * link.Placement
        if abs(pose.Base.z - top - offsets.pop(ref)) > 0.001:
            raise ValueError(f"{doc.Label}: {ref} is not seated on the PCB")
        if ref == "USB1":
            # The opening must face the board edge. A half turn can still fit the four slots.
            if pose.Rotation.multVec(App.Vector(0, 1, 0)).y < 1 - 1e-6:
                raise ValueError(f"{doc.Label}: USB1 faces into the board")
            for x in (-4.32, 4.32):
                for y in (0, -3.8):
                    tab = pose.multVec(App.Vector(x, y, 0))
                    for end in (-0.4, 0.4):
                        if not any(math.dist((tab.x, tab.y + end, 0.35), slot) < 0.005 for slot in slots):
                            raise ValueError(f"{doc.Label}: missing slot under USB1 tab at {tab}")
        shape = link.LinkedObject.Shape.transformed(pose.toMatrix())
        if sum(abs(s.Volume) for s in shape.common(pcb).Solids) > 0.0001:
            raise ValueError(f"{doc.Label}: {ref} intersects the PCB")
    if offsets:
        raise ValueError(f"{doc.Label}: missing board connectors {sorted(offsets)}")


def check_import(doc, reference):
    solids, sheets = reference
    root = next(o for o in doc.Objects if hasattr(o, "PartNumber"))
    bases = [o for o in doc.Objects if o.Name.startswith("BaseGeometry") and o.TypeId == "PartDesign::Feature"]
    if len(bases) != len(solids):
        raise ValueError(f"{doc.Label}: source body count differs")
    surfaces = doc.getObject("ReferenceSurfaces")
    if (surfaces is None) != (sheets is None):
        raise ValueError(f"{doc.Label}: auxiliary surfaces differ")
    pairs = list(zip(bases, solids))
    if sheets is not None:
        pairs.append((surfaces, sheets))
    for obj, source in pairs:
        original = in_source_frame(obj.Shape, root)
        name = f"{doc.Label}.{obj.Name}"
        compare_shapes(original, source, name)
        check_source_frame(original, source, name)
        # A relocated hole can leave the area, volume and bounding box unchanged.
        if (getattr(obj.getParentGeoFeatureGroup(), "SourceElement", "").startswith("product:Board~")
                and vertical_cylinders(original) != vertical_cylinders(source)):
            raise ValueError(f"{doc.Label}: PCB hole positions or diameters differ from the source")


def check_objects(doc):
    for obj in doc.Objects:
        if obj.TypeId in ("App::Link", "Assembly::AssemblyLink") and obj.LinkedObject is None:
            raise ValueError(f"{doc.Label}: {obj.Label} has no linked object")
        if hasattr(obj, "JointType"):
            if obj.Proxy is None:
                raise ValueError(f"{doc.Label}: could not load the Assembly workbench for {obj.Label}")
            for side in ("Reference1", "Reference2"):
                ref = getattr(obj, side)
                if not ref or ref[0] is None or not ref[1]:
                    raise ValueError(f"{doc.Label}: {obj.Label}.{side} has no reference")
                for element in ref[1]:
                    if element and ("?" in element or ref[0].getSubObject(element) is None):
                        raise ValueError(f"{doc.Label}: {obj.Label}.{side} cannot resolve {ref[0].Label}.{element}")
        if not obj.isValid():
            raise ValueError(f"{doc.Label}: {obj.Label}: {obj.getStatusString()}")


SCREWS = ("SHCS-", "Button-", "LowHead-")


def check_mount_clearances(assembly, links):
    """Test mating surfaces with nominal bores. CNC tap drills intentionally overlap plain shanks."""
    interfaces = (
        (("Rotor", "KitRotor"), ("RB00", *SCREWS)),
        (("Cable-Guide-Cover",), ("DM-J", *SCREWS)),
        (("LowHead-",), ("DM-J",)),
        (("Head-Upper",), ("Head-Lower",)),
        (("Carry-Handle-Envelope",), ("SHCS-",)),
        (("LB22SA2M1-", "LB16A-", "GX16-"),
         ("RB000170_", "PCB-Carrier", "Battery-", "Nut-", *SCREWS)),
    )
    prefixes = tuple(prefix for pair in interfaces for side in pair for prefix in side)
    parts = []
    for link in links:
        target = link.LinkedObject
        number = getattr(target, "PartNumber", target.Name)
        if not number.startswith(prefixes):
            continue
        # Link.Shape includes the link's own placement, but not its moving group.
        shape = link.Shape.copy()
        shape.Placement = link.getParentGeoFeatureGroup().getGlobalPlacement() * shape.Placement
        parts.append((link.Label, number, shape, shape.BoundBox))

    for left, right in interfaces:
        for name, number, shape, box in parts:
            if not number.startswith(left):
                continue
            for other, code, solid, bounds in parts:
                if not code.startswith(right) or not box.intersect(bounds):
                    continue
                overlap = sum(abs(s.Volume) for s in shape.common(solid).Solids)
                if overlap > 0.001:
                    raise ValueError(f"{assembly.Label}: {name} and {other} overlap by {overlap:.3f} mm³")


def mounting_frame(doc, name):
    frame = doc.getObject(name)
    if frame is None or frame.TypeId != "App::LocalCoordinateSystem":
        raise ValueError(f"{doc.Label}: missing {name}")
    return frame


def check_drive(doc):
    """A frame and its drill pattern must resolve through the same moving link."""
    if mounting_frame(doc, "CaseFrame").getParentGeoFeatureGroup() != doc.Body:
        raise ValueError(f"{doc.Label}: CaseFrame is not on the housing")
    for prefix in ("", "Kit") if doc.getObject("KitRotor") else ("",):
        body = doc.getObject(prefix + "Rotor")
        frame = mounting_frame(doc, prefix + "OutputFrame")
        sketch = doc.getObject(prefix + "OutputMount")
        if not body or not sketch or any(o.getParentGeoFeatureGroup() != body for o in (frame, sketch)):
            raise ValueError(f"{doc.Label}: {prefix} output references must belong to the flange")
        if not frame.Placement.isIdentity() or not sketch.Placement.isSame(frame.Placement, 1e-6):
            raise ValueError(f"{doc.Label}: {body.Label} output datum is off the mounting face")
        holes = vertical_cylinders(body.Shape)
        markers = {(round(c.Center.x, 5), round(c.Center.y, 5), round(c.Radius, 5))
                   for c in sketch.Geometry if isinstance(c, Part.Circle)}
        expected = 6 if doc.getObject("KitRotor") else 9
        if len(markers) != expected or not markers.issubset(holes):
            raise ValueError(f"{doc.Label}: {sketch.Name} does not match the output bores")


def check_neutral_axes(robot):
    """Follow the joint zeroes without moving the user's saved pose."""
    def at_zero(parent, *joints):
        for joint in joints:
            parent = parent * joint.Placement1 * joint.NeutralFrame.inverse()
        return parent

    pelvis = robot.Pelvis.Placement
    torso = at_zero(pelvis, robot.Waist)
    chest = robot.Waist.Reference2[0].LinkedObject.Document
    neck = (torso * chest.Frame.Placement * chest.HeadMount.Placement1).Base
    left = at_zero(torso, robot.LeftShoulder).Base
    right = at_zero(torso, robot.RightShoulder).Base
    if left.y <= right.y or neck.z <= max(left.z, right.z):
        raise ValueError(f"{robot.Label}: expected +Y left and +Z up at zero joint angles")

    for hip in (robot.LeftHip, robot.RightHip):
        leg = hip.Reference2[0].LinkedObject.Document
        root = at_zero(pelvis, hip) * leg.Roll.Placement
        foot = at_zero(root, leg.HipSwivel, leg.HipFlexion, leg.Knee, leg.AnklePitch, leg.AnkleRoll)
        pads = [o for o in leg.Foot.Group if o.TypeId == "App::Link"
                and o.LinkedObject.Document.getObject("FloorFrame")]
        if len(pads) != 1:
            raise ValueError(f"{leg.Label}: expected one sole with a floor datum")
        pad, = pads
        seat = foot * pad.Placement
        bounds = pad.LinkedObject.Shape.transformed(seat.toMatrix()).optimalBoundingBox(False)
        if bounds.XMax - foot.Base.x <= foot.Base.x - bounds.XMin or abs(bounds.ZMin) > 1e-5:
            raise ValueError(f"{leg.Label}: expected toes along +X and the sole on Z = 0 at zero joint angles")


def installed_links(group, origin):
    """Include screws and flanges across the boundaries of linked limb documents."""
    for member in group.Group:
        if member.TypeId == "App::Part":
            yield from installed_links(member, origin * member.Placement)
        elif member.TypeId == "App::Link":
            target = member.LinkedObject
            placement = origin * member.Placement
            if target.TypeId == "Assembly::AssemblyObject":
                yield from installed_links(target, placement)
            else:
                yield member, placement


def check_thread_depth(assembly):
    """The J10010L drawing specifies 5 mm of thread in the deeper pilot bores."""
    taps, screws = [], []
    z = App.Vector(0, 0, 1)
    for link, pose in installed_links(assembly, assembly.Placement):
        body = link.LinkedObject
        number = getattr(body, "PartNumber", "")
        if number.startswith(SCREWS):
            screws.append((link, pose.Base, pose.Rotation.multVec(z), -body.Shape.BoundBox.ZMin))
        elif number == "DM-J10010L-2EC" or (
            body.Name == "Rotor" and body.Document.Body.PartNumber == "DM-J10010L-2EC"
        ):
            doc = body.Document
            patterns = (doc.OutputMount,) if body.Name == "Rotor" else (doc.CaseFront, doc.CaseRear)
            for sketch in patterns:
                face = pose * sketch.Placement
                outward = face.Rotation.multVec(-z if sketch == doc.CaseRear else z)
                taps.extend((face.multVec(circle.Center), outward) for circle in sketch.Geometry)
    for link, head, axis, length in screws:
        for mouth, normal in taps:
            gap = head - mouth
            if gap.Length > length or axis.dot(normal) < 1 - 1e-6 or axis.cross(gap).Length > 0.005:
                continue
            reach = length - gap.dot(axis)
            if reach > 5.001:
                raise ValueError(f"{link.Document.Label}: {link.Label} reaches {reach:.3f} mm into a 5 mm thread")


def check_board_mount(carrier):
    links = [o for o in carrier.Group if o.TypeId == "App::Link"]
    tray = next((o for o in links if o.LinkedObject.Document.getObject("BoardFrame")), None)
    module = next((o for o in links if o.LinkedObject.TypeId == "Assembly::AssemblyObject"), None)
    if not tray or not module:
        raise ValueError(f"{carrier.Label}: missing tray or board module")
    frame = tray.Placement * tray.LinkedObject.Document.BoardFrame.Placement
    if not frame.isSame(module.Placement, 1e-5):
        raise ValueError(f"{carrier.Label}: RBE module is off the tray datum")
    board = module.LinkedObject.Document.Component
    pcb = board.LinkedObject.Shape
    plane = board.getParentGeoFeatureGroup().Placement * board.Placement
    holes = [plane.multVec(App.Vector(x, y, 0)) for x, y, radius in vertical_cylinders(pcb)
             if abs(radius - 1.55) < 0.001]
    if len(holes) != 4:
        raise ValueError(f"{carrier.Label}: expected four RBE mounting holes")
    relative = frame.inverse() * tray.Placement
    base = tray.LinkedObject.Shape.transformed(relative.toMatrix())
    bores = [f for f in base.Faces if isinstance(c := f.Surface, Part.Cylinder)
             and abs(c.Radius - 1.6) < 0.001 and abs(c.Axis.z) > 0.99999]
    top = pcb.optimalBoundingBox(False).ZMax
    for hole in holes:
        bottoms = [f.BoundBox.ZMin for f in bores
                   if math.dist((hole.x, hole.y), (f.Surface.Center.x, f.Surface.Center.y)) < 0.005]
        if not bottoms:
            raise ValueError(f"{carrier.Label}: no tray bore at {hole}")
        for prefix, z, direction in (("SHCS-M3x", top, 1), ("Nut-M3", min(bottoms), -1)):
            seats = [frame.inverse() * o.Placement for o in links
                     if getattr(o.LinkedObject, "PartNumber", "").startswith(prefix)]
            if not any((p.Base - hole - App.Vector(0, 0, z)).Length < 0.005
                       and p.Rotation.multVec(App.Vector(0, 0, 1)).z * direction > 0.99999 for p in seats):
                raise ValueError(f"{carrier.Label}: missing {prefix} seat at {hole}")


def check_mounts(assembly, links):
    """Check the moving groups and the installed fasteners in a native assembly."""
    members = [o for o in assembly.Group if o.TypeId in ("App::Part", "App::Link", "Assembly::AssemblyLink")]
    if sum(assembly.isPartGrounded(o) for o in members) != 1:
        raise ValueError(f"{assembly.Label}: expected one grounded member")
    doc = assembly.Document
    robot = doc.getObject("Waist") is not None
    frame = mounting_frame(doc, "FloorFrame" if robot else "MountFrame")
    owner = frame.getParentGeoFeatureGroup()
    if (owner not in members or not assembly.isPartGrounded(owner)
            or not frame.getGlobalPlacement().isSame(App.Placement(), 1e-6)):
        raise ValueError(f"{assembly.Label}: {frame.Name} must stay at the grounded assembly origin")
    if robot:
        check_neutral_axes(doc)
        check_thread_depth(assembly)
    if doc.getObject("CarrierMount"):
        check_board_mount(doc.Carrier)
    for member in members:
        if not assembly.isPartConnected(member):
            raise ValueError(f"{assembly.Label}: no path to ground for {member.Label}")
    seats = {}
    for link in links:
        parent = link.getParentGeoFeatureGroup()
        group = link
        while group is not None and group not in members:
            group = group.getParentGeoFeatureGroup()
        if group is None:
            raise ValueError(f"{assembly.Label}: {link.Label} is outside the assembly")
        number = getattr(link.LinkedObject, "PartNumber", "")
        if not number.startswith(SCREWS):
            continue
        if not hasattr(link, "Seat") or not any(
            path == "LinkPlacement" and "Seat" in expression for path, expression in link.ExpressionEngine
        ):
            raise ValueError(f"{assembly.Label}: {link.Label} does not follow its mounting part")
        # A screw's local origin is the centre of its under-head bearing face.
        seat = tuple(round(v, 4) for v in parent.getGlobalPlacement().multVec(link.Placement.Base))
        if seat in seats:
            raise ValueError(f"{assembly.Label}: {link.Label} and {seats[seat]} share a screw seat")
        seats[seat] = link.Label


def check_ball_seat(group, centre, joint, member):
    """Measure the spherical surfaces in the group's own coordinates."""
    for link in group.Group:
        if (link.TypeId != "App::Link" or link.LinkedObject.Name != member
                or not link.LinkedObject.Document.getObject("BallSeat")):
            continue
        if any(isinstance(s := face.Surface, Part.Sphere) and (s.Center - centre).Length < 1e-5
               for face in link.Shape.Faces):
            return
    raise ValueError(f"{joint.Label}: no bearing surface at the joint centre in {group.Label}")


def check_joint_frames(joints):
    """Measure the freedoms constrained by each type of joint in the working robot."""
    for joint in joints.Group:
        if getattr(joint, "JointType", None) not in {"Ball", "Revolute", "Fixed"} or joint.Suppressed:
            continue
        left = joint.Reference1[0].Placement * joint.Placement1
        right = joint.Reference2[0].Placement * joint.Placement2
        gap = (left.Base - right.Base).Length
        if gap > 1e-5:
            raise ValueError(f"{joint.Label}: joint centres differ by {gap:.6g} mm")
        if joint.JointType == "Ball" and joint.Name in {
            "LongUpperBall", "LongLowerBall", "ShortUpperBall", "ShortLowerBall",
        }:
            check_ball_seat(joint.Reference1[0], joint.Placement1.Base, joint, "Ball")
            check_ball_seat(joint.Reference2[0], joint.Placement2.Base, joint, "Body")
        if joint.JointType == "Revolute":
            axis = App.Vector(0, 0, 1)
            if (left.Rotation.multVec(axis) - right.Rotation.multVec(axis)).Length > 1e-5:
                raise ValueError(f"{joint.Label}: revolute axes do not align")
        if joint.JointType == "Fixed" and not left.isSame(right, 1e-5):
            raise ValueError(f"{joint.Label}: fixed frames do not align")


def check_assembly(doc, assembly):
    links = [o for o in doc.Objects if o.TypeId in ("App::Link", "Assembly::AssemblyLink")]
    groups = [o for o in assembly.Group if o.TypeId == "App::Part"]
    placements = {obj: obj.Placement for obj in [*links, *groups]}
    doc.recompute(None, True)
    # FreeCAD skips broken joints when solving and can still return success.
    check_objects(doc)
    if Path(doc.FileName).stem == "RBE-Board-Assembly":
        check_rbe_connector(doc)
    joints = doc.getObject("Joints")
    if not hasattr(assembly, "Source"):
        check_mounts(assembly, links)
        check_mount_clearances(assembly, links)
    robot_mounts = joints and any("SourceMates" in j.PropertiesList for j in joints.Group)
    if robot_mounts:
        from check_robot_joints import check_residuals, recompute_patterns
        check_residuals(joints)
    if any(hasattr(obj, "JointType") and not obj.Suppressed for obj in doc.Objects):
        status = assembly.solve()
        if status != 0:
            raise ValueError(f"{doc.Label}: assembly solver returned {status}")
        if robot_mounts:
            recompute_patterns(doc, placements)
            check_residuals(joints)
        else:
            doc.recompute()
        check_objects(doc)
        if joints and not hasattr(assembly, "Source"):
            check_joint_frames(joints)
        for obj, saved in placements.items():
            if not saved.isSame(obj.Placement, 1e-5):
                raise ValueError(f"{doc.Label}: solving moves {obj.Label} from its saved placement")
    for sketch in doc.findObjects("Sketcher::SketchObject"):
        if sketch.solve() != 0:
            raise ValueError(f"{doc.Label}: sketch solver failed for {sketch.Label}")
    for obj in {link.LinkedObject for link in links}:
        if obj.TypeId == "Assembly::AssemblyObject":
            # Inspect the actual links instead of building a compound of every nested solid.
            check_objects(obj.Document)
            continue
        if not obj.isValid() or (hasattr(obj, "Shape") and (obj.Shape.isNull() or not obj.Shape.isValid())):
            raise ValueError(f"{doc.Label}: invalid geometry in linked model {obj.Label}")


def check_document(path, reference=None):
    tree = read_document(path)
    is_assembly = tree.find("Objects/Object[@type='Assembly::AssemblyObject']") is not None
    is_drawing = tree.find("Objects/Object[@type='TechDraw::DrawPage']") is not None
    if is_drawing:
        freecad_module("TechDraw")
    if is_assembly:
        freecad_module("AssemblyApp")
        freecad_module("JointObject")
    previous = set(App.listDocuments())
    doc = App.openDocument(str(path))
    try:
        expected_units = "Metric small parts & CNC (mm, mm/min)" if is_drawing else "Standard (mm, kg, s, °)"
        if doc.UnitSystem != expected_units:
            raise ValueError(f"{path}: expected {expected_units}, found {doc.UnitSystem}")
        if is_drawing:
            from check_drawings import check_page
            doc.recompute()
            check_page(doc, path)
            return
        if is_assembly:
            for assembly in doc.findObjects("Assembly::AssemblyObject"):
                check_assembly(doc, assembly)
            return
        doc.recompute()
        check_objects(doc)
        roots = [o for o in doc.RootObjects if o.isDerivedFrom("App::Part") or o.isDerivedFrom("PartDesign::Body")]
        if not roots:
            roots = [o for o in doc.RootObjects if hasattr(o, "Shape") and o.Shape.Solids]
        if not roots:
            raise ValueError(f"{path}: no solid part")
        for obj in roots:
            if hasattr(obj, "PartNumber"):
                if obj.PartNumber.startswith("DM-J"):
                    check_drive(doc)
                else:
                    mounting_frame(doc, "MountFrame")
            shape = obj.Shape
            if (shape.isNull() or not shape.isValid() or not shape.Solids
                    or any(s.Volume <= 0 for s in shape.Solids)):
                raise ValueError(f"{path}: invalid solid in {obj.Label}")
        if reference is not None:
            check_import(doc, reference)
    finally:
        App.closeDocument(doc.Name)
        for name in set(App.listDocuments()) - previous:
            App.closeDocument(name)


def files_to_check(selected, cad=CAD):
    assemblies = [*assembly_files(cad), *drawing_files(cad)]
    if not selected:
        return [*model_files(cad), *assemblies]
    paths = dict.fromkeys(path.resolve() for path in selected)
    dependencies = {path: assembly_dependencies(path) for path in assemblies}
    while True:
        affected = [path for path, refs in dependencies.items() if path not in paths and refs.intersection(paths)]
        if not affected:
            return list(paths)
        paths.update(dict.fromkeys(affected))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="*", type=Path, help="FreeCAD files (default: all library documents, assemblies and drawings)")
    parser.add_argument("--source", type=Path, help="upstream modules/rpo_hardware/V2.0 directory")
    parser.add_argument("--converted", type=Path, help="intermediates from prepare_solidworks.py")
    args = parser.parse_args(argv)
    try:
        for path in files_to_check(args.parts):
            reference = None
            if args.source:
                props = model_properties(path)
                if props.get("Source"):
                    reference = source_shapes(props, args.source, args.converted)
            check_document(path.resolve(), reference)
            print(f"Checked {path.name}", flush=True)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
