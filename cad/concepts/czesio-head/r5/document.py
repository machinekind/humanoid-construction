"""Persist and inspect the standalone FreeCAD document for R5."""

import design
import geometry

# isort: split
import assembly

TARGET = geometry.HERE / "Czesio-Head-R5.FCStd"


def colour(item):
    if item.name == "Hood":
        return "343e49"
    if item.name.endswith("Stop") or item.name == "YawPillar":
        return "b55036"
    if item.name == "Bar":
        return "607486"
    if item.part.startswith("R5-") and item.part != "R5-Crank":
        return "466071"
    return assembly.colour(item)


def create():
    assembly.create(TARGET, geometry, design.parts, "CzesioR5", colour)


if __name__ == "__main__":
    assembly.verify(TARGET, geometry, design.build())
