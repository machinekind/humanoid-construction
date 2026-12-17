"""Run the offline head checks inside the FreeCAD Python environment."""

import csv
import io
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

import numpy as np
import clearance
import loads
import neck
from loads import App, CAD

HERE = Path(__file__).resolve().parent


def bill(head):
    """Count complete purchased units, excluding rotor and captive ball submodels."""
    controllers = App.openDocument(str(CAD / "assemblies/Controllers.FCStd"))
    try:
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
                assert (
                    instances.pop("igubal-Ball")
                    == instances["KBRM-03"] + instances["KBLM-03"]
                )
                assert instances["DM-J3507-2EC"] == 3
            total = 0.0
            for number, count in sorted(instances.items()):
                obj = bodies[number]
                mass = ""
                if name == "Head":
                    kg = loads.component(obj).mass
                    if number in ("KBRM-03", "KBLM-03"):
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
    """Check all forward rays from the working pupils and the bench substitute."""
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
        pupils = [
            clearance.transformed(o.Shape, head.Oak.Placement)
            for o in head.Oak.LinkedObject.Group
            if o.Name.startswith("Pupil")
        ]
        assert len(pupils) == 3
        front = max(
            o.Shape.optimalBoundingBox(False).XMax
            for o in (head.Crown, head.Jaw, head.LeftTemple, head.RightTemple)
        )
        # The nominal pupil plane and shell share the same moving frame.
        gap = min(s.optimalBoundingBox(False).XMax for s in pupils) - front
        print(f"Nominal pupil plane ahead of shell by {gap:.2f} mm")
        assert gap > 4.5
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
