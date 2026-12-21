"""Replace only the controller carrier. Reuse both boards and their installed hardware."""

from itertools import product

from hardware import SIDES, bore, rounded

# isort: split
from model import App, Part, R, V, X, Y, Z, box, disk, loads, moved, pose

# RBE lies against the rear rail with components facing forwards.
RBE = pose(-51.5, 3.35, 3.0, R(Y, Z, X, "ZXY"))
WALL = pose(rot=R(Y, Z, X, "ZXY"))
PI = pose(-75.5, 11.3, -135, R(-Y, Z, -X, "ZXY"))
FRAMES = {"Pi": PI, "RBE": RBE}


CAMERA_GUIDE = V(-79.5, 16, 22)
# Turn the returning loop outboard of the mask at negative yaw overtravel.
CAMERA_TANGENT = V(0.30, 1, -0.4).normalize()
MOTOR_GUIDE = V(-21, 5.5, -57)
MOTOR_TANGENT = V(0.32, 0.48, -0.82).normalize()


TIE = "Cable-Tie-2.5x100"
TIE_POSE = pose(-11, 0, -71, R(Z, -X, -Y, "ZXY"))


def strain_relief():
    # The motor loom lifts out as one piece after removing the single
    # transverse jumper tie. Leave the space above both taps open.
    foot = box(-57, -53, -8, 8, -76, -38)
    arm = box(-57, -8, -5, 5, -76, -71.25)
    # Pass a 2.5 mm strap around the tongue and jumper. The buckle faces +X.
    centre = V(-11, -1.65, -71)
    slot = Part.makeCylinder(7.0, 3.3, centre, Y).cut(
        Part.makeCylinder(5, 3.3, centre, Y)
    )
    arm = arm.cut(slot).cut(box(-8.75, -7, -2.4, 2.4, -78, -70))
    # Open aft. The lead continues past the left edge of the rear card,
    # leaving a straight run on the fixed side and room for a retaining tie.
    # Offset the narrow support into the 38 mm wide bridge opening.
    saddle = box(-84.5, -70.5, 16, 24, 11, 30).fuse(box(-73, -55, 14.4, 17.8, 11, 30))
    saddle = bore(saddle, *(CAMERA_GUIDE - 6 * CAMERA_TANGENT), CAMERA_TANGENT, 4.6, 22)
    saddle = saddle.cut(box(-86, -78, 15, 25, 13, 28))
    for z in (10, 29):
        saddle = saddle.cut(box(-86, -70, 19, 22, z, z + 2))
    return foot.fuse(arm).fuse(saddle)


def vertical(kit):
    plate = rounded(-56, 49, -45, 35, -5.5, -3.0, 4)
    for x in (-30, 0, 30):
        plate = plate.cut(rounded(x - 11, x + 11, -36, 27, -7, 0, 5))
    for j, (x, y) in enumerate(product((-43.542, 43.542), (-24.604, 24.604))):
        plate = plate.fuse(disk(4, -5.5, 0, x, y)).cut(disk(1.5, -6, 1, x, y))
        kit.stock(
            f"RbeInsulator{j}", "Washer-PA-M3", "Base", RBE * pose(x, y, 2.630074)
        )
        kit.stock(f"RbeBolt{j}", "SHCS-M3x8", "Base", RBE * pose(x, y, 3.130074))
    plate = moved(plate, RBE)
    ear = box(-68, -54.5, -16, 16, 0, 4)
    for side, s in SIDES:
        ear = ear.cut(disk(2.2, -1, 5, -62.5, s * 10))
        kit.screw(side + "CardRail", "4x10", "Base", -62.5, s * 10, 4)
    kit.add(
        "CardFrame",
        "R7-CardFrame",
        "Base",
        plate.fuse(ear).fuse(strain_relief()).removeSplitter(),
        1.15,
    )
    loop = kit.load("fasteners", TIE).Loop105
    kit.add("JumperTie", TIE, "Base", moved(loop.Shape, TIE_POSE), 1.15)


def rear(kit):
    # The two unused taps are on the vertical rear wall, below the handle.
    # Work in the YZ plane so both the Pi and the lid come straight out aft.
    frame = rounded(-46, 47, -179, -94, -69.5, -65.5, 6)
    for x in (-29, 0, 29):
        frame = frame.cut(rounded(x - 11, x + 11, -151, -118, -71, -64, 4))
    for j, y in enumerate((-12, 57)):
        z = -77.28586078185
        a, b = (-17, -7) if j == 0 else (36, 62)
        ear = rounded(a, b, -110, z + 5, -69.5, -65.5, 4)
        frame = frame.fuse(ear).cut(disk(2.2, -71, -64, y, z))
        kit.screw(f"PiWall{j}", "4x8", "Base", -69.5, y, z, -X)
    for j, (u, v) in enumerate(product((-29, 29), (-24.5, 24.5))):
        loc = PI * pose(u, v)
        _, y, z = loc.Base
        frame = frame.fuse(disk(3.75, -75.5, -69, y, z))
        frame = frame.cut(disk(1.25, -76, -67, y, z))
        kit.stock(f"PiBolt{j}", "SHCS-M2.5x8", "Base", loc * pose(z=1.6))
    lid = rounded(-47, 47, -179, -94, -100, -97.5, 6)
    # Open sides for Ethernet, USB and storage. Keep the lower power exit open.
    lid = lid.fuse(box(-41, 41, -96.5, -94, -98, -76))
    lid = lid.fuse(box(-41, 18, -179, -176.5, -98, -76))
    for y in range(-32, 33, 8):
        lid = lid.cut(rounded(y - 2.25, y + 2.25, -158, -114, -101, -96, 2.2))
    for j, z in enumerate((-102, -171)):
        frame = frame.fuse(disk(4.5, -97.5, -68, 0, z))
        frame = frame.cut(disk(1.5, -98, -88, 0, z))
        lid = lid.cut(disk(1.7, -101, -96, 0, z))
        kit.screw(f"PiLidBolt{j}", "3x10", "Base", -100, 0, z, -X)
    for name, part in [("PiFrame", frame), ("PiLid", lid)]:
        kit.add(name, "R7-" + name, "Base", moved(part.removeSplitter(), WALL), 1.15)


def plugs():
    """Carry the project allowances on the actual Pi mounting frame."""
    return {
        "PiPower": moved(box(-27.3, -15.3, -49.6, -29.6, 0.1, 7.1), PI),
        "PiData": moved(box(55.6, 90.6, -25.3, -10.3, 3.1, 16.1), PI),
    }


def boards():
    path = str(loads.CAD / "assemblies/Controllers.FCStd")
    existing = next(
        (d for d in App.listDocuments().values() if d.FileName == path), None
    )
    doc = existing or App.openDocument(path)
    try:
        return {
            k: moved(doc.getObject(k).LinkedObject.Shape, v) for k, v in FRAMES.items()
        }
    finally:
        if existing is None:
            App.closeDocument(doc.Name)


def chest():
    path = str(loads.CAD / "assemblies/czesio/Chest.FCStd")
    existing = next(
        (d for d in App.listDocuments().values() if d.FileName == path), None
    )
    doc = existing or App.openDocument(path)
    parts = {}
    try:
        for link in doc.findObjects("App::Link"):
            place = link.getParentGeoFeatureGroup().getGlobalPlacement()
            solid = moved(link.Shape, pose(z=-237.17586101649) * place)
            if solid.BoundBox.ZMax > -195:
                parts["Chest/" + link.Name] = solid
    finally:
        if existing is None:
            App.closeDocument(doc.Name)
    return parts
