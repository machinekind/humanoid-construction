"""Cut a planar section through a FreeCAD document and measure overlaps.

    freecadcmd section.py --pass <document.FCStd> <out.svg> point=X,Y,Z normal=X,Y,Z [option=value ...]

    point=X,Y,Z    a point on the cutting plane
    normal=X,Y,Z   plane normal, pointing at the viewer
    up=X,Y,Z       direction shown as up (default 0,0,1)
    only=REGEX     cut only solids whose "path | part" matches
    datum=REGEX    give point, normal and up in the frame of the first matching
                   solid, to cut two revisions at the same place on one part
    window=W,H     drawn area centred on the point (default: fitted to the cut);
                   solids cut outside it are left out
    gaps=MM        widest gap between two cut solids to measure (default 2)
    fill=REGEX=#FILL[/#OUTLINE]
                   colours for matching solids instead of the saved one; repeatable

Lengths are millimetres in the frame of the document. Each cut solid becomes
one path filled with the colour saved for its part. Where two cut solids
occupy the same space, the shared area is hatched and the shared volume is
printed, so the drawing shows an intersection only where the models have one.
Where two cut solids come close without touching, the narrowest gap in the
plane is printed.

The drawing is in millimetres with the point at its origin. <out>.json lists
where each cut solid and each overlap lies and the two ends of each gap, for
placing leaders, labels and dimension lines.
"""

import json
import re
from pathlib import Path

import FreeCAD as App
import Part

from linked_solids import part_name, run, saved_colours, solids

DEFLECTION = 0.01  # mm
SMALLEST_OVERLAP = 0.001  # mm³, below this two solids only touch
SMALLEST_GAP = 0.001  # mm
OVERLAP_FILL, OVERLAP_HATCH = "#B13F3C", "#FFB3A5"  # see references/machinekind-style.md
OUTLINE = "#0d0f10"


def parse_arguments(words):
    """Read option=value words; FreeCAD keeps words that start with a dash."""
    options = {"point": None, "normal": None, "up": "0,0,1", "only": "", "datum": "", "window": "", "gaps": "2", "fill": []}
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

    paths, cut, report = [], [], {"solids": [], "overlaps": [], "gaps": []}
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
        cut.append((name, shape, face))

    widest = float(options["gaps"])
    for first in range(len(cut)):
        for second in range(first + 1, len(cut)):
            near = App.BoundBox(cut[first][1].BoundBox)
            near.enlarge(widest)
            if not near.intersect(cut[second][1].BoundBox):
                continue
            shared = cut[first][1].common(cut[second][1])
            if shared.Volume < SMALLEST_OVERLAP:
                distance, ends, _ = cut[first][2].distToShape(cut[second][2])
                if SMALLEST_GAP < distance <= widest:
                    report["gaps"].append({
                        "between": [cut[first][0], cut[second][0]], "gap_mm": round(distance, 3),
                        "ends": [[round((end - point).dot(right), 3), round(-(end - point).dot(up), 3)] for end in ends[0]],
                    })
                    print(f"gap {distance:.3f} mm: {cut[first][0]}  x  {cut[second][0]}", flush=True)
                continue
            entry = {"between": [cut[first][0], cut[second][0]], "volume_mm3": round(shared.Volume, 3)}
            face = plane.common(shared)
            if face.Faces:
                data, entry["centre"], area = outline(face, point, right, up)
                entry["area_mm2"] = round(area, 3)
                paths.append(f'<path fill="url(#overlap)" stroke="{OVERLAP_HATCH}" d="{data}"/>')
            report["overlaps"].append(entry)
            print(f"overlap {entry['volume_mm3']} mm³: {cut[first][0]}  x  {cut[second][0]}", flush=True)

    if options["window"]:
        box = [-width / 2, -height / 2, width, height]
    else:
        corners = [(face.BoundBox.getPoint(i) - point) for _, _, face in cut for i in range(8)]
        xs, ys = [c.dot(right) for c in corners], [-c.dot(up) for c in corners]
        margin = 0.03 * max(max(xs) - min(xs), max(ys) - min(ys))
        box = [min(xs) - margin, min(ys) - margin, max(xs) - min(xs) + 2 * margin, max(ys) - min(ys) + 2 * margin]
    step = max(box[2], box[3]) / 90
    report["view_box"] = [round(value, 3) for value in box]

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:.3f}" for v in box)}"'
        f' width="{box[2]:.3f}mm" height="{box[3]:.3f}mm" fill-rule="evenodd"'
        f' stroke-width="1" stroke-linejoin="round">\n'
        f'<style>path {{ vector-effect: non-scaling-stroke }}</style>\n'
        f'<pattern id="overlap" width="{step:.4f}" height="{step:.4f}" patternUnits="userSpaceOnUse"'
        f' patternTransform="rotate(45)"><rect width="{step:.4f}" height="{step:.4f}" fill="{OVERLAP_FILL}"/>'
        f'<rect width="{step / 3:.4f}" height="{step:.4f}" fill="{OVERLAP_HATCH}"/></pattern>\n'
        + "\n".join(paths) + "\n</svg>\n"
    )
    output.with_suffix(".json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"{output}  {len(cut)} solids cut, {len(report['overlaps'])} overlaps,"
          f" {len(report['gaps'])} gaps, drawing {box[2]:.1f} x {box[3]:.1f} mm", flush=True)


# FreeCAD imports the script as a module, so there is no "__main__" to test for.
run(main, __doc__)
