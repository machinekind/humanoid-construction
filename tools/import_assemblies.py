"""Compare the five RoboParty V2.0 subassemblies using the original SolidWorks files."""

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


def read_sources(source, work):
    from sldprt.container import open_container
    from sldprt.sketch_view import read as read_sketches

    documents = {}
    for name, stem in SOURCES.items():
        path = source / "roboto_origin_mechanic/01_SW_Project/roboto_origin_2.0" / (stem + ".SLDASM")
        streams = {b.name: b.data for b in open_container(path).blobs}
        doc = read_tree(streams["swXmlContents/COMPINSTANCETREE"])
        doc["file"] = path.name
        if name in MECHANICAL:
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


def run_freecad(work, destination):
    executable = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    if not executable:
        raise ValueError("Put freecadcmd on your PATH")
    code = (f"import sys; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); "
            f"from freecad_assemblies import run; run({str(work)!r}, {str(destination)!r})")
    result = subprocess.run([executable, "-u", str(work / "user.cfg"), "-s", str(work / "system.cfg"), "-c", code],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    if result.returncode:
        raise ValueError(result.stdout.strip() or f"FreeCAD exited with status {result.returncode}")
    for line in result.stdout.splitlines():
        if line.strip().startswith("Compared "):
            print(line.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="upstream modules/rpo_hardware/V2.0 directory")
    parser.add_argument("--opensw", required=True, type=Path, help="OpenSW checkout (revision in cad/migration.md)")
    parser.add_argument("--check", action="store_true", required=True, help="compare repository assemblies with SolidWorks")
    args = parser.parse_args()
    sys.path.insert(0, str(args.opensw.resolve() / "src"))
    try:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            read_sources(args.source, work)
            run_freecad(work, CAD / "assemblies")
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
