"""Walk the visible solids of a FreeCAD document, following links into parts.

Shared by the scripts in this directory that run under freecadcmd.
"""

import os
import sys
import traceback
from pathlib import Path

import FreeCAD as App
import Part

CONTAINERS = ("App::Part", "App::DocumentObjectGroup", "App::LinkGroup")


def solids(document_path):
    """Yield (labels, source object, placed shape) for every visible solid.

    Models built from surfaces alone are included.

    labels names the instance by the labels on its way down the tree, joined
    with "/". source is the object in the part's own document.
    """
    document = App.openDocument(str(Path(document_path).resolve()))
    document.recompute()
    for top in document.RootObjects:
        pending = [""]  # the root itself, which is the solid in the document of a single part
        while pending:
            path = pending.pop()
            child = top.getSubObject(path, retType=1) if path else top
            if child is None or not getattr(child, "Visibility", True):
                continue
            source = child.getLinkedObject(True)
            if source.isDerivedFrom("App::Part") or source.TypeId in CONTAINERS:
                pending += [path + name for name in source.getSubObjects()]
            elif source.isDerivedFrom("Part::Feature"):
                shape = Part.getShape(top, path, needSubElement=False)
                # A supplier model may consist of surfaces that enclose no solid.
                if not shape.isNull() and shape.Faces:
                    names = path.split(".")[:-1]
                    walked = [".".join(names[: n + 1]) + "." for n in range(len(names))]
                    labels = [top.Label] + [top.getSubObject(p, retType=1).Label for p in walked]
                    yield "/".join(labels), source, shape


def part_name(source):
    """Return the name of the file that defines a solid."""
    return Path(source.Document.FileName).stem


def run(main, usage):
    """Call main with the words after --pass and report failures in the exit status."""
    words = sys.argv[sys.argv.index("--pass") + 1 :] if "--pass" in sys.argv else []
    try:
        if not words:
            raise SystemExit(usage)
        main(words)
    except SystemExit as stop:
        print(stop, flush=True)
        os._exit(2)
    except Exception:
        # FreeCAD would swallow the error and still exit with success.
        traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
        os._exit(1)
