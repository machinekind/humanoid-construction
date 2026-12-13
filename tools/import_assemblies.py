"""Import or compare a separate reference copy of the RoboParty SolidWorks assemblies."""

import argparse
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree

from parts_index import CAD

# The compact MFC class reference for a plane is local to each document's object archive.
MECHANICAL = {
    "Chest": ("ATOM01胸椎装配体", bytes.fromhex("0082")),
    "Right-Arm": ("ATOM01手臂装配体（右）装配体", bytes.fromhex("6183")),
    "Mirrored-Arm": ("镜向ATOM01手臂装配体（右）装配体", bytes.fromhex("1282")),
}
SOURCES = {name: data[0] for name, data in MECHANICAL.items()}
SOURCES.update({"Positioning-Layout": "定位尺寸", "RBE-Board-Assembly": "三合一(1)"})
SOURCES["Roboto"] = "ATOM01总装配体重装"
NS = "{http://www.solidworks.com/sw2003/schema}"


def read_tree(xml):
    root = ElementTree.fromstring(xml)
    configuration = next(root.iter(NS + "swConfiguration"))
    files = {f.get("id"): f for f in root.iter(NS + "swFile")}
    models = {}
    for model in root.iter(NS + "swModel"):
        file = files[model.get("swFileRef")]
        occurrences = []
        for ref in model.findall(NS + "swReference"):
            if ref.get("swSuppressed") != "NO":
                raise ValueError(f"Unexpected suppressed component: {ref.get('swName')}")
            number = ref.get("swReferenceNumber")
            occurrences.append({
                "name": f"{ref.get('swName')}-{number}", "number": number, "id": ref.get("swID"),
                "model": ref.get("swModelRef"), "config": ref.get("swConfigurationName"),
                "visible": ref.get("swHidden") != "YES",
                "transform": list(map(float, ref.get("swTransform").split())),
            })
        models[model.get("id")] = {
            "name": model.get("swName"), "file": PureWindowsPath(file.get("swPath")).name,
            "part": file.get("swDocType") == "PART", "occurrences": occurrences,
        }
    return {"config": configuration.get("swName"), "root": configuration.get("swModelRef"), "models": models}


def mate_geometry(record, plane_tag, kind, mate, occurrence):
    def valid(values):
        return (all(math.isfinite(x) and abs(x) < 3 for x in values)
                and abs(sum(x*x for x in values[3:6]) - 1) < 1e-7)

    if kind == 16:  # A lock uses the relative placement of the two occurrences.
        return "lock", []
    if kind in (0, 3):
        for tag in re.finditer(re.escape(plane_tag) + b"|moAbsoluteRefPlnData_c", record):
            values = struct.unpack_from("<6d", record, tag.end())
            if valid(values):
                return "plane", values
    if kind in (1, 3):
        # The source axis precedes the surface's parameter bounds and cached geometry.
        bounds = struct.pack("<4d", -1, 1, 1, -1)
        for tag in re.finditer(re.escape(bounds), record):
            values = struct.unpack_from("<7d", record, tag.end() - 144)
            if valid(values):
                return "cylinder", values
    # These three mates use an edge or cone instead of the usual plane or cylinder.
    if mate in {"重合144", "重合41"} and "RB000155" in occurrence:
        values = struct.unpack_from("<7d", record, 213)
        if valid(values) and math.isclose(values[6], 0.029):
            return "circle", values
    if mate == "同心205" and "RB000152" in occurrence:
        values = struct.unpack_from("<7d", record, 442)
        if valid(values):
            return "cone", values
    raise ValueError(f"Cannot read the mounting geometry of {mate} on {occurrence}")


def read_mates(streams, occurrences, plane_tag):
    from sldprt.assembly import _mates, _strings

    mates = {m.nom: m for m in _mates(streams["SwDocContentMgr/SwDocContentMgrInfo"])}
    data = streams["Contents/Config-0-MatesList"]
    starts = [(pos, name) for pos, _, name in _strings(data) if name in mates]
    if len(starts) != len(mates) or {n for _, n in starts} != mates.keys():
        raise ValueError("The mate list and the feature tree disagree")
    result = []
    for (start, name), end in zip(starts, [p for p, _ in starts[1:]] + [len(data)]):
        record = data[start:end]
        mate = mates[name]
        refs = [(a, b, text.split("@")[0]) for a, b, text in _strings(record)
                if "@" in text and text.split("@")[0] in occurrences]
        if len(refs) != 2:
            raise ValueError(f"{name}: expected two component references")
        operands = []
        for (_, after, component), limit in zip(refs, [refs[1][0], len(record)]):
            kind, frame = mate_geometry(record[after:limit], plane_tag, mate.type, name, component)
            operands.append({"name": component, "kind": kind, "frame": frame})
        result.append({"name": name, "label": mate.libelle, "type": mate.type, "operands": operands})
    return result


def read_component_state(data, occurrences):
    from sldprt.assembly import _strings

    strings = _strings(data)
    grouped = {}
    for offset, _, text in strings:
        if text in occurrences:
            grouped.setdefault(text, offset)
    fixed, patterns = [], {}
    starts = sorted((offset, name) for name, offset in grouped.items())
    if grouped.keys() != occurrences.keys():
        raise ValueError("A component is missing from the saved configuration")
    for (start, name), end in zip(starts, [pos for pos, _ in starts[1:]] + [len(data)]):
        config = occurrences[name]["config"]
        marker = next(pos for pos, _, text in strings if start < pos < end and text == config)
        if struct.unpack_from("<H", data, marker - 6)[0]:
            fixed.append(name)
        if data[start-4:start-2] != b"\xf5\x80" and data[start-22:start-2] != b"moReferencePattern_c":
            continue
        record = data[start:end]
        item_tag = rb"(?:\xfa\x80|moCirPatternItemId_c)([\x01-\x10]\x00\x00\x00)\xff\xff\xff\xff"
        items = list(re.finditer(item_tag, record))
        if len(items) != 1:
            raise ValueError(f"{name}: unexpected circular pattern record")
        item = items[0]
        short_tag = record[item.start():].startswith(b"\xfa\x80")
        feature = struct.unpack_from("<I", record, item.start() - (4 if short_tag else 10))[0]
        seed_group = struct.unpack_from("<I", record, item.end() + 9)[0]
        patterns[name] = [feature, seed_group, int.from_bytes(item[1], "little")]
    return fixed, patterns


def export_packages(streams, models, work):
    from sldprt.carve import carve_sections
    from sldprt.container import SECTION_MAGIC, open_container
    from sldprt.load import load_model
    from sldprt.step import write_step

    for key, model in models.items():
        if not model["part"]:
            continue
        part = work / "package.SLDPRT"
        part.write_bytes(streams["ImportedComp/" + model["name"] + ".SLDPRT"])
        bodies = next(b.data for b in open_container(part).blobs if "LocalBodies" in b.name)
        regions = carve_sections(bodies)
        if not regions or len(regions) != bodies.count(SECTION_MAGIC):
            raise ValueError(f"Incomplete Parasolid geometry for {model['name']}")
        steps = []
        for i, region in enumerate(regions):
            native = work / "package.x_b"
            native.write_bytes(region.data)
            step = work / f"package-{key}-{i}.step"
            report = write_step(load_model(native), step, name=model["name"])
            if report.skipped_bodies or not (report.bodies or report.sheets):
                raise ValueError(f"Could not transfer {model['name']}, body {i}")
            steps.append(step.name)
        model["steps"] = steps


def read_sources(source, work, names):
    from sldprt.container import open_container
    from sldprt.sketch_view import read as read_sketches

    documents = {}
    for name in names:
        stem = SOURCES[name]
        path = source / "roboto_origin_mechanic/01_SW_Project/roboto_origin_2.0" / (stem + ".SLDASM")
        streams = {b.name: b.data for b in open_container(path).blobs}
        doc = read_tree(streams["swXmlContents/COMPINSTANCETREE"])
        doc["file"] = path.name
        if name == "Roboto":
            from solidworks_robot import read_circular_edges, read_robot
            read_robot(doc, streams)
            read_circular_edges(doc, path.parent, work)
        elif name in MECHANICAL:
            occurrences = {o["name"]: o for o in doc["models"][doc["root"]]["occurrences"]}
            doc["mates"] = read_mates(streams, occurrences, MECHANICAL[name][1])
            doc["fixed"], doc["patterns"] = read_component_state(streams["Contents/Config-0"], occurrences)
        elif name == "Positioning-Layout":
            doc["sketches"] = read_sketches(path).sketches
            features = streams["Contents/Config-0-ResolvedFeatures"]
            tag = b"moTwoPtsAxisData_c"
            if features.count(tag) != 1:
                raise ValueError(f"{path.name}: expected one datum axis defined by two points")
            doc["axis"] = struct.unpack_from("<6d", features, features.index(tag) + len(tag))
        else:
            export_packages(streams, doc["models"], work)
        documents[name] = doc
    (work / "source.json").write_text(json.dumps(documents, ensure_ascii=False), encoding="utf-8")


def run_freecad(work, destination, check):
    program = ("freecadcmd", "FreeCADCmd") if check else ("freecad", "FreeCAD")
    executable = next((path for name in program if (path := shutil.which(name))), None)
    if not executable:
        raise ValueError(f"Put {program[0]} on your PATH")
    code = (f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); "
            f"from freecad_assemblies import run; run({str(work)!r}, {str(destination)!r}, {check!r})")
    command = [executable, "-u", str(work / "user.cfg"), "-s", str(work / "system.cfg")]
    if check:
        complete = work / "comparison-complete"
        complete.unlink(missing_ok=True)
        code += f"; from pathlib import Path; Path({str(complete)!r}).touch()"
        result = subprocess.run([*command, "-c", code], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        lines = result.stdout.splitlines()
        for line in lines:
            if line.strip().startswith("Compared "):
                print(line.strip())
        if result.returncode or not complete.exists():
            errors = [line.strip() for line in lines if "Solve failed:" in line or "<class '" in line]
            raise ValueError("\n".join(errors) or result.stdout.strip()[-2000:] or
                             f"FreeCAD exited with status {result.returncode}")
        return
    # A GUI session saves the native joint view providers as well as the model.
    macro = work / "build.FCMacro"
    macro.write_text(
        "from pathlib import Path\nfrom PySide import QtCore\nimport traceback\ntry:\n    " + code +
        f"\n    Path({str(work / 'complete')!r}).touch()\nexcept Exception:\n"
        f"    Path({str(work / 'error')!r}).write_text(traceback.format_exc(), encoding='utf-8')\n"
        "finally:\n    for name in reversed(list(App.listDocuments())):\n        App.closeDocument(name)\n"
        "    QtCore.QTimer.singleShot(0, Gui.getMainWindow().close)\n", encoding="utf-8")
    subprocess.run([*command, str(macro)], check=True)
    if not (work / "complete").is_file():
        error = work / "error"
        raise ValueError(error.read_text(encoding="utf-8") if error.is_file() else "FreeCAD did not finish")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="upstream modules/rpo_hardware/V2.0 directory")
    parser.add_argument("--opensw", required=True, type=Path, help="OpenSW checkout (revision in cad/migration.md)")
    parser.add_argument("--assembly", choices=SOURCES, help="rebuild or compare one assembly")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="write the rebuilt documents to this directory")
    mode.add_argument("--check", type=Path, metavar="DIRECTORY", help="compare a reference import with SolidWorks")
    args = parser.parse_args()
    destination = (args.output or args.check).resolve()
    if args.output and destination.is_relative_to((CAD / "assemblies").resolve()):
        parser.error("Choose a reference directory outside the working FreeCAD assemblies.")
    sys.path.insert(0, str(args.opensw.resolve() / "src"))
    try:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            names = [args.assembly] if args.assembly else list(SOURCES)
            if args.assembly == "Roboto" and args.output:
                # The source robot depends on the original arm, torso and PCB layouts.
                names = [*MECHANICAL, "RBE-Board-Assembly", "Roboto"]
            read_sources(args.source, work, names)
            if args.check:
                run_freecad(work, destination, True)
            else:
                destination.mkdir(parents=True, exist_ok=True)
                # A sibling directory gives the rebuilt files the same relative library links.
                with tempfile.TemporaryDirectory(dir=destination.parent) as staged:
                    run_freecad(work, Path(staged), False)
                    run_freecad(work, Path(staged), True)
                    for name in names:
                        filename = name + ".FCStd"
                        (Path(staged) / filename).replace(destination / filename)
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
