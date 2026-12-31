# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""List what differs between two exported scenes.

    uv run compare_scenes.py <base-scene> <head-scene> [--datum REGEX]

Reports, part by part:

    count     installed occurrences in each scene, where the number differs
    geometry  parts whose own shape changed, with volume, area and size
    moved     occurrences with the same path in both scenes that sit elsewhere

Use it on the two versions of a pull request to find every change to the
model, and on one version before and after a test edit to see which parts
followed. With --datum, positions are compared in the frame of the first
solid matching the pattern, for versions that use different frames.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

MOVED = 0.01  # mm or degrees
CHANGED = 1e-4  # relative difference in volume, area or size


def load(scene_dir, datum):
    instances = json.loads((scene_dir / "scene.json").read_text())["instances"]
    frame = np.eye(4)
    if datum:
        found = next((i for i in instances if re.search(datum, f"{i['path']} | {i['part']}")), None)
        if found is None:
            raise SystemExit(f"no solid in {scene_dir} matches --datum {datum!r}")
        frame = np.linalg.inv(np.array(found["matrix"]))
    for instance in instances:
        instance["matrix"] = frame @ np.array(instance["matrix"])
    return instances


def shapes(scene_dir, instances):
    """Return, for each part, the volume, area and box dimensions of its distinct shapes."""
    found = defaultdict(list)
    for mesh in sorted({(i["part"], i["mesh"]) for i in instances}):
        data = np.load(scene_dir / "meshes" / f"{mesh[1]}.npz")
        box = np.sort(np.ptp(data["vertices"], axis=0))[::-1]
        found[mesh[0]].append(np.array([float(data["volume"]), float(data["area"]), *box]))
    return found


def describe(shape):
    return f"{shape[0]:.1f} mm³, {shape[1]:.1f} mm², box " + " x ".join(f"{value:.2f}" for value in shape[2:]) + " mm"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", type=Path)
    parser.add_argument("head", type=Path)
    parser.add_argument("--datum", metavar="REGEX")
    arguments = parser.parse_args()
    base, head = load(arguments.base, arguments.datum), load(arguments.head, arguments.datum)

    before, after = Counter(i["part"] for i in base), Counter(i["part"] for i in head)
    print(f"solids: {len(base)} -> {len(head)}")
    for part in sorted(before.keys() | after.keys()):
        if before[part] != after[part]:
            print(f"count     {part}: {before[part]} -> {after[part]}")

    old_shapes, new_shapes = shapes(arguments.base, base), shapes(arguments.head, head)
    for part in sorted(old_shapes.keys() & new_shapes.keys()):
        # Object names change between versions, so pair the shapes of a part by their measurements.
        added = list(new_shapes[part])
        removed = []
        for shape in old_shapes[part]:
            same = next((n for n, other in enumerate(added)
                         if np.all(np.abs(other - shape) <= CHANGED * np.maximum(np.abs(shape), 1))), None)
            removed.append(shape) if same is None else added.pop(same)
        if len(removed) == len(added) == 1:
            print(f"geometry  {part}: {describe(removed[0])} -> {describe(added[0])}")
        elif removed or added:
            print(f"geometry  {part}: {len(removed)} shapes only in the base, {len(added)} only in the head")
            for mark, shape in [("-", s) for s in removed[:5]] + [("+", s) for s in added[:5]]:
                print(f"            {mark} {describe(shape)}")

    placed = {i["path"]: i for i in base}
    shared = [(placed[i["path"]], i) for i in head if i["path"] in placed]
    moved = defaultdict(list)
    for old, new in shared:
        step = np.linalg.inv(old["matrix"]) @ new["matrix"]
        shift = float(np.linalg.norm(new["matrix"][:3, 3] - old["matrix"][:3, 3]))
        turn = float(np.degrees(np.arccos(np.clip((np.trace(step[:3, :3]) - 1) / 2, -1, 1))))
        if shift > MOVED or turn > MOVED:
            moved[new["part"]].append((shift, turn, new["path"]))
    for part in sorted(moved):
        shift, turn, path = max(moved[part])
        print(f"moved     {part}: {len(moved[part])} of {after[part]}, most {shift:.2f} mm and {turn:.2f}° at {path}")
    print(f"{len(shared)} of {len(head)} head solids have a path that the base also has; only these are compared for movement")


if __name__ == "__main__":
    main()
