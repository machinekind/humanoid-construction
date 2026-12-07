"""Generate the Markdown parts catalog from the native FreeCAD documents."""

import argparse
from itertools import groupby
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

CAD = Path(__file__).resolve().parents[1] / "cad"
SECTIONS = {"parts": "Robot parts", "fixtures": "Calibration fixtures", "components": "Components"}


def model_files(cad=CAD):
    for section in SECTIONS:
        yield from sorted((cad / section).rglob("*.FCStd"),
                          key=lambda path: (path.parent, path.stem))


def model_properties(path):
    """Read the library object's string properties, or a plain document's label."""
    try:
        with ZipFile(path) as archive, archive.open("Document.xml") as stream:
            doc = ElementTree.parse(stream).getroot()
    except (BadZipFile, KeyError) as error:
        raise ValueError(f"{path} is not a FreeCAD document. See Getting started in README.md.") from error
    for props in doc.findall("ObjectData/Object/Properties"):
        if props.find("Property[@name='PartNumber']") is not None:
            return {p.get("name"): p.find("String").get("value", "")
                    for p in props.findall("Property") if p.find("String") is not None}
    label = doc.find("Properties/Property[@name='Label']/String")
    return {"Label": label.get("value", "") if label is not None else path.stem}


def render(cad):
    lines = ["# Parts catalog", "",
             "Browse the FreeCAD documents by part number or name. This index is generated",
             "from their labels and locations by [parts_index.py](../tools/parts_index.py).", ""]
    current_section = None
    for folder, paths in groupby(model_files(cad), key=lambda path: path.parent):
        relative = folder.relative_to(cad)
        section = relative.parts[0]
        if section != current_section:
            lines.extend([f"## {SECTIONS[section]}", ""])
            current_section = section
        if len(relative.parts) > 1:
            heading = " / ".join("CNC" if name == "cnc" else name.capitalize()
                                 for name in relative.parts[1:])
            lines.extend([f"### {heading}", ""])
        for path in paths:
            props = model_properties(path)
            number = props.get("PartNumber") or path.stem
            label = (props.get("Label") or number).removeprefix(number + " - ")
            title = label if number in label else f"{number} — {label}"
            title = " ".join(title.splitlines()).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
            target = quote(path.relative_to(cad).as_posix())
            lines.append(f"- [{title}]({target})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report an out-of-date catalog")
    args = parser.parse_args()
    index = CAD / "README.md"
    content = render(CAD)
    if args.check:
        if not index.is_file() or index.read_text(encoding="utf-8") != content:
            parser.exit(1, "The parts catalog needs updating. Run python3 tools/parts_index.py.\n")
    else:
        index.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
