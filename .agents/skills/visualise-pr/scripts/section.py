"""Cut a planar section through a FreeCAD document.

    freecadcmd section.py --pass <document.FCStd> <out.svg> point=X,Y,Z normal=X,Y,Z [option=value ...]

    point=X,Y,Z    a point on the cutting plane
    normal=X,Y,Z   plane normal, pointing at the viewer
    up=X,Y,Z       direction shown as up (default 0,0,1)
    only=REGEX     cut only solids whose "path | part" matches
    datum=REGEX    give point, normal and up in the frame of the first matching
                   solid, to cut two revisions at the same place on one part
    window=W,H     drawn area centred on the point (default: fitted to the cut);
                   solids cut outside it are left out
    fill=REGEX=#FILL[/#OUTLINE]
                   colours for matching solids instead of the saved one; repeatable

Lengths are millimetres in the frame of the document. Each cut solid becomes
one path filled with the colour saved for its part.

The drawing is in millimetres with the point at its origin. <out>.json lists
the centre and area of each cut face for labels.
"""

import json
import re
from pathlib import Path

import FreeCAD as App
import Part

from linked_solids import part_name, run, saved_colours, solids

DEFLECTION = 0.01  # mm
OUTLINE = "#0d0f10"


def parse_arguments(words):
    """Read option=value words; FreeCAD keeps words that start with a dash."""
    options = {"point": None, "normal": None, "up": "0,0,1", "only": "", "datum": "", "window": "", "fill": []}
    for word in words[2:]:
        key, _, value = word.partition("=")
        if key not in options:
            raise SystemExit(f"unknown option {word!r}\n\n{__doc__}")
        if key == "fill":
            options["fill"].append(value)
        else:
            options[key] = value
    if len(words) < 2 or not (options["point"] and options["normal"]):
        raise SystemExit(__doc__)
    return words[0], Path(words[1]), options


def vector(text):
    return App.Vector(*(float(value) for value in text.split(",")))


def outline(shape, point, right, up):
    """Return SVG path data for the faces of a planar shape, and their centre."""
    commands, centre, area = [], App.Vector(), 0.0
    for face in shape.Faces:
        for wire in face.Wires:
            points = wire.discretize(Deflection=DEFLECTION)
            pairs = [f"{(p - point).dot(right):.3f} {-(p - point).dot(up):.3f}" for p in points]
            commands.append("M" + "L".join(pairs) + "Z")
        centre += face.CenterOfMass * face.Area
        area += face.Area
    centre = centre * (1 / area) - point
    return "".join(commands), [round(centre.dot(right), 3), round(-centre.dot(up), 3)], area


def main(words):
    document, output, options = parse_arguments(words)
    found = list(solids(document))
    frame = App.Placement()
    if options["datum"]:
        datum = next((s for s in found if re.search(options["datum"], f"{s[0]} | {part_name(s[1])}")), None)
        if datum is None:
            raise SystemExit(f"no solid matches datum={options['datum']}")
        frame = datum[2].Placement
    point = frame.multVec(vector(options["point"]))
    normal = frame.Rotation.multVec(vector(options["normal"])).normalize()
    right = frame.Rotation.multVec(vector(options["up"])).cross(normal).normalize()
    up = normal.cross(right)

    wanted = [s for s in found
              if not options["only"] or re.search(options["only"], f"{s[0]} | {part_name(s[1])}")]
    reach = max((s[2].BoundBox.getPoint(i) - point).Length for s in wanted for i in range(8))
    plane = Part.Face(Part.Wire(Part.makeCircle(reach * 1.1, point, normal)))
    if options["window"]:
        width, height = (float(value) for value in options["window"].split(","))
        corner = point - right * (width / 2) - up * (height / 2)
        plane = Part.Face(Part.makePolygon(
            [corner, corner + right * width, corner + right * width + up * height, corner + up * height, corner]))

    paths, cut, report = [], [], {"solids": []}
    for labels, source, shape in wanted:
        face = plane.common(shape)
        if not face.Faces:
            continue
        name = f"{labels} | {part_name(source)}"
        colours = "#%02x%02x%02x" % tuple(saved_colours(source)[0]), OUTLINE
        for rule in options["fill"]:
            pattern, _, chosen = rule.rpartition("=")
            if re.search(pattern, name):
                colours = (chosen.split("/") + [OUTLINE])[:2]
        data, centre, area = outline(face, point, right, up)
        paths.append(f'<path fill="{colours[0]}" stroke="{colours[1]}" d="{data}"><title>{name}</title></path>')
        report["solids"].append({"path": labels, "part": part_name(source), "centre": centre, "area_mm2": round(area, 3)})
        cut.append(face)

    if options["window"]:
        box = [-width / 2, -height / 2, width, height]
    else:
        corners = [(face.BoundBox.getPoint(i) - point) for face in cut for i in range(8)]
        xs, ys = [c.dot(right) for c in corners], [-c.dot(up) for c in corners]
        margin = 0.03 * max(max(xs) - min(xs), max(ys) - min(ys))
        box = [min(xs) - margin, min(ys) - margin, max(xs) - min(xs) + 2 * margin, max(ys) - min(ys) + 2 * margin]
    report["view_box"] = [round(value, 3) for value in box]

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:.3f}" for v in box)}"'
        f' width="{box[2]:.3f}mm" height="{box[3]:.3f}mm" fill-rule="evenodd"'
        f' stroke-width="1" stroke-linejoin="round">\n'
        f'<style>path {{ vector-effect: non-scaling-stroke }}</style>\n'
        + "\n".join(paths) + "\n</svg>\n"
    )
    output.with_suffix(".json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"{output}  {len(cut)} solids cut, drawing {box[2]:.1f} x {box[3]:.1f} mm", flush=True)


# FreeCAD imports the script as a module, so there is no "__main__" to test for.
run(main, __doc__)
