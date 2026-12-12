"""Compare native TechDraw sheets, live dimension references and manufacturing callouts."""

import math
import re
import time
from pathlib import Path
from zipfile import ZipFile

from drawing_dimensions import dimension_text, plain_text, source_origin
from drawing_layout import trailing_text
from drawing_template import field_name, working_title


def check_profile(dim, model, path):
    import Part

    refs = dim.References3D
    if len(refs) != 1:
        raise ValueError(f"{path}: {dim.Label} has no generating profile")
    owner, names = refs[0]
    # Older sheets measured the endpoints of a line with a separate Profile link.
    if owner is not None and owner.TypeId == "Part::Line" and "Profile" in owner.PropertiesList:
        if tuple(names) != ("Vertex1", "Vertex2") or not owner.ExpressionEngine:
            raise ValueError(f"{path}: {dim.Label} has no linked tangent points")
        owner, names = owner.Profile or (None, ())
    elif dim.Type != "Diameter":
        raise ValueError(f"{path}: {dim.Label} has no diameter reference")
    name = names[0] if len(names) == 1 else ""
    if owner != model or not re.fullmatch(r"Edge[1-9][0-9]*", name):
        raise ValueError(f"{path}: {dim.Label} has an unresolved generating profile {name!r}")
    edge = owner.getSubObject(name)
    try:
        circular = (
            edge is not None
            and not edge.isNull()
            and edge.ShapeType == "Edge"
            and isinstance(edge.Curve, Part.Circle)
        )
    except TypeError:  # Degenerate edges have no 3D curve.
        circular = False
    if not circular:
        raise ValueError(f"{path}: {dim.Label} needs a circular profile at {name}")


def dimension_references(obj):
    return obj.Source if obj.TypeId == "TechDraw::DrawViewDimExtent" else obj.References2D


def check_measurement(obj, views, path):
    label = f"{path}: {obj.Label}"
    refs = dimension_references(obj)
    if not refs or obj.Arbitrary or obj.ArbitraryTolerances:
        raise ValueError(f"{label}: missing measurement")
    for owner, names in refs:
        if owner not in views or not names:
            raise ValueError(f"{label}: missing projection reference")
        for name in names:
            if not name and obj.MeasureType == "True":
                continue  # The 3D profile supplies the diameter.
            match = re.fullmatch(r"(Edge|Vertex)([0-9]+)", name)
            if not match:
                raise ValueError(f"{label}: unsupported reference {name!r}")
            lookup = owner.getEdgeByIndex if match[1] == "Edge" else owner.getVertexByIndex
            try:
                resolved = lookup(int(match[2]))
            except (IndexError, RuntimeError, ValueError) as error:
                raise ValueError(f"{label}: missing {name}") from error
            if resolved is None:
                raise ValueError(f"{label}: missing {name}")
    measured = obj.getRawValue()
    if not math.isfinite(measured) or measured <= 0:
        raise ValueError(f"{label}: invalid measurement {measured}")


def wait_for_projections(doc, page, views, dimensions, path):
    import FreeCADGui as Gui
    from PySide import QtCore

    Gui.activeDocument().getObject(page.Name).show()
    # On opening a saved sheet Qt finishes hidden-line removal asynchronously.
    # A cosmetic edge can appear before the model edges and dimension values.
    doc.recompute()
    deadline = time.monotonic() + 45
    while True:
        QtCore.QCoreApplication.processEvents()
        if all(v.getVisibleEdges() for v in views) and all(o.getRawValue() > 0 for o in dimensions):
            break
        if time.monotonic() > deadline:
            missing = [o.Label2 for o in dimensions if o.getRawValue() <= 0]
            raise ValueError(f"{path}: missing projected measurements {missing}")
        time.sleep(0.025)


def check_page(doc, path):
    import FreeCAD as App

    from cad_frames import source_frame

    pages = doc.findObjects("TechDraw::DrawPage")
    if len(pages) != 1:
        raise ValueError(f"{path}: expected one sheet")
    page = pages[0]
    number = path.stem.removesuffix("-drawing")
    expected = path.parent.parent / "parts" / "cnc" / (number + ".FCStd")
    linked = doc.Model.LinkedObject
    if (
        linked is None
        or Path(linked.Document.FileName).resolve() != expected.resolve()
        or linked.Name != "Body"
    ):
        raise ValueError(f"{path}: wrong CNC model")
    if not doc.Model.Placement.isSame(source_frame(linked).inverse(), 1e-6):
        raise ValueError(f"{path}: the drawing link does not restore the manufacturing frame")
    views = [v for v in page.Views if v.TypeId == "TechDraw::DrawViewPart"]
    if not views or any(doc.Model not in view.Source for view in views):
        raise ValueError(f"{path}: missing model projection")
    if not page.Template or not page.Template.EditableTexts:
        raise ValueError(f"{path}: missing editable title block")
    fields = page.Template.EditableTexts
    if fields != working_title(fields, linked):
        raise ValueError(f"{path}: title block does not match model revision, mass or quantity")
    frame = page.Template.Template
    with ZipFile(path) as archive:
        if Path(frame).name != frame or frame not in archive.namelist():
            raise ValueError(f"{path}: title block needs an external template")
    dimensions = [o for o in page.Views if o.isDerivedFrom("TechDraw::DrawViewDimension")]
    if not dimensions:
        raise ValueError(f"{path}: no dimensions on the sheet")
    if App.GuiUp:
        wait_for_projections(doc, page, views, dimensions, path)
    for obj in dimensions:
        if obj.MeasureType == "True":
            check_profile(obj, doc.Model, path)
        check_measurement(obj, views, path)
    for obj in page.Views:
        if not obj.isValid():
            raise ValueError(f"{path}: {obj.Label} is invalid")
    return page, views


def compare(doc, path, sheet):
    page, views = check_page(doc, path)
    if (
        page.Label != sheet["sheet"]
        or page.SourceDrawing != sheet["file"]
        or len(views) != len(sheet["views"])
    ):
        raise ValueError(f"{path}: sheet identity or view count differs")
    for got, wanted in zip((page.Template.Width.Value, page.Template.Height.Value), sheet["size"]):
        if not math.isclose(got, wanted, abs_tol=1e-6):
            raise ValueError(f"{path}: sheet size differs")
    title = {
        name: g["texte"]
        for g in sheet["paper"]
        if g["kind"] == "Texte" and g["texte"] and (name := field_name(g, sheet["size"][0]))
    }
    if page.Template.EditableTexts != working_title(title, doc.Model.LinkedObject):
        raise ValueError(f"{path}: title-block fields differ from the working drawing")
    source_groups = {
        d["number"]: (view, d) for view, s in zip(views, sheet["views"]) for d in s["dimensions"]
    }
    annotations = {int(o.Label2): o for o in page.Views if "SourceText" in o.PropertiesList}
    if source_groups.keys() != annotations.keys() or len(annotations) != sum(
        "SourceText" in o.PropertiesList for o in page.Views
    ):
        raise ValueError(f"{path}: a drawing dimension or callout is missing or duplicated")
    for view, source in zip(views, sheet["views"]):
        center = source_origin(source, view.getGeometricCenter())
        if (
            view.Label != source["name"]
            or abs(view.Scale - source["scale"]) > 1e-9
            or math.dist((view.X.Value, view.Y.Value), center) > 0.003
        ):
            raise ValueError(f"{path}: wrong scale or position of {view.Label}")
        for vector, j in ((view.Direction, 2), (view.XDirection, 0)):
            if math.dist(vector, [row[j] for row in source["rotation"]]) > 1e-6:
                raise ValueError(f"{path}: wrong projection of {view.Label}")
        if not view.getVisibleEdges():
            raise ValueError(f"{path}: empty projection {view.Label}")
    for number, (view, group) in source_groups.items():
        obj = annotations[number]
        label = f"{path.stem} / {view.Label} / {number}"
        match, bare, upper, lower = dimension_text(group["formatted"])
        if obj.SourceText != group["formatted"]:
            raise ValueError(f"{label}: different source callout")
        if obj.TypeId == "TechDraw::DrawViewAnnotation":
            if "\n".join(obj.Text) != plain_text(group["formatted"]):
                raise ValueError(f"{label}: different manufacturing or view note")
            if len(obj.Text) > 1 and obj.LineSpace < 100:
                raise ValueError(f"{label}: multiline callout has less than single spacing")
            if match:
                leader = obj.Leader
                projected, sub = leader.HoleEdge
                if (
                    leader.LeaderParent != view
                    or projected != view
                    or not sub
                    or not sub[0].startswith("Edge")
                ):
                    raise ValueError(f"{label}: missing hole reference")
                edge = view.getEdgeByIndex(int(sub[0][4:]))
                if not (hasattr(edge.Curve, "Radius") or hasattr(edge.Curve, "MajorRadius")):
                    raise ValueError(f"{label}: hole reference is no longer circular")
            continue
        if not obj.isDerivedFrom("TechDraw::DrawViewDimension") or not match:
            raise ValueError(f"{label}: expected a native dimension")
        if any(owner != view for owner, _ in dimension_references(obj)):
            raise ValueError(f"{label}: dimension is attached to the wrong view")
        nominal = match["number"]
        precision = len(nominal.partition(".")[2])
        measured = obj.getRawValue()
        if (
            not math.isfinite(measured)
            or abs(measured - float(nominal)) > 0.5 * 10**-precision + 0.00001
        ):
            raise ValueError(f"{label}: FreeCAD measures {measured}, drawing specifies {nominal}")
        if (
            abs(obj.OverTolerance.Value - float(upper or 0)) > 1e-6
            or abs(obj.UnderTolerance.Value - float(lower or 0)) > 1e-6
        ):
            raise ValueError(f"{label}: wrong tolerance")
        for value, spec in (
            (upper, obj.FormatSpecOverTolerance),
            (lower, obj.FormatSpecUnderTolerance),
        ):
            if value:
                sign = "+" if value.startswith("+") else ""
                places = len(value.partition(".")[2])
                if spec != f"%{sign}.{places}f":
                    raise ValueError(f"{label}: wrong displayed tolerance precision")
        tail, _ = trailing_text(group)
        if tail:
            notes = [
                o for o in page.Views if "Dimension" in o.PropertiesList and o.Dimension == obj
            ]
            if len(notes) != 1 or "\n".join(notes[0].Text) != tail:
                raise ValueError(f"{label}: missing depth or pattern note following the limits")
        suffix = match["suffix"].removesuffix(tail).rstrip() if tail else match["suffix"]
        if obj.Type.startswith("Angle"):
            suffix = suffix.removeprefix("°")
        if obj.FormatSpec != match["prefix"] + f"%.{precision}f" + suffix:
            raise ValueError(f"{label}: missing or altered dimension text")
    return views
