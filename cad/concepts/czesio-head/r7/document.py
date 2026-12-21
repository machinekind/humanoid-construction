"""Generate two native documents and verify the saved poses without the GUI."""

import cassette
import head
import kinematics as g
from hardware import OAK, catalogue

# isort: split
import assembly as old
from model import App, R, V, Z, loads, pose

TARGET = g.HERE / "Czesio-Head-R7.FCStd"
INSTALLED = g.HERE / "Czesio-with-R7.FCStd"
HEIGHT = 1060.0


def colour(item):
    if item.name in ("Mask", "NeckGuard"):
        return "343d47"
    if item.name in ("PiFrame", "PiLid", "CardFrame"):
        return "41464e"
    if item.part in ("R7-Crank", "R7-Bench", "R7-Gimbal"):
        return "8697ac"
    if item.part.startswith("R7-"):
        return "475f72"
    return old.colour(item)


def features(host, item, kit):
    from oak4 import rgb

    if item.name == "Oak":
        feature = host.newObject("App::Part", "Oak")
        feature.Placement = item.shape.Placement
        for lens in kit.library[OAK].Body.Group:
            if not hasattr(lens, "Shape") or lens.Shape.isNull():
                continue
            o = feature.newObject("Part::Feature", "Optical" + lens.Name)
            o.Label = lens.Label
            o.Shape = lens.Shape.copy()
            o.ViewObject.DisplayMode = "Shaded"
            o.ViewObject.ShapeAppearance = lens.ViewObject.ShapeAppearance
            o.ViewObject.Transparency = lens.ViewObject.Transparency
    else:
        feature = host.newObject("Part::Feature", item.name)
        feature.Shape = item.shape.copy()
        feature.ViewObject.DisplayMode = "Shaded"
        feature.ViewObject.ShapeColor = rgb(colour(item))
        feature.ViewObject.Deviation = 0.15
        feature.ViewObject.AngularDeflection = 8.0
    feature.Label = f"{item.part}  ·  {item.name}"
    feature.addProperty("App::PropertyString", "OrderCode", "Parts")
    feature.OrderCode = item.part
    feature.addProperty("App::PropertyFloat", "EstimatedGrams", "Parts")
    feature.EstimatedGrams = item.body.mass * 1000


def orient(doc, at, span):
    import FreeCADGui as Gui

    view = Gui.getDocument(doc.Name).activeView()
    q = R(V(1, 0, 0), Z, V(1, -0.66, 0.26), "ZYX")
    pos = " ".join(map(str, V(*at) + q.multVec(Z) * 2600))
    rot = " ".join(map(str, [*q.Axis, q.Angle]))
    view.setCamera(f"""OrthographicCamera {{
    viewportMapping ADJUST_CAMERA
    position {pos}
    orientation {rot}
    nearDistance 20
    farDistance 4500
    aspectRatio 1
    focalDistance 2600
    height {span}
    }}""")
    Gui.updateGui()


def standalone():
    doc = App.newDocument("CzesioHeadR7")
    old.controls(doc, g)
    # Use the positive branch in physical coordinates. The shared controls use
    # the negative branch for forward cranks. Check all groups before saving.
    for side in g.motion.SIDES:
        calc = doc.getObject(side + "IK")
        formula = dict(calc.ExpressionEngine)["TipAngle"]
        calc.setExpression("TipAngle", formula.replace("- acos", "+ acos"))
    doc.Tilt.Label = "07  Moving yaw drive and rear arms  ·  X"
    doc.Camera.Label = "08  Yaw flange, optical bench and face  ·  Z"
    with catalogue() as kit:
        for i in head.parts(kit):
            features(doc.getObject(i.group), i, kit)
    doc.recompute()
    old.check_pose(doc, g.frames)
    orient(doc, (0, 0, 61), 318)
    doc.saveAs(str(TARGET))
    return doc


def link(host, name, source, at=None):
    add = host.newObject if hasattr(host, "newObject") else host.addObject
    obj = add("App::Link", name)
    obj.LinkedObject = source
    obj.LinkTransform = at is None
    obj.LinkPlacement = pose() if at is None else at
    obj.Label = source.Label
    obj.Visibility = True
    return obj


def wiring(rail, mechanism):
    from oak4 import rgb

    import loom

    host = rail.newObject("App::Part", "Harness")
    host.Label = "Head wiring"
    labels = {
        "Feed": "Torso feed · 48 V and CAN boundary",
        "RightTap": "Right drive · inline joint",
        "RightLead": "Right drive · motor drop",
        "RightPlug": "Right drive · SH1.0 envelope",
        "Jumper": "Neck jumper · right to left",
        "LeftTap": "Left drive · inline joint",
        "LeftLead": "Left drive · motor drop",
        "LeftPlug": "Left drive · SH1.0 envelope",
        "YawLead": "Left to yaw · service loop",
        "YawPlug": "Yaw drive · SH1.0 envelope",
        "CameraPlug": "Camera · M12 envelope",
        "CameraLead": "Camera · PoE service loop",
        "PiPower": "Pi · USB-C envelope",
        "PiData": "Pi · Ethernet envelope",
    }
    angle = " + ".join(
        f"abs({mechanism.Name}#Pose.{key}Deg)" for key in ("Yaw", "Pitch", "Roll")
    )
    shapes = loom.neutral()
    assert shapes.keys() == labels.keys()
    for name, label in labels.items():
        obj = host.newObject("Part::Feature", name)
        obj.Label = label
        obj.Shape = shapes[name]
        obj.ViewObject.DisplayMode = "Shaded"
        # No limb tape colour or CAN assignment for the proposed head.
        colour = "27313a" if name.endswith(("Tap", "Plug")) else "424b56"
        if name == "CameraLead":
            colour = "d37532"
        if name.startswith("Pi"):
            colour = "8599ab"
        obj.ViewObject.ShapeColor = rgb(colour)
        if name.startswith(("Camera", "Yaw")):
            obj.setExpression("Visibility", f"({angle}) < 0.000001 ? 1 : 0")


def installed(mechanism):
    robot = App.openDocument(str(loads.CAD / "assemblies/Czesio.FCStd"), False)
    controllers = App.openDocument(
        str(loads.CAD / "assemblies/Controllers.FCStd"), False
    )
    doc = App.newDocument("CzesioWithR7")
    doc.saveAs(str(INSTALLED))
    link(doc, "CzesioModel", robot.Assembly, pose())
    rail = doc.addObject("App::Part", "Rail")
    rail.Label = "Upper rails  ·  Czesio"
    rail.setExpression(
        "Placement",
        f"{robot.Name}#Component017.Placement * placement(vector(0;0;237.17586101649);rotation(vector(0;0;1);0))",
    )
    root = rail.newObject("App::Part", "InstalledHead")
    root.Label = "Czesio R7  ·  head and neck"
    for name in old.LABELS:
        link(root, name + "View", mechanism.getObject(name))
    cards = rail.newObject("App::Part", "Cassette")
    cards.Label = "R7  ·  controller cassette"
    with catalogue() as kit:
        cassette.vertical(kit)
        cassette.rear(kit)
        for i in kit.items:
            if i.name == "JumperTie":
                tie = link(
                    cards, i.name, kit.library[cassette.TIE].Loop105, cassette.TIE_POSE
                )
                tie.Label = "Neck jumper · Ø10.5 tie · Substitute"
            else:
                features(cards, i, kit)
    for name, location in cassette.FRAMES.items():
        link(cards, name, controllers.getObject(name).LinkedObject, location)
    wiring(rail, mechanism)
    doc.recompute()
    check_installed(doc)
    orient(doc, (-6, 0, 1054), 555)
    doc.save()


def check_installed(doc):
    assert doc.Rail.Placement.isSame(pose(z=HEIGHT), 5e-5), doc.Rail.Placement
    assert len(doc.InstalledHead.Group) == 8
    assert doc.JumperTie.LinkedObject.Name == "Loop105"
    assert doc.JumperTie.Placement.isSame(cassette.TIE_POSE, 1e-6)
    for name, location in cassette.FRAMES.items():
        assert doc.getObject(name).Placement.isSame(location, 1e-6)
    assert doc.CameraView.LinkedObject.Document.FileName == str(TARGET)
    assert all(o.isValid() for o in doc.Objects)
    assert (
        abs(doc.InstalledHead.Shape.optimalBoundingBox(False).ZMax - (g.PIVOT[2] + 113))
        < 0.01
    )


def create():
    for path in [TARGET, INSTALLED]:
        if path.exists():
            raise FileExistsError(f"Move {path.name} aside before regeneration")
    installed(standalone())


def verify():
    import loom

    old.verify(TARGET, g, head.build())
    doc = App.openDocument(str(INSTALLED))
    check_installed(doc)
    for name, part in loom.neutral().items():
        stored = doc.getObject(name).Shape
        assert stored.CenterOfGravity.isEqual(part.CenterOfGravity, 1e-4), name
        assert abs(stored.Volume - part.Volume) < 0.001, name
    bench = doc.CameraView.LinkedObject.Document
    for q in [(60, 40, -15), (-60, -15, 15), (0, 0, 0)]:
        bench.Pose.YawDeg, bench.Pose.PitchDeg, bench.Pose.RollDeg = q
        bench.recompute()
        doc.recompute()
        for name in ("CameraPlug", "CameraLead", "YawPlug", "YawLead"):
            assert doc.getObject(name).Visibility == (q == (0, 0, 0)), name
        for view in doc.InstalledHead.Group:
            linked = view.LinkedObject
            assert view.Shape.CenterOfGravity.isEqual(
                linked.Shape.CenterOfGravity, 1e-5
            ), view.Name
    print("Linked Czesio follows the head pose at the upper rails")


if __name__ == "__main__":
    verify()
