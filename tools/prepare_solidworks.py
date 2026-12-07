"""Convert the SolidWorks inputs identified in the FreeCAD parts to STEP or STL."""

import argparse
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from parts_index import model_files, model_properties

SOLIDWORKS_METHODS = {"opensw", "mirror-master", "sw-faceted"}


def source_bytes(root, source):
    path, separator, member = source.partition("!")
    if separator:
        with ZipFile(root / path) as archive:
            return archive.read(member)
    return (root / path).read_bytes()


def faces_and_vertices(model, reflect=False):
    """Compare native topology before substituting the master of a mirrored part."""
    def point(vertex):
        xyz = model.vertex_point(vertex)
        return tuple(round(-v if reflect and i == 2 else v, 8) for i, v in enumerate(xyz))

    vertices = Counter(point(v) for v in model.of_type("VERTEX"))
    faces = Counter()
    for face in model.of_type("FACE"):
        loops = []
        for loop in model.loops_of(face):
            coords = []
            for fin in model.halfedges_of(loop):
                vertex = model.get(fin.values.get("vertex", 0))
                if vertex:
                    coords.append(point(vertex))
            loops.append(tuple(sorted(coords)))
        faces[(model.surface_of(face).name, tuple(sorted(loops)))] += 1
    return vertices, faces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="upstream modules/rpo_hardware/V2.0 directory")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--opensw", type=Path, required=True, help="OpenSW checkout")
    parser.add_argument("--mesh-reader", type=Path, required=True, help="sldprt-export checkout")
    args = parser.parse_args()
    sys.path.insert(0, str(args.opensw.resolve() / "src"))
    from sldprt.load import load_model
    from sldprt.step import write_step

    args.output.mkdir(parents=True, exist_ok=True)
    for path in model_files():
        props = model_properties(path)
        method = props.get("Representation")
        if method not in SOLIDWORKS_METHODS:
            continue
        source = props["Source"]
        with tempfile.TemporaryDirectory(dir=args.output) as work:
            folder = Path(work)
            part = folder / Path(source.split("!")[-1]).name
            part.write_bytes(source_bytes(args.source, source))
            if method == "sw-faceted":
                subprocess.run([sys.executable, str(args.mesh_reader / "tools/export.py"),
                                str(part), "--out", str(folder)], check=True)
                output = part.with_suffix(".stl")
            else:
                model = load_model(part)
                if method == "mirror-master":
                    master_path = Path(source).with_name(part.name.removeprefix("镜向"))
                    master = load_model(args.source / master_path)
                    if faces_and_vertices(model) != faces_and_vertices(master, reflect=True):
                        raise ValueError(f"{part.name}: native mirror differs from the master")
                    model = master
                output = part.with_suffix(".step")
                report = write_step(model, output, name=part.stem[:40])
                if report.skipped_bodies or report.sheets or not report.bodies:
                    raise ValueError(f"{part.name}: incomplete STEP transfer")
            name = props["PartNumber"] + ("-master" if method == "mirror-master" else "")
            output.replace(args.output / (name + output.suffix))


if __name__ == "__main__":
    main()
