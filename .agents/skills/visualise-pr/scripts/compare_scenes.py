# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""List what differs between two exported scenes.

    uv run compare_scenes.py <base-scene> <head-scene>

Reports, part by part:

    count     installed occurrences in each scene, where the number differs
    geometry  parts whose own shape changed, with volume, area and size
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

CHANGED = 1e-4  # relative difference in volume, area or size


def load(scene_dir):
    return json.loads((scene_dir / "scene.json").read_text())["instances"]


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
    arguments = parser.parse_args()
    base, head = load(arguments.base), load(arguments.head)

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


if __name__ == "__main__":
    main()
