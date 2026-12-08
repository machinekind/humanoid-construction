"""Build the RoboParty CNC drawings in a FreeCAD GUI session (TechDraw 1.1)."""

import json
import math
import time
from contextlib import chdir
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
import Part
import TechDraw  # noqa: F401 -- registers the native document types
import TechDrawGui
from drawing_dimensions import (
    Projection,
    dimension_text,
    dot,
    model_number,
    plain_text,
    source_origin,
    sub,
    unit,
)
from drawing_layout import text_offsets, trailing_text
from drawing_template import FONT, write_template

V = App.Vector


def wait_views(views):
    for i in range(3000):
        Gui.updateGui()
        if i > 4 and all(v.getVisibleEdges() for v in views):
            return
        time.sleep(0.01)
    raise ValueError(
        f"TechDraw projection timed out: "
        f"{[(v.Label, list(v.getGeometricCenter()), len(v.getVisibleEdges())) for v in views]}"
    )


def geometry(view):
    edges = []
    bounds = []
    for i in range(len(view.getVisibleEdges())):
        edge = view.getEdgeByIndex(i)
        curve = edge.Curve
        ends = [list(v.Point)[:2] for v in edge.Vertexes]
        if isinstance(curve, Part.Circle):
            edge_data = ["circle", list(curve.Center)[:2], curve.Radius]
        elif isinstance(curve, Part.Ellipse):
            edge_data = ["ellipse", list(curve.Center)[:2], curve.MajorRadius, curve.MinorRadius]
        elif isinstance(curve, Part.Line):
            edge_data = ["line"]
        else:
            edge_data = [type(curve).__name__]
        edges.append([*edge_data, ends])
        box = edge.BoundBox
        bounds.append((box.XMin, box.YMin, box.XMax, box.YMax))
    points = [
        list(view.getVertexByIndex(i).Point)[:2] for i in range(len(view.getVisibleVertexes()))
    ]
    return {
        "vertices": points,
        "edges": edges,
        "bounds": bounds,
        "center": list(view.getGeometricCenter()),
    }


def projections(doc, page, model, sources):
    views = []
    for source in sources:
        view = doc.addObject("TechDraw::DrawViewPart", "View")
        view.Label = source["name"]
        view.Source = [model]
        page.addView(view)
        rows = source["rotation"]
        view.Direction = V(*(r[2] for r in rows))
        view.XDirection = V(*(r[0] for r in rows))
        view.ScaleType = "Custom"
        view.Scale = source["scale"]
        view.SeamVisible = False
        view.SmoothVisible = True
        view.ViewObject.ArcCenterMarks = False
        view.ViewObject.LineWidth = 0.25
        view.ViewObject.FaceTransparency = 100
        views.append(view)
    doc.recompute()
    wait_views(views)
    for view, source in zip(views, sources):
        view.X, view.Y = source_origin(source, view.getGeometricCenter())
    doc.recompute()
    return views


def artwork_point(g):
    if g["kind"] == "Arc":
        return g["cx"], g["cy"]
    if g["kind"] == "Segment":
        return (g["x1"] + g["x2"]) / 2, (g["y1"] + g["y2"]) / 2
    if g["kind"] == "Polygone":
        return g["points"][0]
    return g["x"], g["y"]


def artwork_owner(g, projections):
    # A display block ends with the model's view matrix and display-state details.
    # Annotations preceding that matrix and cosmetic threads following the previous
    # matrix share a block. Their position distinguishes the two adjacent views.
    block = g["block"]
    available = range(max(0, block - 1), min(len(projections), block + 1))
    point = artwork_point(g)

    def distance(i):
        p = projections[i]
        target = p.local(point)
        return min(math.dist(target, v) for v in p.vertices) * p.scale

    return min(available, key=distance)


def tangent_diameter(doc, model, view, source, physical, dim):
    match, _, _, _ = dimension_text(dim["formatted"])
    if not match or match["prefix"] not in ("", "⌀") or match["suffix"].strip():
        return None
    resolved = physical.dimension(dim)
    if resolved and resolved[0] != "Diameter":
        return None
    segments = [g for g in dim["graphics"] if g["kind"] == "Segment"]
    arrows = [g for g in dim["graphics"] if g["kind"] == "Polygone"]
    if len(segments) < 2 or len(arrows) != 2:
        return None
    ends = [physical.local((g["x1"], g["y1"])) for g in segments[:2]]
    diameter = float(match["number"])
    if abs(math.dist(*ends) - diameter) > 0.0001:
        return None
    middle = [(a + b) / 2 for a, b in zip(*ends)]
    direction = unit(sub(*ends))
    for g in segments[:2]:
        extension = sub((g["x1"], g["y1"]), (g["x2"], g["y2"]))
        if math.hypot(*extension) < 0.001 or abs(dot(unit(extension), direction)) > 0.0001:
            return None
    u = V(*(row[0] * direction[0] + row[1] * direction[1] for row in source["rotation"]))
    center = view.getGeometricCenter()
    candidates = []
    for i, edge in enumerate(model.LinkedObject.Shape.Edges, 1):
        try:
            curve = edge.Curve
        except TypeError:
            # A degenerate edge at the pole of a surface has no 3D curve.
            continue
        if not isinstance(curve, Part.Circle) or abs(2 * curve.Radius - diameter) > 0.0001:
            continue
        offset = curve.Center - center
        projected = [offset.dot(V(*(r[j] for r in source["rotation"]))) for j in (0, 1)]
        if math.dist(projected, middle) < 0.0001 and abs(u.dot(curve.Axis)) < 0.00001:
            candidates.append((edge.Length, i))
    if not candidates:
        return None
    # The arm drawing dimensions the full generating circle. On the trimmed
    # model neither of its theoretical tangent points is a silhouette vertex.
    index = max(candidates)[1]
    obj = doc.addObject("Part::Line", "TheoreticalDiameter")
    obj.Label = "Tangent points of the generating circle"
    obj.addProperty(
        "App::PropertyLinkSub", "Profile", "Drawing", "Circular profile supplying centre and radius"
    )
    obj.Profile = model, [f"Edge{index}"]
    curve = f"Model.LinkedObject.Shape.Edge{index}.Curve"
    for axis, component in zip("XYZ", u):
        for end, sign in ((1, 1), (2, -1)):
            obj.setExpression(
                f"{axis}{end}",
                f"{curve}.Center.{axis.lower()} + ({component * sign:.12g}) * {curve}.Radius",
            )
    # Put the drafting line in front of the solid so HLR keeps both ends.
    # This displacement is along the projection axis and does not change
    # either witness on the sheet.
    obj.Placement = App.Placement(
        view.Direction * model.LinkedObject.Shape.BoundBox.DiagonalLength, App.Rotation()
    )
    obj.Visibility = False
    return obj, ends


def add_artwork(doc, page, views, physical, decorations):
    from drawing_artwork import native_examples, restore

    if not any(decorations):
        return
    examples = native_examples(doc, page, wait_views)
    for view, projection, marks in zip(views, physical, decorations):
        restore(
            view,
            projection,
            marks,
            examples,
            (page.Template.Width.Value, page.Template.Height.Value),
        )
    doc.recompute()
    wait_views(views)


def attach_position(obj, view, xy):
    for axis, pos in zip(("X", "Y"), xy):
        offset = pos - getattr(view, axis).Value
        obj.setExpression(axis, f"{view.Name}.{axis} + ({offset:.9f} mm)")


def annotation(page, view, text, xy, angle, height, name):
    doc = page.Document
    obj = doc.addObject("TechDraw::DrawViewAnnotation", name)
    page.addView(obj)
    obj.Text = text.splitlines()
    obj.Font = FONT
    obj.TextSize = height * 0.65
    obj.LineSpace = 1
    obj.Rotation = math.degrees(angle) % 360
    obj.TextColor = (0.0, 0.0, 0.0)
    attach_position(obj, view, xy)
    return obj


def view_arrow(page, view, marks, targets):
    for g in list(marks):
        if g["kind"] == "Polygone":
            tip = g["points"][0]
            shaft = next(
                s
                for s in marks
                if s["kind"] == "Segment" and math.dist(tip, (s["x1"], s["y1"])) < 0.001
            )
            obj = leader(page, view, tip, (shaft["x2"], shaft["y2"]))
            obj.Label = "View arrow"
            marks.remove(shaft)
        elif g["kind"] == "Texte":
            pt = (g["x"] + g.get("width", 1.5) / 2, g["y"] + g["hauteur"] * 0.67)
            obj = annotation(page, view, g["texte"], pt, g["angle"], g["hauteur"], "ArrowLabel")
            obj.Label = g["texte"]
            targets.append((obj, g))


def source_property(obj, group):
    obj.addProperty(
        "App::PropertyString", "SourceText", "SolidWorks", "Formatted text in the source drawing"
    )
    obj.SourceText = group["formatted"]
    if group["label"]:
        obj.Label = group["label"]
    obj.Label2 = str(group["number"])


def ink(g):
    color = g.get("color", "#000000")
    return tuple(int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))


def leader(page, view, start, end):
    obj = page.Document.addObject("TechDraw::DrawLeaderLine", "Leader")
    obj.LeaderParent = view
    page.addView(obj)
    obj.AutoHorizontal = False
    obj.StartSymbol = "Filled arrow"
    obj.EndSymbol = "None"
    obj.X = (start[0] - view.X.Value) / view.Scale
    obj.Y = (start[1] - view.Y.Value) / view.Scale
    obj.WayPoints = [V(0, 0, 0), V(end[0] - start[0], start[1] - end[1], 0)]
    obj.ViewObject.LineWidth = 0.16
    return obj


def callout(page, view, di, support):
    graphics = di["graphics"]
    line = next(g for g in graphics if g["kind"] == "Segment")
    start, end = (line["x1"], line["y1"]), (line["x2"], line["y2"])
    obj = leader(page, view, start, end)
    obj.Label = "Hole leader"
    obj.addProperty(
        "App::PropertyLinkSubHidden",
        "HoleEdge",
        "Drawing",
        "Projected hole supporting this callout",
    )
    obj.HoleEdge = view, support
    text = [g for g in graphics if g["kind"] == "Texte" and g["texte"]]
    first = text[0]
    obj.ViewObject.Color = ink(first)
    direction = (math.cos(first["angle"]), math.sin(first["angle"]))
    # The source supplies a baseline start and end; a TechDraw annotation is
    # positioned by the centre of its text box.
    first_line = [
        g
        for g in text
        if abs((g["x"] - first["x"]) * direction[1] - (g["y"] - first["y"]) * direction[0]) < 0.02
    ]
    span = max(
        dot(sub((g["x"], g["y"]), (first["x"], first["y"])), direction) + g.get("width", 0)
        for g in first_line
    )
    xy = (
        first["x"] + direction[0] * span / 2 - direction[1] * first["hauteur"] * 0.35,
        first["y"] + direction[1] * span / 2 + direction[0] * first["hauteur"] * 0.35,
    )
    anno = annotation(
        page, view, plain_text(di["formatted"]), xy, first["angle"], first["hauteur"], "HoleCallout"
    )
    anno.TextColor = ink(first)
    anno.addProperty("App::PropertyLinkHidden", "Leader", "Drawing")
    anno.Leader = obj
    source_property(anno, di)
    return anno


def nominal_radius(page, view, di, targets):
    # The arm drawing points between the R27 and R29 edges of the design
    # variant. R28.50 exists on the released STEP, which has a different outline.
    # Keep the original nominal and limits together as an editable drawing note.
    text = [g for g in di["graphics"] if g["kind"] == "Texte" and g["texte"]]
    lines = [g for g in di["graphics"] if g["kind"] == "Segment"]
    _, bare, upper, lower = dimension_text(di["formatted"])
    primary = text[0]
    note = annotation(
        page,
        view,
        bare,
        (primary["x"], primary["y"]),
        primary["angle"],
        primary["hauteur"],
        "NominalRadius",
    )
    note.TextColor = ink(primary)
    source_property(note, di)
    note.addProperty("App::PropertyString", "ReferenceNote", "Drawing")
    note.ReferenceNote = "The design model has R27 and R29 at this rim. R28.50 is specified on the drawing and present on the released STEP."
    for i, g in enumerate(lines):
        arrow = leader(page, view, (g["x1"], g["y1"]), (g["x2"], g["y2"]))
        arrow.ViewObject.Color = ink(primary)
        if i:
            arrow.StartSymbol = "None"
            arrow.Label = "Radius centre line"
        else:
            arrow.Label = "Nominal radius leader"
            note.addProperty("App::PropertyLinkHidden", "Leader", "Drawing")
            note.Leader = arrow
    targets.append((note, primary))
    for name, value, g in zip(
        ("UpperDeviation", "LowerDeviation"), (upper, lower), text[1:3], strict=True
    ):
        limit = annotation(page, view, value, (g["x"], g["y"]), g["angle"], g["hauteur"], name)
        limit.TextColor = ink(g)
        note.addProperty("App::PropertyLinkHidden", name, "Drawing")
        setattr(note, name, limit)
        targets.append((limit, g))
    return note


def dimension_position(di):
    text = next(g for g in di["graphics"] if g["kind"] == "Texte" and g["texte"])
    u = math.cos(text["angle"]), math.sin(text["angle"])
    return text["x"] + u[0] * text.get("width", 0) / 2, text["y"] + u[1] * text.get("width", 0) / 2


def decimals(number):
    return len(number.partition(".")[2])


def tolerance_format(number):
    sign = "+" if number.startswith("+") else ""
    return f"%{sign}.{decimals(number)}f"


def add_dimension(page, view, di, result, targets):
    kind, refs, _ = result
    match, bare, upper, lower = dimension_text(di["formatted"])
    text = next(g for g in di["graphics"] if g["kind"] == "Texte" and g["texte"])
    if kind == "Thread":
        obj = callout(page, view, di, refs)
        targets.append((obj, text))
        return obj
    if kind == "NominalRadius":
        return nominal_radius(page, view, di, targets)
    if kind == "Annotation":
        g = di["graphics"][0]
        obj = annotation(
            page, view, bare, dimension_position(di), g["angle"], g["hauteur"], "ViewLabel"
        )
        source_property(obj, di)
        targets.append((obj, text))
        return obj
    if kind in ("ExtentX", "ExtentY"):
        dim = page.Document.addObject("TechDraw::DrawViewDimExtent", "DiameterExtent")
        page.addView(dim)
        dim.Type = "Distance" + kind[-1]
        dim.DirExtent = int(kind == "ExtentY")
        dim.References2D = [(view, refs)]
        dim.Source = [(view, refs)]
    else:
        dim = page.Document.addObject("TechDraw::DrawViewDimension", "Dimension")
        dim.Type = kind
        dim.References2D = [(view, refs)]
        page.addView(dim)
    source_property(dim, di)
    prefix = match["prefix"]
    suffix = match["suffix"].removeprefix("°") if kind.startswith("Angle") else match["suffix"]
    tail, runs = trailing_text(di)
    if tail:
        # A depth or pattern note following stacked limits belongs after the
        # limits. TechDraw places native tolerances after the whole FormatSpec.
        suffix = suffix.removesuffix(tail).rstrip()
    dim.FormatSpec = prefix + f"%.{decimals(match['number'])}f" + suffix
    dim.ShowUnits = False
    dim.ViewObject.Font = FONT
    dim.ViewObject.Fontsize = 2.25
    dim.ViewObject.Arrowsize = 4.08
    dim.ViewObject.LineWidth = 0.15
    dim.ViewObject.Color = ink(text)
    if upper and lower:
        dim.EqualTolerance = False
        dim.OverTolerance = float(upper)
        dim.UnderTolerance = float(lower)
        dim.FormatSpecOverTolerance = tolerance_format(upper)
        dim.FormatSpecUnderTolerance = tolerance_format(lower)
    x, y = dimension_position(di)
    dim.X = x - view.X.Value
    dim.Y = y - view.Y.Value
    targets.append((dim, text))
    if tail:
        g = runs[0]
        end = runs[-1]
        angle = g["angle"]
        span = dot(
            sub((end["x"], end["y"]), (g["x"], g["y"])), (math.cos(angle), math.sin(angle))
        ) + end.get("width", 0)
        xy = (g["x"] + math.cos(angle) * span / 2, g["y"] + math.sin(angle) * span / 2)
        note = annotation(page, view, tail, xy, angle, g["hauteur"], "DimensionNote")
        note.TextColor = ink(g)
        note.Label = "Depth or pattern note"
        note.addProperty("App::PropertyLinkHidden", "Dimension", "Drawing")
        note.Dimension = dim
        targets.append((note, g))
    return dim


def place_text(page, targets, height, layout):
    # Many hole notes have the same words and lie next to one another. Mark
    # each label with a transient export colour to identify its own glyphs.
    # The source colours are restored before the document is saved.
    by_color = {}
    original = []
    for i, (obj, text) in enumerate(targets, 1):
        rgb = (32 + i, 67, 179)
        name = "TextColor" if obj.TypeId == "TechDraw::DrawViewAnnotation" else "Color"
        props = obj if name == "TextColor" else obj.ViewObject
        original.append((props, name, getattr(props, name)))
        setattr(props, name, tuple(channel / 255 for channel in rgb))
        by_color["#" + bytes(rgb).hex()] = (obj, text)
    try:
        for _ in range(3):
            for _frame in range(5):
                Gui.updateGui()
                time.sleep(0.015)
            TechDrawGui.exportPageAsSvg(page, str(layout))
            corrections = list(text_offsets(layout, height, by_color))
            if not corrections:
                break
            for obj, (dx, dy) in corrections:
                if obj.TypeId == "TechDraw::DrawViewAnnotation":
                    view = next(o for o in obj.OutList if o.TypeId == "TechDraw::DrawViewPart")
                    attach_position(obj, view, (obj.X.Value + dx, obj.Y.Value + dy))
                else:
                    obj.X = obj.X.Value + dx
                    obj.Y = obj.Y.Value + dy
            page.Document.recompute()
    finally:
        for props, name, color in original:
            setattr(props, name, color)


def build(sheet, target, scratch, svg=None):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    number = target.stem.removesuffix("-drawing")
    part = App.openDocument(
        str(target.parent.parent / "parts" / "cnc" / (model_number(number) + ".FCStd"))
    )
    doc = App.newDocument("Drawing")
    try:
        # FreeCAD resolves App::Link paths relative to their owning document.
        doc.saveAs(str(target))
        doc.UnitSystem = "Metric small parts & CNC (mm, mm/min)"
        doc.Label = number + " drawing"
        model = doc.addObject("App::Link", "Model")
        model.LinkedObject = part.Body
        model.Label = model_number(number)
        model.Visibility = False
        page = doc.addObject("TechDraw::DrawPage", "Page")
        page.Label = sheet["sheet"]
        page.addProperty(
            "App::PropertyString", "SourceDrawing", "SolidWorks", "Original drawing filename"
        )
        page.SourceDrawing = sheet["file"]
        template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
        frame = Path(scratch) / (number + "-template.svg")
        write_template(sheet, frame)
        # The document embeds PageResult. Keep only the member name as the
        # authoring template path so the sheet is also editable in another checkout.
        with chdir(frame.parent):
            template.Template = frame.name
        page.Template = template
        sources = sheet["views"]
        views = projections(doc, page, model, sources)
        physical = [Projection(source, geometry(view)) for source, view in zip(sources, views)]
        for i, (view, source) in enumerate(zip(views, sources)):
            theory = [
                line
                for di in source["dimensions"]
                if (line := tangent_diameter(doc, model, view, source, physical[i], di))
            ]
            if theory:
                view.Source = [model, *(line for line, _ in theory)]
                doc.recompute()
                wait_views([view])
                physical[i] = Projection(source, geometry(view))
                view.X, view.Y = physical[i].origin
                # The endpoints supply the witnesses. The diameter itself is
                # not an outline of the solid and is not printed.
                for _, ends in theory:
                    for j, edge in enumerate(physical[i].edges):
                        if (
                            edge[0] == "line"
                            and len(edge[-1]) == 2
                            and all(min(math.dist(p, q) for q in edge[-1]) < 0.0001 for p in ends)
                        ):
                            view.formatGeometricEdge(j, 0, 0.18, (0.0, 0.0, 0.0), False)
                            break
                    else:
                        raise ValueError(f"{number}: tangent witnesses were not projected")
        decorations = [[] for _ in views]
        targets = []
        for g in sheet["extra"]:
            i = artwork_owner(g, physical)
            decorations[i].append(g)
        for view, marks in zip(views, decorations):
            view_arrow(page, view, marks, targets)
        add_artwork(doc, page, views, physical, decorations)
        doc.recompute()
        wait_views(views)
        for i, (view, source) in enumerate(zip(views, sources)):
            proj = Projection(source, geometry(view))
            # Expose an authored centre-line endpoint only when a dimension
            # needs it. Never snap to an unrelated vertex.
            for g in decorations[i]:
                if g["kind"] == "Segment":
                    for end in (1, 2):
                        pt = proj.local((g[f"x{end}"], g[f"y{end}"]))
                        proj.construction_vertex(pt)
            known = len(proj.vertices) - len(proj.datums)
            used = {}
            resolved = []
            for di in source["dimensions"]:
                result = physical[i].dimension(di) or proj.dimension(di)
                if result is None and (number, di["number"]) == ("RB000155_01", 239):
                    result = "NominalRadius", [], None
                if result is None:
                    raise ValueError(f"{number} {source['name']} {di['number']}: {di['formatted']}")
                kind, refs, actual = result
                final = []
                for ref in refs:
                    if ref.startswith("Vertex") and int(ref[6:]) in proj.datums:
                        j = int(ref[6:])
                        if j not in used:
                            view.makeCosmeticVertex(V(*proj.datums[j], 0))
                            used[j] = f"Vertex{known + len(used)}"
                        ref = used[j]
                    final.append(ref)
                resolved.append((di, (kind, final, actual)))
            if used:
                doc.recompute()
                wait_views([view])
            for di, result in resolved:
                add_dimension(page, view, di, result, targets)
        doc.recompute()
        Gui.activeDocument().getObject(page.Name).show()
        for _ in range(15):
            Gui.updateGui()
        layout = Path(scratch) / (number + "-layout.svg")
        # In SolidWorks the label anchor is a baseline origin; TechDraw uses
        # the centre of its typeset text box, including limits and symbols.
        # Measure the actual native glyph positions with the selected fonts.
        place_text(page, targets, sheet["size"][1], layout)
        for note, _ in targets:
            if "Dimension" in note.PropertiesList:
                dim = note.Dimension
                owner = dim.References2D[0][0]
                for axis in ("X", "Y"):
                    offset = (
                        getattr(note, axis).Value
                        - getattr(owner, axis).Value
                        - getattr(dim, axis).Value
                    )
                    note.setExpression(
                        axis, f"{owner.Name}.{axis}+{dim.Name}.{axis}+({offset:.7f} mm)"
                    )
        doc.recompute()
        Gui.updateGui()
        if svg:
            TechDrawGui.exportPageAsSvg(page, str(svg))
        doc.save()
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(part.Name)


def run(work, destination, check):
    from check_drawings import compare

    sheets = json.loads((work / "sheets.json").read_text(encoding="utf-8"))
    for number, sheet in sheets.items():
        path = destination / (number + "-drawing.FCStd")
        if not check:
            build(sheet, path, work)
            continue
        previous = set(App.listDocuments())
        doc = App.openDocument(str(path))
        try:
            views = compare(doc, path, sheet)
            count = sum(len(view["dimensions"]) for view in sheet["views"])
            print(
                f"Compared {number}: {len(views)} views and {count} dimensions or callouts",
                flush=True,
            )
        finally:
            App.closeDocument(doc.Name)
            for name in set(App.listDocuments()) - previous:
                App.closeDocument(name)
