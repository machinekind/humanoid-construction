"""Make an embedded TechDraw title block from the SolidWorks sheet format."""

import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
FREECAD = "https://www.freecad.org/wiki/index.php?title=Svg_Namespace"
FONT = "Noto Serif CJK SC"


def working_title(fields, body):
    """Keep the original captions but use the linked revision and one robot's BOM."""
    from parts_index import installed_parts

    fields = dict(fields)
    fields["PartName"] = re.sub(r"^RB\d{6}_\d{2}", body.PartNumber, fields["PartName"])
    # FreeCAD stores density in kg/mm³ and volume in mm³.
    density = body.ShapeMaterial.getPhysicalValue("Density").Value
    fields["Mass"] = f"{body.Shape.Volume * density:.3f}"
    if "Quantity" in fields:
        model = Path(body.Document.FileName).resolve()
        fields["Quantity"] = f"{installed_parts(model.parents[2])[model]}件"
    return fields


def field_name(g, width):
    text = g["texte"]
    x, y = g["x"] - width, g["y"]
    if re.match(r"RB\d{6}_\d{2}", text):
        return "PartName"
    if re.fullmatch(r"\d+\s*件", text):
        return "Quantity"
    if 45 < y < 54 and -105 < x < -55:
        return "Material"
    if 23 < y < 30 and re.fullmatch(r"\d+:\d+", text):
        return "Scale"
    if 23 < y < 30 and re.fullmatch(r"\d+(?:\.\d+)?", text):
        return "Mass"
    if 5 < y < 9 and text.isdecimal():
        if -105 < x < -94:
            return "SheetCount"
        if -90 < x < -82:
            return "SheetNumber"


def write_template(sheet, path):
    from PySide.QtGui import QFont, QFontMetricsF

    font = QFont(FONT)
    font.setPixelSize(1000)
    metrics = QFontMetricsF(font)
    ET.register_namespace("", SVG)
    ET.register_namespace("freecad", FREECAD)
    width, height = sheet["size"]
    svg = ET.Element(
        f"{{{SVG}}}svg",
        width=f"{width:g}mm",
        height=f"{height:g}mm",
        viewBox=f"0 0 {width:g} {height:g}",
    )
    for g in sheet["paper"]:
        if g["kind"] == "Segment":
            ET.SubElement(
                svg,
                "line",
                x1=f"{g['x1']:.5f}",
                y1=f"{height - g['y1']:.5f}",
                x2=f"{g['x2']:.5f}",
                y2=f"{height - g['y2']:.5f}",
                stroke="black",
                attrib={"stroke-width": "0.25"},
            )
        elif g["kind"] == "Texte" and g["texte"]:
            x, y = g["x"], height - g["y"]
            height_mm = g["hauteur"]
            nominal_width = metrics.horizontalAdvance(g["texte"]) * height_mm / 1000
            width_ratio = g.get("width", nominal_width) / nominal_width if nominal_width else 1
            # Qt's SVG renderer ignores textLength. Keep the baseline and the
            # source glyph run width, also for the rotated registration labels.
            attrs = {
                "x": f"{x:.5f}",
                "y": f"{y:.5f}",
                "font-family": FONT,
                "font-size": f"{height_mm:.4f}",
                "transform": (
                    f"translate({x:.5f},{y:.5f}) rotate({-math.degrees(g['angle']):.5f}) "
                    f"scale({width_ratio:.6f},1) translate({-x:.5f},{-y:.5f})"
                ),
            }
            field = field_name(g, width)
            if field:
                attrs[f"{{{FREECAD}}}editable"] = field
            text = ET.SubElement(svg, "text", attrs)
            ET.SubElement(text, "tspan").text = g["texte"]
        elif g["kind"] != "Texte":
            raise ValueError(f"Unsupported sheet-format primitive {g['kind']}")
    ET.ElementTree(svg).write(path, encoding="utf-8", xml_declaration=True)
