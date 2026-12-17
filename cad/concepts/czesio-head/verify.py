"""Run the offline head checks inside the FreeCAD Python environment."""

import argparse
import csv
import io
import struct
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import clearance
import cost
import loads
import neck
import numpy as np
from loads import CAD, App
from oak4 import ALUMINIUM, GLASS, MASK

HERE = Path(__file__).resolve().parent


def uniform_finishes(path):
    """Read installed face colours even when FreeCAD runs without view providers."""
    finishes = {}
    with ZipFile(path) as archive:
        gui = ET.fromstring(archive.read("GuiDocument.xml"))
        for view in gui.iter("ViewProvider"):
            colours = view.find(
                "Properties/Property[@name='OverrideColorList']/ColorList"
            )
            if colours is None or not colours.get("file"):
                continue
            # FreeCAD 1.1 stores a count followed by one packed RGBA value per face.
            raw = archive.read(colours.get("file"))
            count, *values = (v for (v,) in struct.iter_unpack("<I", raw))
            material = view.find("Properties/Property[@name='ShapeMaterial']")[0]
            colour = int(material.get("diffuseColor"))
            if count and len(values) == count and set(values) == {colour}:
                finishes[view.get("name")] = (colour, count)
    return finishes


def check_camera_finish(head):
    """Keep the linked camera's own finishes visible in the head assembly."""
    with ZipFile(head.FileName) as archive:
        gui = ET.fromstring(archive.read("GuiDocument.xml"))
        link = gui.find(".//ViewProvider[@name='Oak']/Properties")
        override = link.find("Property[@name='OverrideMaterial']")[0]
        assert override.get("value") == "false"
        assert not link.find("Property[@name='OverrideColorList']")[0].get("file")
    with ZipFile(head.Oak.LinkedObject.Document.FileName) as archive:
        gui = ET.fromstring(archive.read("GuiDocument.xml"))
        for name, colour in (
            ("Housing", ALUMINIUM),
            ("Lip", ALUMINIUM),
            ("Mask", MASK),
            ("Window", GLASS),
        ):
            props = gui.find(f".//ViewProvider[@name='{name}']/Properties")
            materials = props.find("Property[@name='ShapeAppearance']/MaterialList")
            # FreeCAD 1.1 stores count, ambient RGBA and diffuse RGBA first.
            raw = archive.read(materials.get("file"))
            count, _, diffuse = struct.unpack_from("<III", raw)
            assert count == 1 and diffuse >> 8 == int(colour, 16), name
            if name == "Window":
                transparency = props.find("Property[@name='Transparency']")[0]
                assert 0 < int(transparency.get("value")) < 100


def check_finishes(head, controllers):
    """Match the visible shell and structure to the installed chest and shoulders."""
    chest = uniform_finishes(CAD / "assemblies/czesio/Chest.FCStd")
    front = chest["Component001"][0]  # RB000171_01
    bracket = chest["Component002"][0]  # RB000160_02
    check_camera_finish(head)
    for doc in (head, controllers):
        finishes = uniform_finishes(doc.FileName)
        for link in doc.findObjects("App::Link"):
            body = link.LinkedObject
            spec = getattr(body, "MaterialSpecification", "")
            if not spec.startswith(("PA12", "Aluminium")):
                continue
            target = front if spec.startswith("PA12") else bracket
            count = len(body.Shape.Faces)
            assert finishes.get(link.Name) == (target, count), link.Label
            assert link.ColoredElements and set(link.ColoredElements[1]) == {
                f"Face{i + 1}" for i in range(count)
            }, link.Label


def bill(head):
    """Count complete purchased units, excluding rotor and captive ball submodels."""
    controllers = App.openDocument(str(CAD / "assemblies/Controllers.FCStd"))
    try:
        check_finishes(head, controllers)
        table = io.StringIO()
        out = csv.writer(table, lineterminator="\n")
        out.writerow(
            ["module", "part", "quantity", "estimated_total_g", "source", "drawing"]
        )
        for name, doc in (("Head", head), ("Controllers", controllers)):
            instances = Counter()
            bodies = {}
            for link in doc.findObjects("App::Link"):
                obj = link.LinkedObject
                if obj.Name == "Rotor":
                    continue
                number = Path(obj.Document.FileName).stem
                instances[number] += 1
                bodies[number] = obj
            if name == "Head":
                assert instances.pop("igubal-Ball") == instances["KBRM-03"] == 4
                assert instances["Stud-M3x30"] == 2 and instances["Nut-M3"] == 4
                assert instances["OAK-4-D-Wide"] == 1
                assert instances["DM-J3507-2EC"] == 3
            total = 0.0
            for number, count in sorted(instances.items()):
                obj = bodies[number]
                mass = ""
                if name == "Head":
                    kg = loads.component(obj).mass
                    if number == "KBRM-03":
                        kg += loads.component(bodies["igubal-Ball"]).mass
                    total += kg * count
                    mass = f"{1000 * kg * count:.2f}"
                src = Path(obj.Document.FileName).resolve().relative_to(CAD)
                drawing = ""
                if number.startswith("Neck-") or number == "Controller-Tray":
                    drawing = f"drawings/{number}-drawing.FCStd"
                    from parts_index import assembly_dependencies

                    assert (CAD / src) in assembly_dependencies(
                        HERE / drawing, check=True
                    )
                if number == "DM-J3507-2EC":
                    number += " (48 V)"
                out.writerow(
                    [name, number, count, mass, "../../" + src.as_posix(), drawing]
                )
            if name == "Head":
                np.testing.assert_allclose(
                    total, loads.installed(loads.weigh(head)).mass, rtol=1e-8
                )
        return table.getvalue()
    finally:
        App.closeDocument(controllers.Name)


def optics_and_fixture(head):
    """Check the three glass apertures, front clearance and the bench substitute."""
    doc = App.openDocument(str(CAD / "parts/head/Neck-OAK-Dummy.FCStd"))
    try:
        body = loads.component(doc.Body)
        np.testing.assert_allclose(body.mass, loads.CAMERA, atol=0.0002)
        np.testing.assert_allclose(
            body.centre, loads.component(head.Oak.LinkedObject).centre, atol=0.025
        )
        dummy = clearance.transformed(doc.Body.Shape, head.Oak.Placement)
        for link in head.Face.Group:
            if link.TypeId == "App::Link" and link != head.Oak:
                assert clearance.penetration(dummy, link.Shape) < 0.001, link.Label
        camera = head.Oak.LinkedObject.Document
        pane = camera.Window.Shape
        openings = sorted(
            (f.CenterOfMass.y, f.CenterOfMass.z, np.sqrt(f.Area / np.pi))
            for f in pane.Faces
            if abs(f.CenterOfMass.x - 46.67) < 1e-5 and f.Area > 100
        )
        np.testing.assert_allclose(
            openings, [(-37.5, 21.52, 8), (0, 21.52, 7.5), (37.5, 21.52, 8)], atol=1e-4
        )
        np.testing.assert_allclose(
            camera.StatusLED.Shape.CenterOfGravity[:], [46.55, 0, 5.91], atol=1e-4
        )
        glass = pane.optimalBoundingBox(False).XMax
        pupils = [
            o.Shape.optimalBoundingBox(False)
            for o in camera.Objects
            if o.Name.startswith("Pupil")
        ]
        assert len(pupils) == 3 and all(b.XMax < glass for b in pupils)
        np.testing.assert_allclose(
            sorted((b.Center.y, b.Center.z) for b in pupils),
            [(y, z) for y, z, _ in openings],
            atol=1e-4,
        )
        front = max(
            o.Shape.optimalBoundingBox(False).XMax
            for o in (head.Crown, head.Jaw, head.LeftTemple, head.RightTemple)
        )
        # The STEP defines the rear mask and glass, not optical entrance pupils.
        origin = head.Oak.Placement.Base.x
        np.testing.assert_allclose(
            [origin + 46.67 - front, origin + glass - front], [3.72, 4.25], atol=0.01
        )
        print(f"Front glass ahead of shell by {origin + glass - front:.2f} mm")
    finally:
        App.closeDocument(doc.Name)


def compare_xml(path, xml):
    # Allow roundoff between OCCT builds when computing moments.
    reference = list(ET.parse(path).iter())
    calculated = list(ET.fromstring(xml).iter())
    for left, right in zip(reference, calculated, strict=True):
        assert left.tag == right.tag and left.keys() == right.keys(), path
        for key, value in left.items():
            current = right.get(key)
            if value == current:
                continue
            np.testing.assert_allclose(
                np.array(value.split(), float),
                np.array(current.split(), float),
                rtol=2e-6,
                atol=2e-9,
            )


def main(write_bom=False):
    from parts_index import assembly_dependencies

    path = CAD / "assemblies/Head.FCStd"
    assert assembly_dependencies(HERE / "Czesio-Head.FCStd", check=True) == {
        CAD / "assemblies" / f"{name}.FCStd"
        for name in ("Czesio", "Controllers", "Head")
    }
    head = App.openDocument(str(path))
    try:
        parts = loads.weigh(head)
        bom = bill(head)
        if write_bom:
            (HERE / "bom.csv").write_text(bom, encoding="utf-8")
            return
        assert (HERE / "bom.csv").read_text(encoding="utf-8") == bom, (
            "Regenerate bom.csv"
        )
        cost.check(bom)
        neck.check()
        loads.check(parts)
        compare_xml(HERE / "head-locked.urdf", loads.frozen_link(parts, (0, 0, 0)))
        compare_xml(HERE / "head-inertia.xml", loads.articulated(parts))
        optics_and_fixture(head)
        clearance.mechanism(head)
        clearance.service(head)
        clearance.neutral(head)
        clearance.sweep(head)
        clearance.torso(head)
    finally:
        App.closeDocument(head.Name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write-bom", action="store_true")
    main(cli.parse_args().write_bom)
