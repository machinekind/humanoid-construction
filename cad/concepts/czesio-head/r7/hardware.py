"""One catalogue interface for the neck, controller cassette and camera."""

from contextlib import contextmanager
from itertools import product

import numpy as np

import kinematics  # noqa: F401 - register the common FreeCAD library

# isort: split
from model import App, Item, Part, R, V, Z, box, disk, loads, moved, pose, solid_body

SIDES = (("Left", 1), ("Right", -1))
PCD = tuple(product((-20.5 / np.sqrt(2), 20.5 / np.sqrt(2)), repeat=2))
OUTPUT = [(12 * np.cos(a), 12 * np.sin(a)) for a in np.arange(6) * np.pi / 3]
DOWELS = [(0, 12.5), (-12.5 * np.sqrt(3) / 2, -6.25)]
DRIVE = "DM-J3507-2EC"
OAK = "OAK-4-D-Wide"


def rounded(x0, x1, y0, y1, z0, z1, r):
    a = box(x0, x1, y0, y1, z0, z1)
    return a.makeFillet(r, [e for e in a.Edges if e.BoundBox.ZLength > z1 - z0 - 0.01])


def bore(s, x, y, z, axis, r, h):
    return s.cut(Part.makeCylinder(r, h, V(x, y, z), axis))


def output_holes(s, h):
    for x, y in OUTPUT:
        s = s.cut(disk(1.7, -1, h + 1, x, y))
    for x, y in DOWELS:
        s = s.cut(disk(1.5, -1, 4.35, x, y))
    return s


class Kit:
    def __init__(self):
        self.items = []
        self.library = {}
        self.opened = []

    def load(self, folder, code):
        if code not in self.library:
            path = str(loads.CAD / "components" / folder / (code + ".FCStd"))
            doc = next(
                (d for d in App.listDocuments().values() if d.FileName == path), None
            )
            if doc is None:
                doc = App.openDocument(path)
                self.opened.append(doc)
            self.library[code] = doc
        return self.library[code]

    def add(self, name, part, group, shape, density=2.7, body=None):
        if body is None:
            body = solid_body(shape, density)
        self.items.append(Item(name, part, group, shape, body))

    def stock(self, name, code, group, p, folder="fasteners", component="Body"):
        doc = self.load(folder, code)
        obj = doc.getObject(component)
        role = code
        if component == "Rotor":
            role = "Output"
            b = loads.Body(0.0, np.zeros(3), np.zeros((3, 3)))
        else:
            b = loads.located(loads.component(obj), p)
            if code == DRIVE:
                assert obj.RatedVoltage == "48 V"
                role += " (48 V)"
        shape = obj.Shape
        if code == DRIVE and component == "Body":
            # The portable cylinder fills the rear connector recess. Only remove
            # the volume clear of the supplier case. Keep the catalogue inertia.
            shape = shape.cut(box(-7, 7, 19.3, 24, -39, -31.65))
        self.add(name, role, group, moved(shape, p), body=b)

    def screw(self, name, size, group, x, y, z, normal=Z):
        self.stock(name, "SHCS-M" + size, group, pose(x, y, z, R(Z, normal)))

    def flange(self, prefix, group, at, h):
        self.stock(prefix + "Flange", DRIVE, group, at, "actuators", "Rotor")
        for j, (x, y) in enumerate(OUTPUT):
            self.stock(
                prefix + "Clamp" + str(j), f"SHCS-M3x{h + 4}", group, at * pose(x, y, h)
            )
        for j, (x, y) in enumerate(DOWELS):
            self.stock(prefix + "Dowel" + str(j), "Pin-3x7", group, at * pose(x, y, -3))


@contextmanager
def catalogue():
    kit = Kit()
    try:
        yield kit
    finally:
        for doc in reversed(kit.opened):
            App.closeDocument(doc.Name)
