"""Read the sheet, view transforms and dimension records from the RoboParty CNC drawings."""

import math
import re
import struct
from bisect import bisect_right
from dataclasses import asdict

from sldprt import drawing
from sldprt.container import open_container


def strings(data):
    for match in re.finditer(drawing.UTF16, data):
        item = drawing._cstring(data, match.start())
        if item and item[0]:
            yield match.start(), item[0]


def graphic(item, data, at):
    result = asdict(item)
    result["kind"] = type(item).__name__
    if item.couleur:
        result["color"] = item.couleur
    if isinstance(item, drawing.Texte):
        for offset in (36, 40):
            entry = drawing._cstring(data, at + 8 + offset)
            if entry is None:
                continue
            text, end = entry
            if text.strip() != item.texte or struct.unpack_from("<I", data, end + 2)[0] != len(
                text
            ):
                continue
            advance = struct.unpack_from(f"<{len(text)}f", data, end + 6)
            first = len(text) - len(text.lstrip())
            last = len(text.rstrip())
            start = 1000 * sum(advance[:first])
            result["x"] += start * math.cos(item.angle)
            result["y"] += start * math.sin(item.angle)
            result["width"] = 1000 * sum(advance[first:last])
            break
    for key in ("nom", "couleur", "police", "gras", "italique"):
        result.pop(key, None)
    return result


def definition_records(data, identifiers):
    # Both archives use the same persistent annotation ID. A dimension's
    # last formatted string includes its visible prefixes, limits and notes.
    header = struct.pack("<fI", -1, 0)
    by_offset = {}
    for number in identifiers:
        signature = header + struct.pack("<II", number, 0)
        at = data.find(signature)
        if at >= 0:
            if data.find(signature, at + 1) >= 0:
                raise ValueError(f"Ambiguous drawing object ID {number}")
            by_offset[at] = number
    offsets = sorted(by_offset)
    records = {}
    for start, end in zip(offsets, offsets[1:] + [len(data)]):
        values = [s for _, s in strings(data[start:end])]
        formatted = [
            s.strip()
            for s in values
            if (s.startswith(" ") and s.endswith(" ") or "\r\n" in s) and s.strip()
        ]
        records[by_offset[start]] = {
            "label": next((s for s in values if re.fullmatch(r"RD\d+", s)), ""),
            "formatted": formatted[0] if formatted else "",
        }
    return records


def read_sheet(path):
    streams = {b.name: b.data for b in open_container(path).blobs}
    display = streams["Contents/DisplayLists"]
    definition = streams["Contents/Definition"]
    ((header, sheet_name, width, height),) = drawing._feuilles(display)
    matrices = [(p, v) for p, v in drawing._vues(display) if p > header]
    occurrences = [
        s.rsplit("@", 1)
        for _, s in strings(streams["Contents/VBLists"])
        if re.search(r"@工程图视图\d+$", s)
    ]
    names = {name: occurrence for occurrence, name in occurrences}
    if len(names) != len(matrices) or not names:
        raise ValueError(f"{path.name}: model names and view matrices disagree")
    views = []
    for name, (_, v) in zip(names, matrices):
        if v.rotation is None:
            raise ValueError(f"{path.name}: missing projection for {name}")
        views.append(
            {
                "name": name,
                "model": names[name],
                "rotation": v.rotation,
                "scale": v.echelle,
                "position": [1000 * p for p in v.position],
                "translation": [1000 * p for p in v.translation],
                "display_mode": v.mode,
                "dimensions": [],
            }
        )
    ids = [(p, int(m[1])) for p, s in strings(display) if (m := re.fullmatch(r"<objID=(\d+)>", s))]
    records = definition_records(definition, [n for _, n in ids])
    # Type 30 ends the display compound. Geometry outside the dimension
    # compounds includes centre lines, conventional thread arcs and view arrows.
    end_tag = struct.pack("<II", 0x38, 30)
    ends, groups = [], []
    for pos, number in ids:
        if pos <= header:
            continue
        end = display.find(end_tag, pos)
        index = bisect_right([p for p, _ in matrices], pos)
        if end < pos or index >= len(views):
            raise ValueError(f"{path.name}: incomplete annotation {number}")
        group = dict(number=number, **records[number], graphics=[])
        views[index]["dimensions"].append(group)
        ends.append((pos, end))
        groups.append(group)
    paper, extra = [], []
    for at, item in drawing._primitives(display, 0, {}):
        g = graphic(item, display, at)
        if at < header:
            paper.append(g)
            continue
        k = bisect_right(ends, (at, len(display))) - 1
        if k >= 0 and at < ends[k][1]:
            groups[k]["graphics"].append(g)
        else:
            g["block"] = bisect_right([p for p, _ in matrices], at)
            extra.append(g)
    for group in groups:
        if not group["graphics"]:
            raise ValueError(f"{path.name}: empty annotation {group['number']}")
        if not group["formatted"]:
            group["formatted"] = " ".join(
                g["texte"] for g in group["graphics"] if g["kind"] == "Texte"
            ).strip()
        if not group["formatted"]:
            raise ValueError(f"{path.name}: no readable text for annotation {group['number']}")
    return {
        "file": path.name,
        "sheet": sheet_name.removesuffix("-Active"),
        "size": [width, height],
        "paper": paper,
        "views": views,
        "extra": extra,
    }
