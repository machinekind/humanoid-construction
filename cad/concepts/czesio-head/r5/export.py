"""Export head rigid bodies and undeformed OpenCascade solids for the solvers."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

import design
import geometry as g

# isort: split
import model
import motion

STRUCTURES = ("Bridge", "LeftPost", "Gimbal", "Housing", "Reaction", "Bar", "LeftCrank")


def vector(values):
    return " ".join(f"{n:.12g}" for n in values)


def inertial(node, b):
    inertia = b.inertia / 1e6
    ET.SubElement(
        node,
        "inertial",
        mass=str(b.mass),
        pos=vector(b.centre / 1000),
        fullinertia=vector(inertia[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]),
    )


def write(folder, items, geometry):
    folder.mkdir(exist_ok=True, parents=True)
    for i in items:
        if i.name in STRUCTURES:
            i.shape.exportBrep(str(folder / (i.name + ".brep")))
    bodies = model.bodies(items)

    def fixed(keys):
        return model.loads.combine(
            [
                model.loads.located(
                    bodies[k], model.placement(geometry.frames(0, 0, 0)[k])
                )
                for k in keys
            ]
        )

    # The servo dynamics check retains all moving links. For the walking policy
    # freeze the light cranks and rods on the base in their neutral poses.
    for mode in ("locked", "moving"):
        root = ET.Element("body", name="neck_base", pos="0 0 0.237175861")
        if mode == "locked":
            inertial(root, fixed(bodies))
        else:
            inertial(
                root, fixed([k for k in bodies if k not in ("Pitch", "Tilt", "Camera")])
            )
            parent = root
            for key, name, axis, limits in (
                ("Pitch", "pitch", "0 1 0", 1),
                ("Tilt", "roll", "1 0 0", 2),
                ("Camera", "yaw", "0 0 1", 0),
            ):
                parent = ET.SubElement(
                    parent,
                    "body",
                    name="neck_" + name,
                    pos=vector(geometry.PIVOT / 1000) if key == "Pitch" else "0 0 0",
                )
                inertial(parent, bodies[key])
                ET.SubElement(
                    parent,
                    "joint",
                    name="neck_" + name,
                    type="hinge",
                    axis=axis,
                    limited="true",
                    range=vector(np.radians(motion.LIMITS[limits])),
                )
        ET.indent(root)
        (folder / f"{mode}.xml").write_text(
            ET.tostring(root, encoding="unicode") + "\n"
        )
    print(folder, fixed(bodies))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    folder = cli.parse_args().folder
    write(folder / "r4", model.build(), motion)
    write(folder / "r5", design.build(), g)
