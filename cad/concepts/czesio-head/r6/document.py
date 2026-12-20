"""Build the native pose controls and inspect the saved R6 solids."""

import face
import layout

# isort: split
import assembly

TARGET = layout.HERE / "Czesio-Head-R6.FCStd"


def colour(item):
    if (
        item.name.endswith("Stop")
        or item.name.startswith("Stop")
        or item.name == "YawPillar"
    ):
        return "b55036"
    if item.name == "Chin":
        return "2c2e31"
    if item.name == "Bar":
        return "607486"
    if item.part.startswith(("R6-", "R5-")) and item.part != "R5-Crank":
        return "466071"
    return assembly.colour(item)


def create():
    assembly.create(TARGET, layout, face.parts, "CzesioR6", colour)


if __name__ == "__main__":
    assembly.verify(TARGET, layout, face.build())
