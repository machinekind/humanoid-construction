"""Rebuild or compare the RoboParty CNC drawings using OpenSW and FreeCAD TechDraw."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from parts_index import CAD


def sources(directory, selected):
    from solidworks_drawings import read_sheet

    cnc = directory / "roboto_origin_mechanic/02_Manufacturing/CNC_Machining/A2_cnc_atom01"
    result = {}
    for path in sorted(cnc.glob("*.SLDDRW")):
        number = "_".join(path.stem.split("_")[:2])
        if selected and number not in selected:
            continue
        if number in result:
            raise ValueError(f"Duplicate drawing for {number}")
        result[number] = read_sheet(path)
    if not result or selected and set(selected) != result.keys():
        raise ValueError(f"Missing SolidWorks drawings in {cnc}")
    return result


def freecad(work, destination, check):
    program = shutil.which("freecad") or shutil.which("FreeCAD")
    if not program:
        raise ValueError("Put the FreeCAD GUI executable on PATH")
    macro = work / "drawings.FCMacro"
    macro.write_text(
        "from pathlib import Path\nfrom PySide import QtCore\nimport sys, traceback\n"
        f"sys.path.insert(0,{str(Path(__file__).resolve().parent)!r})\n"
        "from freecad_drawings import run\n"
        f"work=Path({str(work)!r})\ntry:\n    run(work,Path({str(destination)!r}),{check!r})\n"
        "    (work/'complete').touch()\nexcept Exception:\n"
        "    (work/'error').write_text(traceback.format_exc(),encoding='utf-8')\n"
        "finally:\n    for key in reversed(list(App.listDocuments())):\n        App.closeDocument(key)\n"
        "    QtCore.QTimer.singleShot(0,Gui.getMainWindow().close)\n",
        encoding="utf-8",
    )
    (work / "complete").unlink(missing_ok=True)
    subprocess.run(
        [program, "-u", str(work / "user.cfg"), "-s", str(work / "system.cfg"), str(macro)],
        check=True,
    )
    if not (work / "complete").exists():
        error = work / "error"
        raise ValueError(error.read_text() if error.exists() else "FreeCAD did not finish")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, required=True, help="upstream modules/rpo_hardware/V2.0 directory"
    )
    parser.add_argument(
        "--opensw", type=Path, required=True, help="OpenSW checkout (revision in cad/migration.md)"
    )
    parser.add_argument(
        "--part", action="append", help="limit the import to this part number; repeat for a batch"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--output", type=Path, help="drawings directory next to the FreeCAD parts directory"
    )
    mode.add_argument(
        "--check", action="store_true", help="compare the repository drawings with SolidWorks"
    )
    args = parser.parse_args()
    sys.path.insert(0, str(args.opensw.resolve() / "src"))
    try:
        sheets = sources(args.source, args.part)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "sheets.json").write_text(
                json.dumps(sheets, ensure_ascii=False), encoding="utf-8"
            )
            if args.check:
                if not args.part:
                    saved = {
                        p.stem.removesuffix("-drawing")
                        for p in (CAD / "drawings").glob("*-drawing.FCStd")
                    }
                    if saved != sheets.keys():
                        missing = sorted(sheets.keys() - saved)
                        extra = sorted(saved - sheets.keys())
                        raise ValueError(
                            f"Different sheet inventory: missing {missing}, extra {extra}"
                        )
                freecad(work, CAD / "drawings", True)
            else:
                destination = args.output.resolve()
                destination.mkdir(parents=True, exist_ok=True)
                # The build and its comparison finish before replacing any target.
                with tempfile.TemporaryDirectory(dir=destination.parent) as staged:
                    freecad(work, Path(staged), False)
                    freecad(work, Path(staged), True)
                    for number in sheets:
                        filename = number + "-drawing.FCStd"
                        (Path(staged) / filename).replace(destination / filename)
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
