"""FreeCAD side of import_assemblies.py. All lengths passed to FreeCAD are in millimetres."""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import FreeCAD as App
import AssemblyApp  # registers the native assembly document objects
import JointObject
import Part
import Preferences
import Sketcher
import UtilsAssembly

from cad_frames import fit_model, robot_axes, source_frame
from check_parts import check_assembly, compare_shapes
from parts_index import CAD, model_files, model_properties

V = App.Vector
P = App.Placement
R = App.Rotation
Z = V(0, 0, 1)
JOINTS = {0: ("Coincident", "Distance"), 1: ("Concentric", "Cylindrical"),
          3: ("Parallel", "Parallel"), 16: ("Lock", "Fixed")}
LAYOUT_PLANES = (1, 2, 4, 6)
BOARD = "RBE-Board-Assembly"
LAYOUT = "Positioning-Layout"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def occurrence_placement(values):
    # SolidWorks stores row vectors and puts its translation (metres) in the last row.
    matrix = App.Matrix(*(values[4*col + row] * (1000 if col == 3 and row < 3 else 1)
                          for row in range(4) for col in range(4)))
    return P(matrix)


def library_frame(number, part):
    return mating_offset(number) * source_frame(part).inverse()


def mating_offset(number):
    if number.startswith("SHCS-"):
        diameter = float(number.split("-M")[1].split("x")[0])
        return P(V(diameter, 0, 0), R(Z, V(-1, 0, 0)))
    if number == "Bearing-130x165x18":
        return P(V(), R(Z, V(0, 1, 0)))
    if number == "DM-J4340P-2EC":
        return P(V(), R(V(0, 0, 1), V(-1, 0, 0), V(0, -1, 0), "ZXY"))
    if number == "DM-J10010L-2EC":
        return P(V(0, -65.935476, 0), R(V(0, 0, -1), V(1, 0, 0), V(0, -1, 0), "ZXY"))
    if number.startswith("LowHead-"):
        return P(V(0, 1.2, 0), R(Z, V(0, -1, 0)))
    if number == "Button-M4x8":
        return P(V(-8, 0, 0), R(Z, V(-1, 0, 0)))
    if number.startswith("Pin-4x"):
        return P(V(), R(Z, V(0, 1, 0)))
    if number == "AXK6085":
        return P(V(0, -1.5, 0), R(Z, V(0, 1, 0)))
    if number == "Bearing-G8":
        return P(V(-5.5, 0, 0), R(Z, V(1, 0, 0)))
    if number == "Battery-48V-15Ah":
        return P(V(-70, -57.5, 70), R(V(1, 0, 0), -90))
    # The envelope models start at a corner. Their references retain the
    # supplier's origin, sometimes well outside the part.
    corners = {"Carry-Handle-Envelope": (68.060473, 178.571597, 0),
               "OrangePi-5Plus-Envelope": (-41.617308, -50, -11.25),
               "GX16-Envelope": (-10.969655, -16.5, -9.5),
               "LB16A-Envelope": (-9.5, -10.899319, -35),
               "LB22SA2M1-Envelope": (-20.406084, -18.003881, 6.483665)}
    return P(V(*corners.get(number, (0, 0, 0))), R())


def source_property(obj, name, value):
    obj.addProperty("App::PropertyString", name, "Source")
    setattr(obj, name, value)


def analytic_faces(body):
    faces = []
    for i, face in enumerate(body.Shape.Faces, 1):
        surface = face.Surface
        if isinstance(surface, Part.Plane):
            kind, centre, radius = "plane", surface.Position, 0
        elif isinstance(surface, Part.Cylinder):
            kind, centre, radius = "cylinder", surface.Center, surface.Radius
        elif isinstance(surface, Part.Cone):
            kind, centre, radius = "cone", surface.Apex, 0
        else:
            continue
        faces.append((f"Face{i}", kind, centre, surface.Axis, radius, face.CenterOfMass))
    return faces


def mounting_face(link, faces, operand, first_frame):
    kind, frame = operand["kind"], operand["frame"]
    if kind == "lock":
        return next(face[0] for face in faces if face[1] == "plane")
    point = V(*frame[:3]) * 1000
    normal = V(*frame[3:6]).normalize()
    inverse = link.Placement.inverse()
    if kind == "circle":
        # The edge belongs to a coplanar mate. One copy has a stale cached circle
        # centre. Locate the original 29 mm edge on the partner's saved plane.
        axis = inverse.Rotation.multVec(V(*first_frame[3:6]))
        origin = inverse.multVec(V(*first_frame[:3]) * 1000)
        matches = []
        for edge in link.LinkedObject.Shape.Edges:
            circle = edge.Curve
            if (isinstance(circle, Part.Circle) and abs(circle.Radius - frame[6]*1000) < 1e-4
                    and axis.cross(circle.Axis).Length < 1e-6 and abs((circle.Center-origin).dot(axis)) < 0.002):
                matches.append(((circle.Center-origin).Length, circle.Center))
        require(matches, f"{link.Label}: source circle missing")
        point = link.Placement.multVec(min(matches, key=lambda match: match[0])[1])
        normal = V(*first_frame[3:6])
        kind = "plane"
    point = inverse.multVec(point)
    normal = inverse.Rotation.multVec(normal)
    choices = []
    if kind == "cone" and not any(face[1] == "cone" for face in faces):
        kind = "cylinder"
    if kind == "cylinder" and link.LinkedObject.PartNumber == "DM-J4340P-2EC":
        # A SolidWorks occurrence has a single rigid link to the housing.
        # The flange's sketches are only reachable through a separate rotor
        # link. Use the housing geometry and the original joint offset here.
        for sketch in link.LinkedObject.Group:
            if sketch.TypeId != "Sketcher::SketchObject":
                continue
            for i, edge in enumerate(sketch.Shape.Edges, 1):
                circle = edge.Curve
                if not isinstance(circle, Part.Circle):
                    continue
                delta = point - circle.Center
                distance = delta.cross(circle.Axis).Length
                if distance < 0.001 and abs(normal.dot(circle.Axis)) > 1 - 1e-8:
                    score = (0, round(distance, 4), round(abs(circle.Radius-frame[6]*1000), 3), delta.Length, i)
                    choices.append((score, f"{sketch.Name}.Edge{i}"))
    for name, face_kind, centre, axis, radius, centroid in faces:
        if face_kind != kind:
            continue
        delta = point - centre
        distance = abs(delta.dot(axis)) if kind == "plane" else delta.cross(axis).Length
        radial = abs(radius - frame[6]*1000) if kind == "cylinder" else 0
        score = (round(1-abs(axis.dot(normal)), 7), round(distance, 4), round(radial, 3),
                 (centroid-point).Length, int(name[4:]))
        choices.append((score, name))
    require(choices, f"{link.Label}: no mounting {kind}")
    return min(choices)[1]


def add_mate(group, mate, links, faces):
    label, joint_type = JOINTS[mate["type"]]
    number = re.search(r"\d+", mate["name"])[0]
    joint = group.newObject("App::FeaturePython", label + number)
    JointObject.Joint(joint, JointObject.JointTypes.index(joint_type))
    joint.Label = f"{label} {number}"
    joint.Label2 = mate["label"]
    first = mate["operands"][0]
    if joint_type == "Fixed":
        world = links[first["name"]].Placement
    else:
        frame = first["frame"]
        normal = V(*frame[3:6]).normalize()
        # A common point on both planes or axes avoids unnecessary solver residuals.
        world = P(V(*(round(x*1000, 8) for x in frame[:3])), R(Z, V(*(round(x, 11) for x in normal))))
    refs = []
    for side, operand in enumerate(mate["operands"], 1):
        link = links[operand["name"]]
        element = mounting_face(link, faces[link.LinkedObject.PartNumber], operand, first["frame"])
        ref = (link, [element, element])
        parent = link.Placement
        if "." in element:
            sketch = link.LinkedObject.Document.getObject(element.split(".")[0])
            parent = parent * sketch.Placement
        raw = UtilsAssembly.findPlacement(ref, joint_type == "Distance")
        setattr(joint, f"Offset{side}", raw.inverse() * (parent.inverse() * world))
        refs.append(ref)
    joint.Reference1, joint.Reference2 = refs
    JointObject.ViewProviderJoint(joint.ViewObject)
    joint.Visibility = False


def pattern_seeds(patterns, links):
    groups = defaultdict(dict)
    for name, (feature, seed_group, ordinal) in patterns.items():
        groups[feature, seed_group][ordinal] = links[name]
    for (feature, _), copies in sorted(groups.items()):
        # Recover the unpatterned seed with the same model one step before copy 1.
        step = copies[2].Placement * copies[1].Placement.inverse()
        expected = step.inverse() * copies[1].Placement
        seeds = [link for name, link in links.items() if name not in patterns
                 and link.LinkedObject == copies[1].LinkedObject and link.Placement.isSame(expected, 1e-5)]
        require(len(seeds) == 1, f"Ambiguous seed of circular pattern {feature}")
        yield feature, seeds[0], copies


def add_patterns(assembly, source, links):
    group = assembly.newObject("App::DocumentObjectGroup", "Patterns")
    group.Label = "Circular patterns"
    patterns = {}
    for feature, seed, copies in pattern_seeds(source["patterns"], links):
        support = links["RB000155_01_手臂4-2" if feature == 552 else "RB000153_02_手臂2-3"]
        step = support.Placement.inverse() * copies[1].Placement * seed.Placement.inverse() * support.Placement
        if feature not in patterns:
            pattern = group.newObject("App::FeaturePython", f"Pattern{feature}")
            pattern.Label = f"Circular pattern {len(patterns) + 1}"
            pattern.addProperty("App::PropertyPlacement", "Step", "Pattern",
                                "One rotation in the support coordinate system")
            pattern.Step = step
            pattern.addProperty("App::PropertyLinkGlobal", "Support", "Pattern")
            pattern.Support = support
            patterns[feature] = pattern
        pattern = patterns[feature]
        require(pattern.Step.isSame(step, 1e-5), f"{pattern.Label}: seed rotations disagree")
        for ordinal, link in copies.items():
            support_ref = f"{pattern.Name}.Support.Placement"
            expression = (f"{support_ref} * ({pattern.Name}.Step ^ {ordinal}) * "
                          f"minvert({support_ref}) * {seed.Name}.Placement")
            link.setExpression("LinkPlacement", expression)


def part_number(source, occurrence, index):
    return index[source["models"][occurrence["model"]]["file"].casefold()]


def build_mechanical(assembly, source, index, library):
    group = assembly.newObject("Assembly::JointGroup", "Joints")
    links, bodies, faces = {}, {}, {}
    occurrences = source["models"][source["root"]]["occurrences"]
    for occ in occurrences:
        number = part_number(source, occ, index)
        if number not in bodies:
            bodies[number] = App.openDocument(str(library[number]), True).Body
            faces[number] = analytic_faces(bodies[number])
        link = assembly.newObject("App::Link", "Occurrence" + occ["id"])
        link.LinkedObject = bodies[number]
        link.Label = f"{number} ({occ['number']})"
        source_property(link, "SourceOccurrence", occ["name"])
        source_property(link, "SourceConfiguration", occ["config"])
        link.Placement = occurrence_placement(occ["transform"]) * library_frame(number, bodies[number])
        links[occ["name"]] = link
    App.setActiveDocument(assembly.Document.Name)
    assembly.Document.recompute()
    for name in source["fixed"]:
        ground = group.newObject("App::FeaturePython", "GroundJoint")
        JointObject.GroundedJoint(ground, links[name])
        JointObject.ViewProviderGroundedJoint(ground.ViewObject)
        ground.Label = "Ground " + links[name].Label
        ground.Visibility = False
    for mate in source["mates"]:
        add_mate(group, mate, links, faces)
    if source["patterns"]:
        # Lock 1 fixes the same two occurrences in the original right arm.
        lock = assembly.Document.Lock1
        locked = {lock.Reference1[0], lock.Reference2[0]}
        for joint in (assembly.Document.Coincident143, assembly.Document.Concentric211):
            require({joint.Reference1[0], joint.Reference2[0]} == locked, f"{joint.Label} differs from Lock 1")
            joint.Suppressed = True
        add_patterns(assembly, source, links)
    assembly.Document.recompute()
    for occ in occurrences:
        links[occ["name"]].Visibility = occ["visible"]


def sketch_plane(sketch):
    values = sketch["frame"]
    matrix = App.Matrix()
    for row in range(3):
        for col in range(3):
            setattr(matrix, f"A{row+1}{col+1}", values[3*col + row])
        setattr(matrix, f"A{row+1}4", values[9+row]*1000)
    return P(matrix).inverse()


def sketch_geometry(segment):
    def point(p):
        return V(p["x"], p["y"], p["z"]) * 1000
    if segment["type"] == 0:
        return Part.LineSegment(point(segment["start"]), point(segment["end"]))
    require(segment["type"] == 1 and segment["circle"], "Unexpected positioning sketch geometry")
    return Part.Circle(point(segment["centre"]), Z, segment["radius"]*1000)


def build_layout(assembly, source):
    doc = assembly.Document
    sketches = source["sketches"]
    placements = {n: sketch_plane(sketch) for n, sketch in zip(LAYOUT_PLANES, sketches, strict=True)}
    placements[3] = P()
    for n, placement in sorted(placements.items()):
        plane = assembly.newObject("PartDesign::Plane", f"DatumPlane{n}")
        plane.Label = f"基准面{n}"
        if n in (1, 2, 3):
            plane.AttachmentSupport = [(doc.XY_Plane if n == 3 else doc.XZ_Plane, "")]
            plane.MapMode = "ObjectXY"
            doc.recompute()
            plane.AttachmentOffset = plane.Placement.inverse() * placement
        else:
            plane.Placement = placement
        plane.Visibility = False
    axis = assembly.newObject("PartDesign::Line", "DatumAxis1")
    axis.Label = "基准轴1"
    start, end = V(*source["axis"][:3]), V(*source["axis"][3:])
    axis.Placement = P(start*1000, R(Z, end-start))
    axis.Visibility = False
    for i, (n, src) in enumerate(zip(LAYOUT_PLANES, sketches), 1):
        sketch = assembly.newObject("Sketcher::SketchObject", f"Sketch{i}")
        sketch.Label = src["name"]
        sketch.AttachmentSupport = [(doc.getObject(f"DatumPlane{n}"), "")]
        sketch.MapMode = "ObjectXY"
        for segment in src["segments"]:
            sketch.addGeometry(sketch_geometry(segment), segment["construction"])
    doc.recompute()


def package_geometry(model, work):
    shapes = [Part.read(str(work / filename)) for filename in model["steps"]]
    return shapes[0] if len(shapes) == 1 else Part.makeCompound(shapes)


def build_board(assembly, source, library, work):
    models = source["models"]
    doc = assembly.Document
    definitions = doc.addObject("App::DocumentObjectGroup", "PackageModels")
    definitions.Label = "Package models"
    parts = {}
    for key, model in models.items():
        if not model["part"]:
            continue
        if model["name"].startswith("Board~"):
            parts[key] = App.openDocument(str(library["RBE-Board-design"]), True).Body
        else:
            package = definitions.newObject("Part::Feature", "Package")
            package.Label = model["name"]
            package.Shape = package_geometry(model, work)
            package.Visibility = False
            parts[key] = package
    def populate(parent, key):
        for occ in models[key]["occurrences"]:
            child = occ["model"]
            if child in parts:
                obj = parent.newObject("App::Link", "Component")
                obj.LinkedObject = parts[child]
            else:
                obj = parent.newObject("App::Part", "Subassembly")
                populate(obj, child)
            obj.Label = occ["name"]
            obj.Placement = occurrence_placement(occ["transform"])
            obj.Visibility = occ["visible"]
    populate(assembly, source["root"])
    definitions.Visibility = False


def reference_frame(name, assembly):
    # Keep mate operands and pattern steps in their native local coordinates.
    # Only the enclosing document changes axes. The robot and the layout
    # already share their vertical and sagittal directions in SolidWorks.
    if name in ("Roboto", LAYOUT):
        return robot_axes()
    if name == BOARD:
        board = next(o for o in assembly.Document.findObjects("App::Link")
                     if getattr(o.LinkedObject, "PartNumber", None) == "RBE-Board-design")
        parent = board.getParentGeoFeatureGroup()
        frame = board.Placement * board.LinkedObject.Document.MountFrame.Placement
        while parent != assembly:
            frame = parent.Placement * frame
            parent = parent.getParentGeoFeatureGroup()
        return frame.inverse()
    # The mirrored source arm lacks the shoulder yoke. Index both source
    # arms on the elbow yoke, which occurs exactly once in either arm.
    anchor = {"Chest": "RB000159_02", "Right-Arm": "RB000152_02",
              "Mirrored-Arm": "RB000152_02-mirror"}[name]
    link, = (o for o in assembly.Group if o.TypeId == "App::Link"
             and o.LinkedObject.PartNumber == anchor)
    return link.Placement.inverse()


def build(path, source, work, index, library):
    import FreeCADGui as Gui

    titles = {"Roboto": "RoboParty ROBOTO_ORIGIN V2.0", BOARD: "RBE board assembly", LAYOUT: "Positioning layout",
              "Right-Arm": "Right arm", "Mirrored-Arm": "Mirrored arm", "Chest": "Chest"}
    doc = App.newDocument(path.stem.replace("-", ""))
    doc.UnitSystem = "Standard (mm, kg, s, °)"
    doc.Label = titles[path.stem]
    assembly = doc.addObject("Assembly::AssemblyObject", "Assembly")
    assembly.Label = doc.Label
    assembly.Type = "Assembly"
    source_property(assembly, "Source", source["file"])
    if path.stem != BOARD:
        source_property(assembly, "SourceConfiguration", source["config"])
    doc.Company = "RoboParty (original design)"
    doc.License = "CERN-OHL-W-2.0"
    doc.LicenseURL = "https://ohwr.org/cern_ohl_w_v2.txt"
    doc.Comment = "RoboParty ROBOTO_ORIGIN V2.0. See cad/NOTICE.md for sources and licence."
    if path.stem == BOARD:
        doc.Comment = ("CERN-OHL-W-2.0 covers the RoboParty design and its FreeCAD assembly. "
                       "Embedded third-party package models retain their original terms. See cad/NOTICE.md.")
    doc.saveAs(str(path))  # The document needs a location before FreeCAD can create relative links.
    if path.stem == "Roboto":
        from freecad_robot import build_robot
        build_robot(assembly, source, index, library, path.parent)
    elif path.stem == BOARD:
        build_board(assembly, source, library, work)
    elif path.stem == LAYOUT:
        build_layout(assembly, source)
    else:
        build_mechanical(assembly, source, index, library)
    assembly.Placement = reference_frame(path.stem, assembly)
    doc.recompute()
    App.setActiveDocument(doc.Name)
    fit_model(Gui.activeDocument().activeView())
    doc.save()


def compare_mechanical(assembly, source, index, library):
    doc = assembly.Document
    links = {link.SourceOccurrence: link for link in assembly.Group if link.TypeId == "App::Link"}
    occurrences = source["models"][source["root"]]["occurrences"]
    require(len(links) == len(occurrences), f"{doc.Label}: occurrence count differs")
    for occ in occurrences:
        link = links[occ["name"]]
        number = part_number(source, occ, index)
        require(Path(link.LinkedObject.Document.FileName).resolve() == library[number]
                and link.LinkedObject.PartNumber == number, f"{link.Label}: wrong library model")
        require(link.SourceConfiguration == occ["config"] and link.Visibility == occ["visible"],
                f"{link.Label}: configuration or visibility differs")
        saved = link.Placement * library_frame(number, link.LinkedObject).inverse()
        require(saved.isSame(occurrence_placement(occ["transform"]), 1e-6), f"{link.Label}: source placement differs")
    ground = {g.ObjectToGround.SourceOccurrence for g in doc.Joints.Group if hasattr(g, "ObjectToGround")}
    require(ground == set(source["fixed"]), f"{doc.Label}: grounded occurrences differ")
    joints = {j.Label2: j for j in doc.Joints.Group if hasattr(j, "JointType")}
    require(len(joints) == len(source["mates"]), f"{doc.Label}: mate count differs")
    for mate in source["mates"]:
        joint = joints[mate["label"]]
        require(joint.JointType == JOINTS[mate["type"]][1], f"{joint.Label}: mate type differs")
        frame = mate["operands"][0]["frame"]
        for side, operand in enumerate(mate["operands"], 1):
            ref = getattr(joint, f"Reference{side}")
            require(ref[0] == links[operand["name"]], f"{joint.Label}: wrong occurrence")
            if frame:
                link, elements = ref
                parent = link.Placement
                if "." in elements[0]:
                    sketch = link.LinkedObject.Document.getObject(elements[0].split(".")[0])
                    parent = parent * sketch.Placement
                world = parent * getattr(joint, f"Placement{side}")
                axis = V(*frame[3:6])
                require(axis.cross(world.Rotation.multVec(Z)).Length < 1e-6, f"{joint.Label}: mounting axis differs")
                delta = world.Base - V(*frame[:3])*1000
                if joint.JointType == "Cylindrical":
                    require(delta.cross(axis).Length < 1e-5, f"{joint.Label}: bore centreline differs")
                elif joint.JointType == "Distance":
                    require(abs(delta.dot(axis)) < 1e-5, f"{joint.Label}: mounting plane differs")
        redundant = bool(source["patterns"]) and joint.Name in ("Coincident143", "Concentric211")
        require(joint.Suppressed == redundant, f"{joint.Label}: suppression differs")
    require({k for k, link in links.items() if link.ExpressionEngine} == source["patterns"].keys(),
            f"{doc.Label}: circular pattern membership differs")


def compare_layout(doc, source):
    sketches = doc.findObjects("Sketcher::SketchObject")
    expected = source["sketches"]
    require(len(sketches) == len(expected), "Positioning sketch count differs")
    for sketch, original, plane in zip(sketches, expected, LAYOUT_PLANES, strict=True):
        require(sketch.Label == original["name"] and sketch.Placement.isSame(sketch_plane(original), 1e-8)
                and sketch.AttachmentSupport[0][0] == doc.getObject(f"DatumPlane{plane}"),
                f"{sketch.Label}: sketch plane differs")
        for i, (geometry, segment) in enumerate(zip(sketch.Geometry, original["segments"], strict=True)):
            wanted = sketch_geometry(segment)
            require(type(geometry) is type(wanted) and sketch.getConstruction(i) == segment["construction"],
                    f"{sketch.Label}: geometry {i} type differs")
            if isinstance(wanted, Part.LineSegment):
                equal = ((geometry.StartPoint - wanted.StartPoint).Length < 1e-7
                         and (geometry.EndPoint - wanted.EndPoint).Length < 1e-7)
            else:
                equal = (geometry.Center-wanted.Center).Length < 1e-7 and abs(geometry.Radius-wanted.Radius) < 1e-7
            require(equal, f"{sketch.Label}: geometry {i} differs")
    start, end = V(*source["axis"][:3]), V(*source["axis"][3:])
    axis = doc.DatumAxis1.Placement
    require((axis.Base-start*1000).Length < 1e-7 and axis.Rotation.multVec(Z).dot((end-start).normalize()) > 1-1e-8,
            "Reference axis differs")


def compare_board(assembly, source, library, work):
    models = source["models"]
    parts = {}
    def visit(parent, key):
        children = [obj for obj in parent.Group if obj.TypeId in ("App::Part", "App::Link")]
        for obj, occ in zip(children, models[key]["occurrences"], strict=True):
            model = models[occ["model"]]
            require(obj.Visibility == occ["visible"]
                    and obj.Placement.isSame(occurrence_placement(occ["transform"]), 1e-7),
                    f"{obj.Label}: source occurrence differs")
            if model["part"]:
                # FreeCAD renumbers repeated display labels. The model, parent and
                # local placement identify an instance of a shared electronic package.
                require(obj.TypeId == "App::Link" and obj.LinkedObject is not None, f"{obj.Label}: missing part")
                original = parts.setdefault(occ["model"], obj.LinkedObject)
                require(original == obj.LinkedObject, f"{obj.Label}: duplicate package definition")
            else:
                require(obj.TypeId == "App::Part" and obj.Label == occ["name"], f"{obj.Label}: wrong subassembly")
                visit(obj, occ["model"])
    visit(assembly, source["root"])
    require(parts.keys() == {key for key, model in models.items() if model["part"]}, "PCB part definitions differ")
    for key, obj in parts.items():
        model = models[key]
        if model["name"].startswith("Board~"):
            require(Path(obj.Document.FileName).resolve() == library["RBE-Board-design"], "Wrong PCB substrate")
        else:
            require(obj.Label == model["name"], f"{obj.Label}: wrong package")
        compare_shapes(obj.Shape, package_geometry(model, work), obj.Label)


def compare(path, source, index, library, work):
    doc = App.openDocument(str(path))
    require(doc.Assembly.Placement.isSame(reference_frame(path.stem, doc.Assembly), 1e-6),
            f"{path.name}: assembly axes differ")
    require(doc.Assembly.Source == source["file"], f"{path.name}: wrong SolidWorks source")
    if path.stem == "Roboto":
        from freecad_robot import compare_robot
        compare_robot(doc.Assembly, source, index, library, path.parent)
    elif path.stem == BOARD:
        compare_board(doc.Assembly, source, library, work)
    elif path.stem == LAYOUT:
        compare_layout(doc, source)
    else:
        compare_mechanical(doc.Assembly, source, index, library)
    check_assembly(doc, doc.Assembly)
    if path.stem == "Roboto":
        from check_robot_joints import check_edited_robot
        check_edited_robot(doc.Assembly, source)
    print(f"Compared {path.stem} with {source['file']}", flush=True)


def run(transfer, directory, check):
    work = Path(transfer)
    documents = json.loads((work / "source.json").read_text(encoding="utf-8"))
    with (CAD / "solidworks-index.csv").open(encoding="utf-8", newline="") as stream:
        index = {r["source_filename"].casefold(): r["part_number"] for r in csv.DictReader(stream)}
    library = {model_properties(p).get("PartNumber", p.stem): p.resolve() for p in model_files()}
    Preferences.preferences().SetBool("SolveOnRecompute", False)
    # Apply all source dimensions before the explicit full-assembly solve.
    Preferences.preferences().SetBool("SolveInJointCreation", False)
    if not check:
        App.ParamGet("User parameter:BaseApp/Preferences/Document").SetInt("CountBackupFiles", 0)
    for name, source in documents.items():
        path = Path(directory) / (name + ".FCStd")
        try:
            if check:
                compare(path, source, index, library, work)
            else:
                build(path, source, work, index, library)
        finally:
            # Release the assembly before the external documents it opened.
            for obj in list(App.listDocuments().values()):
                if Path(obj.FileName) == path:
                    App.closeDocument(obj.Name)
            for obj in list(App.listDocuments().values()):
                if obj.getObject("Assembly"):
                    App.closeDocument(obj.Name)
            for doc_name in list(App.listDocuments()):
                App.closeDocument(doc_name)
