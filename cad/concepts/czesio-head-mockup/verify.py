"""Inspect the saved assembly and the two plates using FreeCAD's Python modules."""

import sys
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))

from check_parts import App, Mesh, Part, freecad_module
from parts_index import assembly_dependencies

from export_prints import LAYOUT, fit_gauge
from installation import route
from mockup import CHEST, CORNERS, EYE, NECK, PCB, SEAT, V, X, Z, cylinder, prints


def separate(a, b, label):
    if a.BoundBox.intersect(b.BoundBox):
        volume = abs(a.common(b).Volume)
        if volume > 0.001:
            raise ValueError(f"{label} overlap by {volume:.4f} mm³")


def check_plates(model):
    source = prints()
    assert set(source) == {o.Name for o in model.Printed.Group}
    for plate, layout in LAYOUT.items():
        folder = HERE / "print"
        with ZipFile(folder / (plate + ".3mf")) as archive:
            root = ET.fromstring(archive.read("3D/3dmodel.model"))
        objects = root.findall("{*}resources/{*}object")
        assert root.get("unit") == "millimeter"
        assert [o.get("name") for o in objects] == [row[0] for row in layout]
        assert [o.get("id") for o in objects] == [
            item.get("objectid") for item in root.findall("{*}build/{*}item")
        ]
        bounds = []
        for obj in objects:
            name = obj.get("name")
            shape = model.getObject(name).Shape
            assert shape.isValid() and len(shape.Solids) == 1, name
            assert abs(source.pop(name).Volume - shape.Volume) < 0.01, name
            stl = Mesh.Mesh(str(folder / (name + ".stl")))
            assert stl.isSolid() and stl.countComponents() == 1, name
            assert not stl.hasSelfIntersections() and not stl.hasNonManifolds(), name
            assert abs(stl.Volume / shape.Volume - 1) < 0.001, name
            vertices = [
                V(*(float(v.get(k)) for k in "xyz"))
                for v in obj.findall("./{*}mesh/{*}vertices/{*}vertex")
            ]
            facets = [
                tuple(int(t.get(k)) for k in ("v1", "v2", "v3"))
                for t in obj.findall("./{*}mesh/{*}triangles/{*}triangle")
            ]
            mesh = Mesh.Mesh((vertices, facets))
            assert mesh.isSolid() and mesh.CountFacets == stl.CountFacets, name
            assert abs(mesh.Volume / stl.Volume - 1) < 0.0001, name
            b = mesh.BoundBox
            assert abs(b.ZMin) < 0.001 and b.ZMax <= 210
            assert b.XMin >= 5 and b.XMax <= 245 and b.YMin >= 5 and b.YMax <= 205
            assert all(not b.intersect(other) for other in bounds)
            bounds.append(b)
        print(plate, " ".join(o.get("name") for o in objects))
    assert not source
    test = Mesh.Mesh(str(HERE / "Fit-Gauge.stl"))
    assert test.isSolid() and test.countComponents() == 1
    assert not test.hasSelfIntersections() and not test.hasNonManifolds()
    expected = fit_gauge()
    assert test.CountFacets == expected.CountFacets
    assert abs(test.Volume / expected.Volume - 1) < 0.0001


def check_fasteners(model):
    """Require each washer and nut to bear on the part and each pocket to lock."""
    for group, head_side, nut_side, length in [
        (model.RailFixings, model.Pedestal, None, 12),
        (model.CarrierFixings, model.Carrier, model.Pedestal, 14),
        (model.BoardFixings, model.Board, model.Carrier, 25),
        (model.VisorFixings, model.Visor, model.Carrier, 35),
        (model.CheekFixings, None, model.Carrier, 14),
        (model.CrownFixings, None, model.Crown, 14),
    ]:
        joints = group.Shape.childShapes()
        assert len(joints) == 4, group.Name
        for joint in joints:
            axis = joint.Placement.Rotation.multVec(Z)
            seat = joint.Placement.Base
            panel = head_side or (model.LeftCheek if axis.y > 0 else model.RightCheek)
            screw, washer, *nuts = joint.Solids
            assert washer.distToShape(panel.Shape)[0] < 0.001, group.Name
            assert screw.distToShape(washer)[0] < 0.001, group.Name
            tip = max((seat - v.Point).dot(axis) for v in screw.Vertexes)
            assert abs(tip - length) < 0.001, group.Name
            if nut_side is None:
                assert not nuts and abs(tip - seat.z - 5.2) < 0.001
                continue
            (nut,) = nuts
            assert nut.distToShape(nut_side.Shape)[0] < 0.001, group.Name
            reach = max((seat - v.Point).dot(axis) for v in nut.Vertexes)
            assert tip - reach > 0.99, group.Name
            # A nut that could turn through 30° could also spin in place.
            turned = nut.copy()
            turned.rotate(seat, axis, 30)
            assert turned.common(nut_side.Shape).Volume > 0.05, group.Name
            driver = cylinder(4, tuple(seat + axis * 2), axis, 45)
            for part in model.Printed.Group:
                # The board is screwed down before installing the removable mask.
                if group == model.BoardFixings and part == model.Visor:
                    continue
                separate(driver, part.Shape, (group.Name, part.Name, "hex key"))


def check_head(model):
    groups = (model.Printed, model.Camera, model.Hardware, model.Wiring)
    parts = [obj for group in groups for obj in group.Group]
    for a, b in combinations(parts, 2):
        separate(a.Shape, b.Shape, (a.Name, b.Name))
    # Straight access to the four M4 seats before the face is added, then
    # to the recessed M3 screws before fitting the camera.
    for x, y in CHEST:
        driver = cylinder(8, (x, y, 6.01), Z, 135)
        separate(driver, model.Pedestal.Shape, "M4 driver and pedestal")
    for y, z in NECK:
        driver = cylinder(6, (38.01, y, z), X, 50)
        separate(driver, model.Carrier.Shape, "M3 driver and jaw")
    face = max(
        (f for f in model.Board.Shape.Faces if f.BoundBox.XMax < SEAT + 0.001),
        key=lambda f: f.Area,
    )
    for y, z in CORNERS:
        # Each post needs a real annular contact, even at the open corner slots.
        probe = cylinder(5, (SEAT - 0.1, y, z), X, 0.1)
        tip = model.Carrier.Shape.common(probe)
        assert face.common(tip).Area > 6, (y, z)
    for y in (-37.5, 0, 37.5):
        # 90-degree full cone starting one millimetre behind the lens face.
        radius, offset = (2.75, 3.4) if y else (4.3, 5.18)
        field = Part.makeCone(radius, radius + 16, 16, V(PCB + offset, y, EYE), X)
        assert field.distToShape(model.Visor.Shape)[0] > 0.5
    assert model.CameraPlug.Shape.distToShape(model.USBC.Shape)[0] < 0.001
    assert model.CameraPlug.Shape.distToShape(model.MicroUSB.Shape)[0] > 0.6
    assert model.CameraPlug.Shape.distToShape(model.Carrier.Shape)[0] > 0.8
    for panel in [model.LeftCheek, model.RightCheek]:
        outside = max(panel.Shape.Faces, key=lambda f: f.Area)
        assert min(a.distToShape(b)[0] for a, b in combinations(outside.Wires, 2)) > 3
        assert abs(185 - panel.Shape.optimalBoundingBox(False).ZMax - 0.6) < 0.001
    print(f"Jacket between mouldings {route().Length:.1f} mm")


def check_installation(scene, model):
    mount = scene.MockupModel.Placement
    assert mount.isSame(scene.ControllersModel.Placement, 1e-6)
    assert mount.Base.isEqual(V(0, 0, 1060), 0.001)
    tray = scene.ControllersModel.LinkedObject.Document
    robot = scene.CzesioModel.LinkedObject.Document
    foot = model.Pedestal.Shape
    assert foot.distToShape(tray.Tray.Shape)[0] >= 0.99
    assert model.PiPlug.Shape.distToShape(tray.Pi.Shape)[0] < 0.001
    for other in tray.Controllers.Group:
        if other.TypeId != "App::Link":
            continue
        for obj in [model.Pedestal, model.RailFixings, *model.Wiring.Group]:
            separate(obj.Shape, other.Shape, (obj.Name, other.Name))

    # Measure on the installed torso and left arm, including the shoulder loom.
    seats = set()
    for link in (robot.Component017, robot.Component020):
        base = (
            mount.inverse()
            * link.getParentGeoFeatureGroup().getGlobalPlacement()
            * link.Placement
        )
        doc = link.LinkedObject.Document
        for obj in doc.Objects:
            if (
                obj.TypeId not in ("App::Link", "Part::Feature", "Part::Sweep")
                or not obj.Visibility
            ):
                continue
            parent = obj.getParentGeoFeatureGroup()
            pose = base * parent.getGlobalPlacement() if parent else base
            body = obj.Shape.copy()
            body.Placement = pose * body.Placement
            if (
                obj.Name in ("Component001", "Component009")
                and link == robot.Component017
            ):
                assert foot.distToShape(body)[0] < 0.001
                for x, y in CHEST:
                    if body.BoundBox.XMin < x < body.BoundBox.XMax:
                        seats.add((x, y))
                        # Pilot bore in the rail, nominal threads on the screw.
                        separate(body, cylinder(3.2, (x, y, -5.2), Z, 5.2), obj.Label)
                        assert (
                            body.common(cylinder(4, (x, y, -5.2), Z, 5.2)).Volume > 15
                        )
            for part in (model.Pedestal, model.PiPlug, model.USBLead):
                separate(body, part.Shape, (part.Name, obj.Label))
    assert seats == set(CHEST)
    print("Rail seats, controller tray and USB path checked in the standing pose")


def main():
    freecad_module("AssemblyApp")
    freecad_module("JointObject")
    path = HERE / "Czesio-Mockup.FCStd"
    assert assembly_dependencies(path, check=True) == {
        HERE / "Fixed-Head.FCStd",
        HERE.parents[1] / "assemblies/Czesio.FCStd",
        HERE.parents[1] / "assemblies/Controllers.FCStd",
    }
    scene = App.openDocument(str(path))
    model = scene.MockupModel.LinkedObject.Document
    check_plates(model)
    check_fasteners(model)
    check_head(model)
    check_installation(scene, model)


if __name__ == "__main__":
    main()
