"""Check FreeCAD parts and optionally compare their imported base features with upstream."""

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import FreeCAD as App
except ImportError:
    # Ask the installed FreeCAD where its Python modules are.
    freecad = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    if freecad is None:
        sys.exit("FreeCAD was not found. Install it and put freecadcmd on your PATH.")
    sys.path.append(subprocess.run(
        [freecad, "-c", "import FreeCAD; print(FreeCAD.getLibraryDir())"],
        capture_output=True, text=True, check=True).stdout.split()[-1])
    import FreeCAD as App
import Mesh
import Part

from parts_index import model_files, model_properties
from prepare_solidworks import SOLIDWORKS_METHODS


def solid_from_shell(shell):
    if not shell.isClosed():
        raise ValueError("open shell")
    solid = Part.makeSolid(shell)
    if solid.Volume < 0:
        solid.reverse()
    return solid


def pcb_substrate(path, label):
    import Import

    active = App.ActiveDocument
    doc = App.newDocument("SourcePCB")
    try:
        Import.insert(str(path), doc.Name)
        matches = [o for o in doc.Objects if o.Label == label and hasattr(o, "Shape")]
        if len(matches) != 1 or len(matches[0].Shape.Solids) != 1:
            raise ValueError(f"{path}: missing or ambiguous PCB substrate {label}")
        return matches[0].Shape.Solids[0].copy()
    finally:
        App.closeDocument(doc.Name)
        if active:
            App.setActiveDocument(active.Name)


def mesh_solid(path):
    mesh = Mesh.Mesh(str(path))
    shape = Part.Shape()
    shape.makeShapeFromMesh(mesh.Topology, 0.00001)
    if len(shape.Shells) != 1 or not mesh.isSolid():
        raise ValueError(f"{path}: expected one closed mesh")
    solid = solid_from_shell(shape.Shells[0]).removeSplitter()
    # Mesh.Volume accumulates in single precision, notably on offset parts.
    points, facets = mesh.Topology
    local = [p - points[0] for p in points]
    volume = abs(math.fsum(local[a].dot(local[b].cross(local[c]))
                           for a, b, c in facets)) / 6
    if not math.isclose(solid.Volume, volume, rel_tol=1e-5):
        raise ValueError(f"{path}: mesh volume changed")
    return solid


def source_shapes(properties, source, converted):
    """Read the selected geometry in its original coordinate frame."""
    method = properties["Representation"]
    if method in SOLIDWORKS_METHODS:
        if converted is None:
            raise ValueError("SolidWorks imports need --converted. See cad/migration.md.")
        suffix = ".stl" if method == "sw-faceted" else ".step"
        name = properties["PartNumber"]
        if method == "mirror-master":
            name += "-master"
        path = converted / (name + suffix)
    else:
        path = source / properties["Source"]
    if path.suffix.lower() == ".stl":
        return [mesh_solid(path)], None

    element = properties.get("SourceElement", "")
    if element.startswith("product:"):
        return [pcb_substrate(path, element.removeprefix("product:"))], None
    shape = Part.read(str(path))
    if method == "mirror-master":
        shape = shape.mirror(App.Vector(), App.Vector(0, 0, 1))
    if element:
        return [shape.Solids[int(element) - 1]], None

    solids = shape.Solids or [solid_from_shell(s) for s in shape.Shells if s.isClosed()]
    sheets = [s for s in shape.Shells if not s.isClosed()]
    if not solids or sum(len(s.Faces) for s in [*solids, *sheets]) != len(shape.Faces):
        raise ValueError(f"{path}: could not account for all source geometry")
    return solids, Part.makeCompound(sheets) if sheets else None


def compare_shapes(actual, source, name):
    """Compare live geometry in millimetres, including the original placement."""
    if actual.isNull() or not actual.isValid() or len(actual.Solids) != len(source.Solids):
        raise ValueError(f"{name}: solid geometry differs from the source")
    for prop in ("Area", "Volume"):
        if not math.isclose(getattr(actual, prop), getattr(source, prop), rel_tol=2e-6, abs_tol=0.001):
            raise ValueError(f"{name}: {prop.lower()} differs from the source")
    a, b = actual.optimalBoundingBox(False), source.optimalBoundingBox(False)
    for bound in ("XMin", "YMin", "ZMin", "XMax", "YMax", "ZMax"):
        if abs(getattr(a, bound) - getattr(b, bound)) > 0.005:
            raise ValueError(f"{name}: {bound} differs from the source")


def check_import(doc, reference):
    solids, sheets = reference
    bases = [o for o in doc.Objects if o.Name.startswith("BaseGeometry") and o.TypeId == "PartDesign::Feature"]
    if len(bases) != len(solids):
        raise ValueError(f"{doc.Label}: source body count differs")
    surfaces = doc.getObject("ReferenceSurfaces")
    if (surfaces is None) != (sheets is None):
        raise ValueError(f"{doc.Label}: auxiliary surfaces differ")
    pairs = list(zip(bases, solids))
    if sheets is not None:
        pairs.append((surfaces, sheets))
    for obj, source in pairs:
        compare_shapes(obj.Shape, source, f"{doc.Label}.{obj.Name}")


def check_document(path, reference=None):
    doc = App.openDocument(str(path))
    try:
        doc.recompute()
        invalid = [o.Label for o in doc.Objects if "Invalid" in o.State]
        if invalid:
            raise ValueError(f"{path}: recompute failed for {', '.join(invalid)}")
        roots = [o for o in doc.RootObjects if o.isDerivedFrom("App::Part") or o.isDerivedFrom("PartDesign::Body")]
        if not roots:
            roots = [o for o in doc.RootObjects if hasattr(o, "Shape") and o.Shape.Solids]
        if not roots:
            raise ValueError(f"{path}: no solid part")
        for obj in roots:
            shape = obj.Shape
            if (shape.isNull() or not shape.isValid() or not shape.Solids
                    or any(s.Volume <= 0 for s in shape.Solids)):
                raise ValueError(f"{path}: invalid solid in {obj.Label}")
        if reference is not None:
            check_import(doc, reference)
    finally:
        App.closeDocument(doc.Name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="*", type=Path, help="FreeCAD files (default: all library parts)")
    parser.add_argument("--source", type=Path, help="upstream modules/rpo_hardware/V2.0 directory")
    parser.add_argument("--converted", type=Path, help="intermediates from prepare_solidworks.py")
    args = parser.parse_args()
    paths = args.parts or list(model_files())
    if not paths:
        parser.error("no FreeCAD parts found")
    for path in paths:
        reference = None
        if args.source:
            props = model_properties(path)
            if props.get("Source"):
                reference = source_shapes(props, args.source, args.converted)
        check_document(path.resolve(), reference)
        print(f"Checked {path.name}", flush=True)


if __name__ == "__main__":
    main()
