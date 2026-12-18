"""Build the editable Bambu Lab A1 project and slice it to check the estimates."""

import argparse
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "print" / "Czesio-A1.3mf"
# The STLs already include their original bed coordinates. Studio adds these
# XY translations in mm before applying the origin of each individual plate.
PLATES = {
    "Mount": [("Pedestal", 4, 26), ("Carrier", 4, 23), ("Visor", 7, 23)],
    "Shell": [("Crown", 2, 18), ("LeftCheek", 2, 19), ("RightCheek", 2, 22)],
    "Fit gauge (optional)": [("Fit-Gauge", 3, 23)],
}
PROCESS = {
    "initial_layer_print_height": "0.2",
    "layer_height": "0.2",
    "wall_generator": "arachne",
    "wall_loops": "4",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "15%",
    # Studio 02.09.02.65 reports clipping errors on the mount with this heuristic.
    "detect_floating_vertical_shell": "0",
    "enable_support": "0",
    "raft_layers": "0",
    "brim_type": "no_brim",
    "print_sequence": "by layer",
}


def preset(folder, name):
    """Resolve Studio's system preset inheritance and included machine templates."""
    data = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    parent = data.pop("inherits", None)
    options = preset(folder, parent) if parent else {}
    for template in data.pop("include", []):
        options.update(preset(folder, template))
    data.pop("instantiation", None)
    return options | data


def prepare(work, profiles):
    machine = preset(profiles / "machine", "Bambu Lab A1 0.4 nozzle")
    process = preset(profiles / "process", "0.20mm Standard @BBL A1")
    filament = preset(profiles / "filament", "Generic PETG @BBL A1")
    process.update(PROCESS)
    process["different_settings_to_system"] = [";".join(sorted(PROCESS))]
    filament["filament_colour"] = filament["default_filament_colour"] = ["#4A5866"]
    plates = []
    for name, parts in PLATES.items():
        objects = []
        for stem, dx, dy in parts:
            folder = HERE if stem == "Fit-Gauge" else PROJECT.parent
            source = folder / f"{stem}.stl"
            shutil.copyfile(source, work / source.name)
            objects.append(
                {
                    "path": source.name,
                    "count": 1,
                    "filaments": [1],
                    "pos_x": [dx],
                    "pos_y": [dy],
                }
            )
        plates.append({"plate_name": name, "need_arrange": False, "objects": objects})
    files = {
        "machine": machine,
        "process": process,
        "filament": filament,
        "layout": {"plates": plates},
    }
    for name, data in files.items():
        (work / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")


def report(path):
    with ZipFile(path) as archive:
        info = ET.fromstring(archive.read("Metadata/slice_info.config"))
    for (name, parts), plate in zip(PLATES.items(), info.findall("plate"), strict=True):
        data = {m.get("key"): m.get("value") for m in plate.findall("metadata")}
        printed = [
            item.attrib["name"].removesuffix("_1")
            for item in plate.findall("object[@skipped='false']")
        ]
        if (
            sorted(printed) != sorted(stem for stem, _, _ in parts)
            or data["outside"] != "false"
            or data["support_used"] != "false"
        ):
            raise ValueError(f"Check placement, parts and supports on {name}")
        hours, remainder = divmod(int(data["prediction"]), 3600)
        minutes, seconds = divmod(remainder, 60)
        print(f"{name}: {data['weight']} g in {hours}:{minutes:02}:{seconds:02}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio", type=Path, help="Bambu Studio executable")
    parser.add_argument(
        "profiles", type=Path, help="Studio resources/profiles/BBL directory"
    )
    args = parser.parse_args()
    studio = [args.studio.resolve(), "--debug", "1", "--arrange", "0"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        prepare(work, args.profiles)
        build = [
            "--load-settings",
            "machine.json;process.json",
            "--load-filaments",
            "filament.json",
            "--curr-bed-type",
            "Textured PEI Plate",
            "--load-assemble-list",
            "layout.json",
            "--export-3mf",
            PROJECT.name,
        ]
        subprocess.run(studio + build, cwd=work, check=True)
        # Reopen the saved project without any preset overrides. Discard the toolpaths.
        check = ["--slice", "0", "--export-3mf", "sliced.3mf", PROJECT.name]
        subprocess.run(studio + check, cwd=work, check=True)
        report(work / "sliced.3mf")
        shutil.copyfile(work / PROJECT.name, PROJECT)


if __name__ == "__main__":
    main()
