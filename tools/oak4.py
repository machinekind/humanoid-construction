"""Finish the pinned Luxonis OAK 4 D enclosure and show its non-IR front panel."""

import FreeCAD as App
import Part

V = App.Vector
X = V(1, 0, 0)
# The AP203 file has no finishes. These display colours follow the Luxonis
# product photographs and diagram. They are not procurement colour codes.
ALUMINIUM = "c9c9c8"
NICKEL = "a9aaac"
SEAL = "242329"
MASK = "1b1830"
GLASS = "493c80"
AXIS_Z = 21.52
APERTURES = ((-37.5, 8.0), (0.0, 7.5), (37.5, 8.0))


def rgb(value):
    return tuple(channel / 255 for channel in bytes.fromhex(value))


def item(parent, name, label, shape, colour):
    obj = parent.newObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    obj.ViewObject.DisplayMode = "Shaded"
    obj.ViewObject.ShapeColor = rgb(colour)
    return obj


def window(parent, shape):
    pane = item(parent, "Window", "Front glass", shape, GLASS)
    pane.ViewObject.Transparency = 79
    return pane


def add_optics(parent, pane):
    """Illustrate optics inside the mask openings, behind the actual front surface."""
    # Copy the printed region at the back of the glass as a zero-thickness
    # face. The 12 µm offset into the pane prevents flicker against the seal.
    back = next(
        f
        for f in pane.Shape.Faces
        if f.Area > 4000 and abs(f.CenterOfMass.x - 46.65) < 0.001
    )
    mask = item(
        parent, "Mask", "Printed glass mask", back.copy().translated(X * 0.012), MASK
    )
    mask.ViewObject.Lighting = "Two side"
    for y in (-48.71, 48.71):
        insert = Part.makeCylinder(0.74, 0.16, V(46.47, y, 12.346), X)
        item(parent, "Port", "Front port backing", insert, "0b0a10")
    for y, radius in APERTURES:
        label = "RGB" if not y else "Left stereo" if y > 0 else "Right stereo"
        # Thin display inserts in the adhesive cutouts. The manufacturer only
        # supplies the openings, not the lens prescription or entrance pupils.
        bore = 3.8 if not y else 4.65
        centre = V(46.47, y, AXIS_Z)
        for name, outer, inner, depth, colour in (
            ("Bezel", radius, bore, 0.10, "282638"),
            ("Ring", bore, bore - 0.38, 0.14, "555364"),
            ("Barrel", bore - 0.38, bore - 0.85, 0.12, "181623"),
            ("Optic", bore - 0.85, bore - 1.2, 0.15, "43405a"),
        ):
            rim = Part.makeCylinder(outer, depth, centre, X)
            rim = rim.cut(Part.makeCylinder(inner, depth, centre, X))
            item(parent, name, f"{label} · {name.lower()}", rim, colour)
        pupil = Part.makeCylinder(bore - 1.2, 0.17, centre, X)
        item(parent, "Pupil", f"{label} · display lens", pupil, "111224")

    strip = Part.makeBox(0.16, 18.8, 1.7, V(46.47, -9.4, 5.06))
    strip = strip.makeFillet(0.849, [e for e in strip.Edges if e.Length < 0.17])
    led = item(parent, "StatusLED", "RGB status light · example state", strip, "55dbff")
    material = led.ViewObject.ShapeMaterial
    material.EmissiveColor = rgb("28b9f4")
    led.ViewObject.ShapeMaterial = material


def connector_finish(obj, centre, radius):
    """Distinguish the insulating insert from the machined connector shell."""
    materials = []
    for face in obj.Shape.Faces:
        x, y, z = face.CenterOfMass
        inside = (
            x < -5
            and max(face.BoundBox.YLength, face.BoundBox.ZLength) <= 2 * radius + 0.05
            and (y - centre) ** 2 + (z - 13.911) ** 2 <= radius**2
        )
        material = App.Material()
        material.DiffuseColor = rgb(SEAL if inside else NICKEL)
        materials.append(material)
    obj.ViewObject.ShapeAppearance = materials


def populate(body, solids):
    """Keep both STEP window options, with only the three-aperture one installed."""
    # The verified 260430 export puts two different glass panes and two
    # identical adhesive layers at the same coordinates.
    if len(solids) != 45 or [len(s.Faces) for s in solids[14:18]] != [25, 24, 32, 24]:
        raise ValueError("Check the OAK 4 D enclosure revision and window order")
    enclosure = body.newObject("App::Part", "Enclosure")
    enclosure.Label = "Luxonis · OAK 4 D enclosure"
    for name, label, indexes, colour in (
        ("Housing", "Rear heat sink", [0], ALUMINIUM),
        ("Vent", "Vented middle housing", [11], ALUMINIUM),
        ("Lip", "Front frame", [13], ALUMINIUM),
        ("M8", "M8 connector", [6], NICKEL),
        ("M12", "M12 connector", [8], NICKEL),
        ("USB", "USB-C connector", [10], SEAL),
        ("Gaskets", "Seals and window adhesive", [7, 9, 12, 15, 32], SEAL),
        ("Fasteners", "Case fasteners", list(range(33, 45)), NICKEL),
        ("Inserts", "Internal inserts", [1, 2, 3, 4, 5, *range(18, 32)], SEAL),
    ):
        parts = [solids[i] for i in indexes]
        shape = parts[0] if len(parts) == 1 else Part.makeCompound(parts)
        obj = item(enclosure, name, label, shape, colour)
        if name == "M12":
            connector_finish(obj, 18.382, 4.35)
        elif name == "M8":
            connector_finish(obj, 0, 3.55)
    pane = window(enclosure, solids[14])
    other = body.Document.addObject("Part::Feature", "AlternateWindow")
    other.Label = "Alternate STEP window and adhesive · not installed"
    other.Shape = Part.makeCompound(solids[16:18])
    other.Visibility = False
    optics = body.newObject("App::Part", "Optics")
    optics.Label = "Illustrative optics and RGB light"
    add_optics(optics, pane)
    body.Scope = (
        "Local reference. Enclosure contains the 43 installed STEP solids. "
        "Optics are illustrative. No redistribution grant verified."
    )
