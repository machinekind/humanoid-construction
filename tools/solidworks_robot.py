"""Read the mate operands and component features of RoboParty's top-level SolidWorks assembly."""

import math
import re
import struct
from collections import defaultdict

from sldprt.assembly import _mates, _strings

ROOT = "ATOM01总装配体重装"
FEATURE_NAME = re.compile(r"(局部圆周阵列|局部线性阵列|镜向零部件)(\d+)")
FEATURE_KINDS = {"局部圆周阵列": "Circular", "局部线性阵列": "Linear", "镜向零部件": "Mirror"}


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def mate_operand(data, path):
    # The component transform is followed by the referenced curve or surface.
    # These are the MFC class references in this particular SolidWorks archive.
    base = 113 if data[8] == 1 else 41
    if data[8] not in (0, 1):
        raise ValueError(f"{path}: invalid component transform")
    tag_offset = base + (17 if data[base + 1] == 1 else 13)
    tag = data[tag_offset:tag_offset + 2]
    shift = 0
    if tag == b"\xff\xff":
        length = data[tag_offset + 4]
        tag = data[tag_offset + 6:tag_offset + 6 + length]
        shift = length + 4
    if tag == bytes.fromhex("bc8c"):
        marker = re.search(rb"(?:\xb6\x9a|moAbsoluteRefPlnData_c)", data[base+300:base+370])
        if not marker:
            raise ValueError(f"{path}: missing plane definition")
        kind = "plane"
        frame = struct.unpack_from("<6d", data, base + 300 + marker.end())
    elif tag in (bytes.fromhex("7a9a"), b"moRefCylinder_c", bytes.fromhex("d49e"), b"moRefCone_c"):
        kind = "cylinder" if tag in (bytes.fromhex("7a9a"), b"moRefCylinder_c") else "cone"
        frame = struct.unpack_from("<7d", data, base + 314 + shift)
    elif tag in (bytes.fromhex("22b5"), b"moRefSphere_c"):
        kind = "sphere"
        frame = struct.unpack_from("<4d", data, base + 314 + shift)
    elif tag == b"\x01\x00":
        kind = "circle"
        frame = struct.unpack_from("<7d", data, base + 100)
    elif tag == bytes.fromhex("2b92"):
        kind = "line"
        ends = struct.unpack_from("<6d", data, base + 316)
        direction = [b-a for a, b in zip(ends[:3], ends[3:])]
        length = math.hypot(*direction)
        frame = (*ends[:3], *(v / length for v in direction))
    else:
        raise ValueError(f"{path}: unknown mate reference class {tag!r}")
    if not all(math.isfinite(x) for x in frame) or (
            kind != "sphere" and not math.isclose(math.hypot(*frame[3:6]), 1, abs_tol=1e-8)):
        raise ValueError(f"{path}: invalid {kind} geometry")
    return {"path": [item.split("@")[0] for item in path.split("/")], "kind": kind, "frame": frame}


def robot_mates(streams):
    tree = {m.nom: m for m in _mates(streams["SwDocContentMgr/SwDocContentMgrInfo"])}
    data = streams["Contents/Config-0-MatesList"]
    starts = [(start, name) for start, _, name in _strings(data) if name in tree]
    if len(starts) != len(tree) or {n for _, n in starts} != tree.keys():
        raise ValueError("The mate list and the feature tree disagree")
    result = []
    for (start, name), end in zip(starts, [a for a, _ in starts[1:]] + [len(data)]):
        record = data[start:end]
        strings = _strings(record)
        refs = [(a, b, text) for a, b, text in strings if "@" in text]
        if len(refs) != 2:
            raise ValueError(f"{name}: expected two component paths")
        mate = tree[name]
        item = {"name": name, "label": mate.libelle, "type": mate.type,
                "operands": [mate_operand(record[b:limit], path)
                             for (_, b, path), limit in zip(refs, [refs[1][0], len(record)])]}
        if mate.type == 5:
            dimension, = [b for _, b, text in strings if text == "D1"]
            item["distance"] = struct.unpack_from("<d", record, dimension + 22)[0]
        result.append(item)
    return result


def pattern_definitions(data):
    strings = _strings(data)
    starts = [(a, b, name) for a, b, name in strings if FEATURE_NAME.fullmatch(name)]
    result = {}
    for (a, b, name), end in zip(starts, [x[0] for x in starts[1:]] + [len(data)]):
        kind, number = FEATURE_NAME.fullmatch(name).groups()
        count = struct.unpack_from("<H", data, b + 26)[0]
        children = struct.unpack_from(f"<{count}H", data, b + 28)
        pattern = {"name": name, "kind": FEATURE_KINDS[kind], "number": int(number),
                   "handles": children, "members": []}
        if pattern["kind"] != "Mirror":
            paths = [text for _, _, text in _strings(data[a:end])
                     if "@" in text and not text.startswith(("面@", "边线@"))]
            if not paths:
                raise ValueError(f"{name}: missing direction reference")
            pattern["support"] = [s.split("@")[0] for s in paths[0].split("/")]
        result[u32(data, b + 8)] = pattern
    return result


def component_features(doc, config, features):
    occurrences = {v["name"]: v for v in doc["models"][doc["root"]]["occurrences"]}
    starts = [(a, b, name) for a, b, name in _strings(config)
              if name in occurrences and u32(config, b+8) == int(occurrences[name]["id"])]
    if {name for _, _, name in starts} != occurrences.keys() or len(starts) != len(occurrences):
        raise ValueError("Occurrence IDs in the configuration and component tree differ")
    patterns = pattern_definitions(features)
    handles = {}
    fixed = []
    # Features refer to the MFC object handles, not the component IDs in the XML.
    # A reference writes the node name, external feature and string handles.
    # Pattern instances also write an item ID. A new class takes one handle.
    handle = 0x46
    for i, ((a, b, name), end) in enumerate(zip(starts, [v[0] for v in starts[1:]] + [len(config)])):
        new_class = config[a-4:a-2] == b"_c"
        if i and new_class:
            handle += 1
        handles[handle] = name
        header_size = 4
        if i+1 < len(starts) and config[end-22:end-2] == b"moReferencePattern_c":
            header_size = 28  # New class header, class name and moNodeName_c reference.
        record = config[a:end-header_size]
        # Config-0 stores the resolved placement independently of the XML tree.
        rotated = config[b+144]
        rotation = struct.unpack_from("<9d", config, b+145) if rotated else (1,0,0, 0,1,0, 0,0,1)
        translation = struct.unpack_from("<4d", config, b+145+72*rotated)
        matrix = [*rotation[:3], 0, *rotation[3:6], 0, *rotation[6:], 0, *translation]
        if rotated not in (0, 1) or any(abs(x-y) > 1e-8 for x, y in zip(matrix, occurrences[name]["transform"])):
            raise ValueError(f"{name}: binary configuration and XML placements disagree")
        cfg = next(pos for pos, _, text in _strings(record) if text == occurrences[name]["config"])
        if struct.unpack_from("<H", record, cfg-6)[0]:
            fixed.append(name)
        patterned = config[a-4:a-2] == b"\x56\x80" or config[a-22:a-2] == b"moReferencePattern_c"
        if patterned:
            matches = [(u32(record, m.start()+4), m.end()) for m in re.finditer(
                rb"\xff\xff\xff\xff.{4}(?:\x11\x81|\x5b\x80|\xff\xff\x01\x00.\x00mo(?:CirPattern|LPattern)ItemId_c)",
                record, re.DOTALL) if u32(record, m.start()+4) in patterns]
            if len(matches) != 1:
                raise ValueError(f"{name}: ambiguous pattern membership")
            feature, item = matches[0]
            x, y = struct.unpack_from("<ii", record, item)
            pattern = patterns[feature]
            ordinal = y if pattern["kind"] == "Mirror" else x
            if ordinal < 1:
                raise ValueError(f"{name}: invalid pattern ordinal")
            pattern["members"].append({"name": name, "seed_handle": u32(record, item+17), "ordinal": ordinal})
        handle += (3 + len(re.findall(rb"(?:\x4a\x80|moCStringHandle_c)\xff\xfe\xff", record))
                   + len(re.findall(rb"\xff\xff\x01\x00.\x00mo[A-Za-z0-9_]+?_c", record, re.DOTALL))
                   + patterned)
    for pattern in patterns.values():
        members = pattern["members"]
        if [handles[h] for h in pattern.pop("handles")] != [v["name"] for v in members]:
            raise ValueError(f"{pattern['name']}: resolved feature and configuration members differ")
        for member in members:
            member["seed"] = handles[member.pop("seed_handle")]
    return fixed, list(patterns.values())


def read_robot(doc, streams):
    features = streams["Contents/Config-0-ResolvedFeatures"]
    doc["mates"] = robot_mates(streams)
    doc["fixed"], doc["features"] = component_features(doc, streams["Contents/Config-0"], features)
    tag = b"moConstraintMidPlaneRefplaneData_c"
    if features.count(tag) != 1:
        raise ValueError("Expected one mirror midplane")
    doc["mirror_plane"] = struct.unpack_from("<6d", features, features.index(tag) + len(tag))

    # Both selected panel faces follow the two component-reference chains in
    # the midplane feature. The evaluated frames are in assembly coordinates.
    start, = [a for a, _, name in _strings(features) if name == "镜像面"]
    end = next(a for a, _, name in _strings(features) if a > start and FEATURE_NAME.fullmatch(name))
    record = features[start:end]
    refs = [t for _, _, t in _strings(record) if t.startswith("RB000157_01_侧板横板-")]
    if len(refs) != 2:
        raise ValueError("Expected the two chest panel references of the mirror midplane")
    doc["mirror_supports"] = [{"path": ["ATOM01胸椎装配体-1", ref], "kind": "plane",
                               "frame": struct.unpack_from("<6d", record, offset)}
                              for ref, offset in zip(refs, (2639, 4320))]


def read_circular_edges(doc, folder, work):
    """Retrieve actual part edges. A composite-curve selector can retain an earlier robot pose."""
    from sldprt.carve import carve_sections
    from sldprt.container import open_container
    from sldprt.load import load_model

    models = doc["models"]
    required = defaultdict(set)
    for mate in doc["mates"]:
        for ref in mate["operands"]:
            if ref["kind"] != "circle":
                continue
            model = models[doc["root"]]
            for name in ref["path"]:
                occ, = [o for o in model["occurrences"] if o["name"] == name]
                model = models[occ["model"]]
            required[model["file"]].add(ref["frame"][6])
    files = {p.name.casefold(): p for p in folder.iterdir()}
    circles = {}
    for filename, radii in required.items():
        if filename.casefold().endswith((".stp.sldprt", ".step.sldprt")):
            # The design STEP itself is used in the native library.
            continue
        path = files[filename.casefold()]
        def edges(model):
            for edge in model.of_type("EDGE"):
                curve = model.curve_of(edge)
                if curve and curve.name == "CIRCLE":
                    v = curve.values
                    if any(abs(v["radius"]-r) < 1e-7 for r in radii):
                        yield (*v["centre"], *v["normal"], v["radius"])
        model = load_model(path)
        matches = list(edges(model))
        if not matches:
            body_streams = [b for b in open_container(path).blobs if b.name.endswith("/LocalBodies")]
            for blob in body_streams:
                for region in carve_sections(blob.data):
                    part = work / "robot-reference.x_b"
                    part.write_bytes(region.data)
                    matches.extend(edges(load_model(part)))
        if not matches:
            raise ValueError(f"{filename}: no source circular edges of the requested radii")
        circles[filename] = list(dict.fromkeys(matches))
    doc["circular_edges"] = circles
