# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""Export a SolidCraft part or assembly as a coloured scene in millimetres."""

import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np


CLI = Path(__file__).resolve().parents[4] / "tools/solidcraft-cli"


def export(document, destination):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "scene.glb"
        subprocess.run([CLI, "run", "--in", document, "--out", path, "--quiet"], check=True)
        with path.open("rb") as stream:
            magic, version, _, size, kind = struct.unpack("<4sIII4s", stream.read(20))
            if (magic, version, kind) != (b"glTF", 2, b"JSON"):
                raise ValueError("Expected a SolidCraft binary glTF export")
            scene = json.loads(stream.read(size))
            size, kind = struct.unpack("<I4s", stream.read(8))
            if kind != b"BIN\0":
                raise ValueError("Missing glTF mesh data")
            data = stream.read(size)

    def array(index):
        accessor = scene["accessors"][index]
        view = scene["bufferViews"][accessor["bufferView"]]
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[accessor["componentType"]]
        columns = {"SCALAR": 1, "VEC3": 3}[accessor["type"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", np.dtype(dtype).itemsize * columns)
        return np.ndarray((accessor["count"], columns), dtype, data, start, (stride, np.dtype(dtype).itemsize))

    meshes = destination / "meshes"
    meshes.mkdir(parents=True, exist_ok=True)
    for index, mesh in enumerate(scene["meshes"]):
        points, facets, colours = [], [], []
        offset = 0
        for primitive in mesh["primitives"]:
            vertices = array(primitive["attributes"]["POSITION"])
            triangles = array(primitive["indices"]).reshape(-1, 3).astype("int32")
            material = scene["materials"][primitive["material"]]["pbrMetallicRoughness"]
            rgb = np.array(material.get("baseColorFactor", [1, 1, 1, 1])[:3])
            srgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
            colours.append(np.tile(np.rint(srgb * 255).astype("uint8"), (len(triangles), 1)))
            points.append(vertices)
            facets.append(triangles + offset)
            offset += len(vertices)
        points, facets = np.concatenate(points), np.concatenate(facets)
        a, b, c = points[facets].astype(float).transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)
        area = np.linalg.norm(normals, axis=1).sum() / 2
        volume = abs(np.sum(a * normals)) / 6
        np.savez_compressed(meshes / f"{index}.npz", vertices=points, triangles=facets,
                            colours=np.concatenate(colours), volume=volume, area=area)

    entries = []

    def walk(index, parent, names):
        node = scene["nodes"][index]
        if any(key in node for key in ("translation", "rotation", "scale")):
            raise ValueError("Unexpected local transform in SolidCraft export")
        matrix = parent @ np.array(node.get("matrix", np.eye(4))).reshape(4, 4).T
        names = [*names, node["name"]]
        if "mesh" in node:
            entries.append({"path": " / ".join(names), "part": scene["meshes"][node["mesh"]]["name"],
                            "mesh": str(node["mesh"]), "matrix": matrix.tolist()})
        for child in node.get("children", []):
            walk(child, matrix, names)

    # Only the export root converts the model's Z-up millimetres to glTF's Y-up metres.
    for root in scene["scenes"][scene["scene"]]["nodes"]:
        for child in scene["nodes"][root]["children"]:
            walk(child, np.eye(4), [])
    (destination / "scene.json").write_text(json.dumps(
        {"document": document.name, "instances": entries}, ensure_ascii=False, indent=1
    ))
    print(f"{len(entries)} instances in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.document, args.destination)
