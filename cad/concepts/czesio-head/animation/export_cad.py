"""Tessellate the installed Czesio assembly into rigid groups for Blender."""

import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy as np

HEAD = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HEAD), str(HEAD.parents[2] / "tools")]
from check_parts import Part, freecad_module
from loads import CAD, App
from placement import frames

MeshPart = freecad_module("MeshPart")


def colours(document):
    """Read the installed finishes, including the lettering on the chest."""
    result = {}
    with ZipFile(document.FileName) as archive:
        gui = ET.fromstring(archive.read("GuiDocument.xml"))
        for view in gui.iter("ViewProvider"):
            for name, start in (("OverrideColorList", 5), ("ShapeAppearance", 9)):
                prop = view.find(f"Properties/Property[@name='{name}']")
                if prop is None or not prop[0].get("file"):
                    continue
                raw = archive.read(prop[0].get("file"))
                result[view.get("name")] = raw[start : start + 3][::-1].hex()
                break
    return result


def tessellate(shape, detail):
    chord, angle = {
        "body": (0.17, 0.50),
        "head": (0.045, 0.28),
        "drive": (0.09, 0.43),
        "oak": (0.075, 0.38),
        "lens": (0.014, 0.19),
    }[detail]
    mesh = MeshPart.meshFromShape(
        Shape=shape, LinearDeflection=chord, AngularDeflection=angle, Relative=False
    )
    points, faces = mesh.Topology
    if not faces:
        raise ValueError(f"No triangles for {shape.ShapeType}")
    return np.array([v[:] for v in points]), np.asarray(faces, dtype=np.int32)


class Export:
    def __init__(self):
        self.cache = {}
        self.items = defaultdict(list)

    def add(self, group, name, colour, shape, pose, level, key=None):
        if key is not None and (level, key) in self.cache:
            verts, faces = self.cache[level, key]
        else:
            verts, faces = tessellate(shape, level)
            if key is not None:
                self.cache[level, key] = verts, faces
        matrix = np.asarray(pose.toMatrix().A).reshape(4, 4)
        vertices = verts @ matrix[:3, :3].T + matrix[:3, 3]
        self.items[group, name, colour, level].append((vertices, faces))

    def fixed(self, doc, base):
        palette = colours(doc)
        for obj in doc.Objects:
            if not obj.Visibility or obj.TypeId not in (
                "App::Link",
                "Part::Feature",
                "Part::Sweep",
            ):
                continue
            parent = obj.getParentGeoFeatureGroup()
            if parent and not parent.Visibility:
                continue
            if (
                obj.TypeId == "App::Link"
                and obj.LinkedObject.TypeId == "Assembly::AssemblyObject"
            ):
                continue
            if (
                obj.Name.startswith("Route")
                or obj.Shape.isNull()
                or not obj.Shape.Faces
            ):
                continue
            pose = base * parent.getGlobalPlacement() if parent else base
            backup = (
                "a7aaac" if obj.Name.startswith(("Eye", "Nut", "Washer")) else "33363b"
            )
            colour = palette.get(obj.Name, backup)
            # A local instance (for example a lifting eye) may link a part
            # already placed in this same document. FreeCAD resolves whether
            # to compose or replace that placement on the link's own shape.
            if obj.TypeId == "App::Link" and obj.LinkedObject.Document != doc:
                ref = obj.LinkedObject
                pose = pose * obj.Placement
                shape = ref.Shape
            else:
                ref = None
                shape = obj.Shape
            if obj.Name in ("Pi", "RBE"):
                for i, solid in enumerate(shape.Solids):
                    self.add(
                        "Fixed",
                        "Boards",
                        "187052" if not i else "272a2f",
                        solid,
                        pose,
                        "body",
                    )
            else:
                self.add("Fixed", doc.Label, colour, shape, pose, "body", ref)
        print(f"Extracted {doc.Label}", flush=True)

    def camera(self, link):
        doc = link.LinkedObject.Document
        palette = colours(doc)
        for group in (doc.Enclosure, doc.Optics):
            for obj in group.Group:
                shape = obj.Shape
                level = "oak" if group == doc.Enclosure else "lens"
                if obj.Name == "Window":
                    # One transparent outer surface in front of the separate mask.
                    shape = max(
                        (f for f in shape.Faces if abs(f.CenterOfMass.x - 47.2) < 1e-4),
                        key=lambda f: f.Area,
                    )
                elif obj.Name.startswith("Pupil"):
                    box = shape.optimalBoundingBox(False)
                    sag = 0.16
                    radius = ((box.YLength / 2) ** 2 + sag**2) / (2 * sag)
                    centre = App.Vector(46.64 - radius, box.Center.y, box.Center.z)
                    shape = shape.common(Part.makeSphere(radius, centre))
                elif obj.Name in ("M12", "M8"):
                    y0, radius = (18.382, 4.35) if obj.Name == "M12" else (0, 3.55)
                    parts = defaultdict(list)
                    for face in shape.Faces:
                        x, y, z = face.CenterOfMass
                        span = max(face.BoundBox.YLength, face.BoundBox.ZLength)
                        inside = (
                            x < -5
                            and span <= 2 * radius + 0.05
                            and ((y - y0) ** 2 + (z - 13.911) ** 2 <= radius**2)
                        )
                        parts["242329" if inside else "a9aaac"].append(face)
                    for colour, faces in parts.items():
                        self.add(
                            "Face",
                            f"OAK {obj.Name}",
                            colour,
                            Part.makeCompound(faces),
                            link.Placement,
                            level,
                        )
                    continue
                self.add(
                    "Face",
                    f"OAK {obj.Name}",
                    palette[obj.Name],
                    shape,
                    link.Placement,
                    level,
                )
        print("Extracted OAK 4 D Wide", flush=True)

    def neck(self, doc):
        palette = colours(doc)
        count = 0
        for group, neutral in frames(0, 0, 0).items():
            part = doc.getObject(group)
            assert part.Placement.isSame(neutral, 1e-5), group
            for link in part.Group:
                if link.TypeId != "App::Link":
                    continue
                count += 1
                if link == doc.Oak:
                    self.camera(link)
                    continue
                ref = link.LinkedObject
                level = (
                    "drive" if ref.Name in ("CaseSolids", "FlangeSolids") else "head"
                )
                self.add(
                    group,
                    link.Name,
                    palette[link.Name],
                    ref.Shape,
                    link.Placement,
                    level,
                    ref,
                )
        assert count == 164, count
        print(f"Extracted {count} installed head links", flush=True)

    def write(self, folder, datum):
        folder.mkdir(parents=True, exist_ok=True)
        index = []
        triangles = 0
        floor = {}
        for (group, name, colour, level), parts in self.items.items():
            vertices = np.concatenate([v for v, f in parts])
            if group == "Fixed" and name.endswith("-Leg"):
                floor[name] = min(floor.get(name, 1000.0), vertices[:, 2].min())
            offsets = np.cumsum([0] + [len(v) for v, _ in parts])
            faces = np.vstack([f + offset for (_, f), offset in zip(parts, offsets)])
            triangles += len(faces)
            path = f"{len(index):03d}.npz"
            np.savez(
                folder / path, vertices=vertices.astype("f"), faces=faces.astype("i")
            )
            index.append(
                {
                    "group": group,
                    "name": name,
                    "colour": colour,
                    "level": level,
                    "path": path,
                }
            )
        print("Feet on floor (mm)", floor, flush=True)
        print(f"{len(index)} meshes and {triangles:,} triangles", flush=True)
        (folder / "geometry.json").write_text(
            json.dumps({"datum": datum, "meshes": index, "feet": floor}, indent=2)
        )


def main(folder):
    scene = App.openDocument(str(HEAD / "Czesio-Head.FCStd"))
    model = scene.CzesioModel
    base = scene.HeadModel.Placement
    robot = model.LinkedObject.Document
    assert model.Placement.isIdentity() and base.Rotation.isIdentity()
    export = Export()
    export.fixed(robot, model.Placement)
    for link in robot.findObjects("App::Link"):
        if link.LinkedObject.TypeId == "Assembly::AssemblyObject":
            export.fixed(link.LinkedObject.Document, model.Placement * link.Placement)
    export.fixed(
        scene.ControllersModel.LinkedObject.Document, scene.ControllersModel.Placement
    )
    head = App.openDocument(str(CAD / "supplier/Head-detail.FCStd"))
    export.neck(head)
    export.write(folder, base.Base[:])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
