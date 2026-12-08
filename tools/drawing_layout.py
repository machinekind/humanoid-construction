"""Place TechDraw text at the original sheet baselines."""

import math
from xml.etree import ElementTree as ET


def baseline(text):
    angle = text["angle"]
    return (
        text["x"] - 0.25 * text["hauteur"] * math.sin(angle),
        text["y"] + 0.25 * text["hauteur"] * math.cos(angle),
    )


def compact(text):
    return "".join(text.split())


def exported_runs(filename, height):
    root = ET.parse(filename)
    content = next(g for g in root.iter() if g.get("id") == "DrawingContent")
    factor = float(root.getroot().get("viewBox").split()[3]) / height
    runs = []
    for group in content.iter():
        transform = group.get("transform", "")
        if not transform.startswith("matrix("):
            continue
        a, b, c, d, tx, ty = map(float, transform[7:-1].split(","))
        for node in group:
            if node.tag.rsplit("}", 1)[-1] != "text" or not node.text or not node.text.strip():
                continue
            x, y = float(node.get("x")), float(node.get("y"))
            xy = ((a * x + c * y + tx) / factor, height - (b * x + d * y + ty) / factor)
            runs.append((compact(node.text), xy, node.get("fill", group.get("fill", "")).lower()))
    return runs


def text_offsets(filename, height, targets):
    runs = exported_runs(filename, height)
    for color, (obj, text) in targets.items():
        wanted = compact(text["texte"])
        point = baseline(text)
        options = []
        for printed, xy, ink in runs:
            if ink != color:
                continue
            if (
                printed == wanted
                or (len(printed) > 1 and wanted.startswith(printed))
                or printed.startswith(wanted)
            ):
                distance = math.dist(point, xy)
                options.append((distance, xy))
        if options:
            distance, xy = min(options)
            if distance > 0.09:
                yield obj, (point[0] - xy[0], point[1] - xy[1])


def trailing_text(group):
    raw = group["formatted"]
    if "</STACK>" not in raw:
        return "", []
    from drawing_dimensions import plain_text

    tail = plain_text(raw.rsplit("</STACK>", 1)[1].strip())
    if not tail:
        return "", []
    runs = []
    for g in reversed(group["graphics"]):
        if g["kind"] != "Texte" or not g["texte"]:
            continue
        if compact(g["texte"]) not in compact(tail):
            break
        runs.append(g)
    if not runs:
        raise ValueError(f"No printed text for {tail!r}")
    return tail, list(reversed(runs))
