"""Generate the Markdown parts catalog from the native FreeCAD documents."""

import argparse
import csv
from collections import Counter
from itertools import groupby
from pathlib import Path, PureWindowsPath
from urllib.parse import quote
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

CAD = Path(__file__).resolve().parents[1] / "cad"
SECTIONS = {"parts": "Robot parts", "fixtures": "Calibration fixtures", "components": "Components"}

# RoboParty loose kit V1.1.3, items 68–88. Keep head types distinct.
KIT_FASTENERS = {
    "SHCS-M2.5x8": 20, "SHCS-M3x6": 20, "SHCS-M3x8": 80, "SHCS-M3x10": 80,
    "SHCS-M3x12": 50, "SHCS-M3x16": 80, "SHCS-M4x8": 200, "SHCS-M4x10": 100,
    "SHCS-M4x12": 100, "SHCS-M4x14": 20, "SHCS-M5x10": 80, "SHCS-M5x12": 100,
    "SHCS-M5x14": 100, "SHCS-M6x16": 2, "Pin-4x18": 30, "Pin-4x22": 30,
    "SHCS-M6x12": 2, "LowHead-M4x12": 20, "LowHead-M5x16": 20, "LowHead-M4x8": 20,
    "Standoff-M3x15": 10,
}


def model_files(cad=CAD):
    for section in SECTIONS:
        yield from sorted((cad / section).rglob("*.FCStd"),
                          key=lambda path: (path.parent, path.stem))


def assembly_files(cad=CAD):
    return sorted((cad / "assemblies").rglob("*.FCStd"))


def drawing_files(cad=CAD):
    return sorted((cad / "drawings").glob("*-drawing.FCStd"))


def read_document(path):
    try:
        with ZipFile(path) as archive, archive.open("Document.xml") as stream:
            return ElementTree.parse(stream).getroot()
    except (BadZipFile, ElementTree.ParseError, KeyError) as error:
        raise ValueError(f"{path} is not a FreeCAD document. See Getting started in README.md.") from error


def model_properties(path):
    """Read the library object's string properties, or a plain document's label."""
    doc = read_document(path)
    for props in doc.findall("ObjectData/Object/Properties"):
        if props.find("Property[@name='PartNumber']") is not None:
            return {p.get("name"): p.find("String").get("value", "")
                    for p in props.findall("Property") if p.find("String") is not None}
    label = doc.find("Properties/Property[@name='Label']/String")
    return {"Label": label.get("value", "") if label is not None else path.stem}


def assembly_dependencies(path, *, check=False, cad=CAD, object_names=None):
    """Read external references and, when requested, resolve their files and object names."""
    doc = read_document(path)
    dependencies = set()
    if object_names is None:
        object_names = {}
    local_names = {obj.get("name") for obj in doc.findall("Objects/Object")}
    for obj in doc.findall("ObjectData/Object"):
        for prop in obj.findall("Properties/Property"):
            for link in prop.iter("XLink"):
                filename = link.get("file")
                target = link.get("name")
                if not filename:
                    if check and prop.get("name") in {"LinkedObject", "Reference1", "Reference2"}:
                        origin = f"{path}: {obj.get('name')}.{prop.get('name')}"
                        if target not in local_names:
                            raise ValueError(f"{origin} has no local link target {target!r}")
                        if any("?" in sub.get("value", "") for sub in link.findall("Sub")):
                            raise ValueError(f"{origin} contains an unresolved geometry reference")
                    continue
                relative = PureWindowsPath(filename)
                target_path = (path.parent / relative.as_posix()).resolve()
                dependencies.add(target_path)
                if check:
                    origin = f"{path}: {obj.get('name')}.{prop.get('name')}"
                    if relative.anchor or not target_path.is_relative_to(cad.resolve()):
                        raise ValueError(f"{origin} links outside the CAD library: {filename}")
                    if not target_path.is_file():
                        raise ValueError(f"{origin} links to missing file {filename}")
                    if target_path not in object_names:
                        tree = read_document(target_path)
                        object_names[target_path] = {o.get("name") for o in tree.findall("Objects/Object")}
                    if target not in object_names[target_path]:
                        raise ValueError(f"{origin} links to missing object {filename}#{target}")
    return dependencies


def check_cross_reference(path, paths_by_number):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if "part_number" not in (rows.fieldnames or ()):
            raise ValueError(f"{path}: missing part_number column")
        for row in rows:
            number = row["part_number"]
            if number not in paths_by_number:
                raise ValueError(f"{path}:{rows.line_num}: unknown local part number {number!r}")


def installed_parts(cad):
    """Follow assembly members, counting each placement of a subassembly separately."""
    assemblies = {path.resolve() for path in assembly_files(cad)}
    counts = Counter()
    moving = Counter()

    def visit(path, root, parents):
        if (path, root) in parents:
            raise ValueError(f"{path}: circular assembly link")
        objects = {o.get("name"): o for o in read_document(path).findall("ObjectData/Object")}
        pending = [root]
        seen = set()
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            seen.add(name)
            if name not in objects:
                raise ValueError(f"{path}: missing assembly member {name!r}")
            obj = objects[name]
            pending.extend(child.get("value") for child in
                           obj.findall("Properties/Property[@name='Group']/LinkList/Link"))
            link = obj.find("Properties/Property[@name='LinkedObject']/XLink")
            if link is None or not link.get("file"):
                continue
            target = (path.parent / PureWindowsPath(link.get("file")).as_posix()).resolve()
            if target in assemblies:
                visit(target, link.get("name"), parents | {(path, root)})
            elif link.get("name") in {"Ball", "Rotor", "KitRotor"}:
                # The split inner ring and rotating flange ship with the outer body.
                moving[target] += 1
            else:
                counts[target] += 1

    visit((cad / "assemblies/Roboto.FCStd").resolve(), "Assembly", set())
    for path in counts.keys() | moving.keys():
        if (path.stem.startswith("DM-J") or path.stem == "Bearing-G8" or path in moving) and moving[path] != counts[path]:
            raise ValueError(f"{path}: {counts[path]} bodies and {moving[path]} moving inserts")
    return counts


def render(cad, *, check_references=False):
    lines = ["# Parts catalog", "",
             "Each entry links to a FreeCAD model, and a CNC part that has a drawing also",
             "links to its [drawing](drawings/README.md). This page is generated by",
             "[parts_index.py](../tools/parts_index.py), so do not edit it by hand. If you have",
             "a RoboParty SolidWorks filename, find its local part number in the",
             "[cross-reference](solidworks-index.csv).", "",
             "One drive includes its output flange. One spherical bearing includes its",
             "inner ring. A zero quantity indicates a reference or spare model.", "",
             "[Choosing a model](migration.md#choosing-a-model) ·",
             "[Mounting references for components](components/README.md)", ""]
    object_names = {}
    quantities = installed_parts(cad)
    drawings_by_model = {}
    for drawing in drawing_files(cad):
        models = assembly_dependencies(drawing, check=check_references, cad=cad, object_names=object_names)
        for model in models:
            drawings_by_model.setdefault(model, []).append(drawing)
    paths_by_number = {}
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
        show_quantity = section != "fixtures"
        hardware = relative.as_posix() == "components/fasteners"
        if hardware:
            lines.extend([
                "Compare the installed hardware with items 68–88 of the",
                "[V1.1.3 kit](https://github.com/Roboparty/roboto_origin/tree/"
                "d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs).",
                "**Extra** is the quantity needed beyond the listed stock. Items 85–87",
                "are counted as low heads. Check head height before substitution.", "",
                "| Model | In [Roboto](assemblies/Roboto.FCStd) | In kit | Extra |",
                "| --- | ---: | ---: | ---: |",
            ])
        elif show_quantity:
            lines.extend(["| Model | Quantity in [Roboto](assemblies/Roboto.FCStd) |",
                          "| --- | ---: |"])
        for path in paths:
            props = model_properties(path)
            number = props.get("PartNumber") or path.stem
            if number in paths_by_number:
                raise ValueError(f"Duplicate PartNumber {number!r} in {paths_by_number[number]} and {path}")
            paths_by_number[number] = path
            label = (props.get("Label") or number).removeprefix(number + " - ")
            title = label if number in label else f"{number} — {label}"
            title = " ".join(title.splitlines()).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
            target = quote(path.relative_to(cad).as_posix())
            link = f"[{title}]({target})"
            for drawing in drawings_by_model.get(path.resolve(), []):
                link += f" · [Drawing]({quote(drawing.relative_to(cad).as_posix())})"
            if hardware:
                used, supplied = quantities[path.resolve()], KIT_FASTENERS.get(number, 0)
                lines.append(f"| {link} | {used} | {supplied} | {max(0, used - supplied)} |")
            elif show_quantity:
                lines.append(f"| {link} | {quantities[path.resolve()]} |")
            else:
                lines.append(f"- {link}")
        lines.append("")
    if check_references:
        check_cross_reference(cad / "solidworks-index.csv", paths_by_number)
        for path in assembly_files(cad):
            assembly_dependencies(path, check=True, cad=cad, object_names=object_names)
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the catalog, cross-reference and CAD links")
    args = parser.parse_args()
    index = CAD / "README.md"
    try:
        content = render(CAD, check_references=args.check)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"{error}\n")
    if args.check:
        if not index.is_file() or index.read_text(encoding="utf-8") != content:
            parser.exit(1, "The parts catalog needs updating. Run python3 tools/parts_index.py.\n")
    else:
        index.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
