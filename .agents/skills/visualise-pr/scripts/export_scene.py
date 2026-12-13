"""Export a FreeCAD document as coloured meshes with their placements.

    freecadcmd export_scene.py --pass <document.FCStd> <scene-dir>

Writes <scene-dir>/scene.json with one entry per visible solid and one mesh
file per distinct part under <scene-dir>/meshes. Links are followed into
their source documents, so each instance keeps the colours saved with its
part. Units are millimetres in the frame of the exported document.
"""

import json
from pathlib import Path

import FreeCAD as App
import numpy

from linked_solids import part_name, run, saved_colours, solids

LINEAR_DEFLECTION = 0.02  # mm


def tessellate(shape, colours):
    """Mesh each face on its own so that edges between faces stay sharp."""
    vertices, triangles, rgb = [], [], []
    per_face = len(colours) == len(shape.Faces)
    for index, face in enumerate(shape.Faces):
        points, facets = face.tessellate(LINEAR_DEFLECTION)
        offset = len(vertices)
        vertices += [(p.x, p.y, p.z) for p in points]
        flipped = face.Orientation == "Reversed"
        for a, b, c in facets:
            triangles.append((offset + a, offset + (c if flipped else b), offset + (b if flipped else c)))
        rgb += [colours[index if per_face else 0]] * len(facets)
    return vertices, triangles, rgb


def main(words):
    if len(words) != 2:
        raise SystemExit(__doc__)
    document_path, scene_dir = words[0], Path(words[1])
    (scene_dir / "meshes").mkdir(parents=True, exist_ok=True)

    entries, meshed = [], set()
    for labels, source, shape in solids(document_path):
        key = f"{part_name(source)}--{source.Name}"
        if key not in meshed:
            local = shape.copy()
            local.Placement = App.Placement()
            vertices, triangles, rgb = tessellate(local, saved_colours(source))
            numpy.savez_compressed(
                scene_dir / "meshes" / f"{key}.npz",
                vertices=numpy.array(vertices, "float32"),
                triangles=numpy.array(triangles, "int32"),
                colours=numpy.array(rgb, "uint8"),
                volume=local.Volume,  # mm³, exact, for comparing versions
                area=local.Area,
            )
            meshed.add(key)
        matrix = shape.Placement.toMatrix()
        entries.append({
            "path": labels,
            "part": part_name(source),
            "mesh": key,
            "matrix": [list(matrix.A[4 * row : 4 * row + 4]) for row in range(4)],
        })

    (scene_dir / "scene.json").write_text(json.dumps(
        {"document": Path(document_path).name, "instances": entries}, ensure_ascii=False, indent=1
    ))
    print(f"{len(entries)} solids, {len(meshed)} distinct parts -> {scene_dir}", flush=True)


# FreeCAD imports the script as a module, so there is no "__main__" to test for.
run(main, __doc__)
