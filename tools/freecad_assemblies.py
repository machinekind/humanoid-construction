"""FreeCAD side of import_assemblies.py. All lengths passed to FreeCAD are in millimetres."""

import csv
import json
from pathlib import Path

import FreeCAD as App
import AssemblyApp  # registers the native assembly document objects
import JointObject
import Part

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


def library_frame(number):
    if number.startswith("SHCS-"):
        diameter = float(number.split("-M")[1].split("x")[0])
        return P(V(diameter, 0, 0), R(Z, V(-1, 0, 0)))
    if number == "Bearing-130x165x18":
        return P(V(), R(Z, V(0, 1, 0)))
    if number == "DM-J4340P-2EC":
        return P(V(), R(V(0, 0, 1), V(-1, 0, 0), V(0, -1, 0), "ZXY"))
    return P()


def part_number(source, occurrence, index):
    return index[source["models"][occurrence["model"]]["file"].casefold()]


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


def package_geometry(model, work):
    shapes = [Part.read(str(work / filename)) for filename in model["steps"]]
    return shapes[0] if len(shapes) == 1 else Part.makeCompound(shapes)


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
        saved = link.Placement * library_frame(number).inverse()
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
    require(doc.Assembly.Source == source["file"], f"{path.name}: wrong SolidWorks source")
    check_assembly(doc, doc.Assembly)
    if path.stem == BOARD:
        compare_board(doc.Assembly, source, library, work)
    elif path.stem == LAYOUT:
        compare_layout(doc, source)
    else:
        compare_mechanical(doc.Assembly, source, index, library)
    print(f"Compared {path.stem} with {source['file']}", flush=True)


def run(transfer, directory):
    work = Path(transfer)
    documents = json.loads((work / "source.json").read_text(encoding="utf-8"))
    with (CAD / "solidworks-index.csv").open(encoding="utf-8", newline="") as stream:
        index = {r["source_filename"].casefold(): r["part_number"] for r in csv.DictReader(stream)}
    library = {model_properties(p).get("PartNumber", p.stem): p.resolve() for p in model_files()}
    for name, source in documents.items():
        path = Path(directory) / (name + ".FCStd")
        try:
            compare(path, source, index, library, work)
        finally:
            # Release the assembly before the external documents it opened.
            for obj in list(App.listDocuments().values()):
                if obj.getObject("Assembly"):
                    App.closeDocument(obj.Name)
            for doc_name in list(App.listDocuments()):
                App.closeDocument(doc_name)
