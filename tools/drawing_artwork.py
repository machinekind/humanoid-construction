"""Restore editable centre marks, pitch circles and thread arcs as native TechDraw cosmetics."""

import math
from copy import deepcopy
from io import BytesIO
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import FreeCAD as App
import Part


def native_examples(doc, page, wait):
    # FreeCAD 1.1 exposes individual cosmetic objects as C++ pointers. Use its
    # value-based property API for a batch. Obtain the three record formats
    # from the installed workbench so its native geometry defaults are retained.
    plate = doc.addObject("Part::Feature", "TemporaryPlate")
    plate.Shape = Part.makePlane(1, 1)
    view = doc.addObject("TechDraw::DrawViewPart", "TemporaryProjection")
    view.Source = [plate]
    view.Direction = App.Vector(0, 0, 1)
    view.XDirection = App.Vector(1, 0, 0)
    page.addView(view)
    doc.recompute()
    wait([view])
    view.makeCosmeticLine(App.Vector(), App.Vector(2, 0, 0))
    view.makeCosmeticCircle(App.Vector(), 2)
    view.makeCosmeticCircleArc(App.Vector(), 2, 0, 90)
    with ZipFile(BytesIO(view.dumpPropertyContent("CosmeticEdges"))) as prop:
        root = ET.fromstring(prop.read("Persistence.xml"))
    examples = root.findall("CosmeticEdgeList/CosmeticEdge")
    if len(examples) != 3:
        raise ValueError("TechDraw did not serialize its line, circle and arc")
    doc.removeObject(view.Name)
    doc.removeObject(plate.Name)
    return dict(zip(("Segment", "Circle", "Arc"), examples))


def point(element, xy):
    element.attrib.update(X=repr(xy[0]), Y=repr(xy[1]), Z="0")


def printable_segment(g, size):
    a = (g["x1"], g["y1"])
    b = (g["x2"], g["y2"])
    lower, upper = 0.0, 1.0
    for start, end, limit in zip(a, b, size):
        delta = end - start
        if abs(delta) < 1e-12:
            if not 0 <= start <= limit:
                return None
        else:
            near, far = sorted((-start / delta, (limit - start) / delta))
            lower = max(lower, near)
            upper = min(upper, far)
    if lower >= upper:
        return None
    return [tuple(x + t * (y - x) for x, y in zip(a, b)) for t in (lower, upper)]


def restore(view, projection, marks, examples, size):
    root = ET.Element("Content")
    group = ET.SubElement(root, "CosmeticEdgeList")
    for g in marks:
        if g["kind"] not in ("Segment", "Arc"):
            continue
        kind = "Circle" if g.get("cercle") else g["kind"]
        obj = deepcopy(examples[kind])
        if kind == "Segment":
            # One source centre line crosses 55 metres. Its printed length is
            # the full sheet width, as in the RB000170 production PDF.
            span = printable_segment(g, size)
            if not span:
                continue
            a, b = map(projection.local, span)
            if math.dist(a, b) < 0.00001:
                continue
            # TechDraw persists lines and full circles in Qt coordinates (Y
            # down). Circular arcs store their OCC coordinates (Y up).
            for elt, (x, y) in zip(obj.findall("Points/Point"), (a, b), strict=True):
                point(elt, (x, -y))
        else:
            c = projection.local((g["cx"], g["cy"]))
            radius = g["r"] / projection.scale
            point(obj.find("Center"), c if kind == "Arc" else (c[0], -c[1]))
            obj.find("Radius").set("value", repr(radius))
            if kind == "Arc":
                start = g["a0"] % math.tau
                sweep = (g["a1"] - g["a0"]) % math.tau
                for field, angle in (
                    ("Start", start),
                    ("Middle", start + sweep / 2),
                    ("End", start + sweep),
                ):
                    point(
                        obj.find(field),
                        (c[0] + radius * math.cos(angle), c[1] + radius * math.sin(angle)),
                    )
                obj.find("StartAngle").set("value", repr(start))
                obj.find("EndAngle").set("value", repr((start + sweep) % math.tau))
                obj.find("Large").set("value", str(int(sweep > math.pi)))
        obj.find("CosmeticTag").set("value", str(uuid4()))
        obj.find("Style").set("value", "3" if g.get("trait") == "CENTER" else "0")
        obj.find("Weight").set("value", "0.18")
        obj.find("Color").set("value", g.get("color", "#000000"))
        group.append(obj)
    group.set("count", str(len(group)))
    content = BytesIO()
    with ZipFile(content, "w") as archive:
        archive.writestr("Persistence.xml", ET.tostring(root, encoding="utf-8"))
    view.restorePropertyContent("CosmeticEdges", content.getvalue())
