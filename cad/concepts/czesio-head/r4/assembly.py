"""Generate and check the self-contained, expression-driven FreeCAD bench model."""

from itertools import product

import motion
from model import HERE, App, loads, parts, placement
from motion import LIMITS, SIDES, frames

TARGET = HERE / "Czesio-Head-R4.FCStd"
LABELS = {
    "Base": "01  Fixed bridge and lower motors",
    "LeftDrive": "02  Left crank",
    "LeftRod": "03  Left link",
    "RightDrive": "04  Right crank",
    "RightRod": "05  Right link",
    "Pitch": "06  Pitch ring  ·  Y",
    "Tilt": "07  Roll carrier and fixed output  ·  X",
    "Camera": "08  Camera and turning motor case  ·  Z",
}


def vector(v):
    return "vector(" + "; ".join(map(str, v)) + ")"


def controls(doc, kinematics=motion):
    CRANK, ROD = kinematics.CRANK, kinematics.ROD
    MOTOR, LUG = kinematics.MOTOR, kinematics.LUG
    PIVOT, SHAFT = kinematics.PIVOT, kinematics.SHAFT
    pose = doc.addObject("App::VarSet", "Pose")
    pose.Label = "Joint angles (degrees)"
    rotations = []
    for axis, (lo, hi) in zip(("Yaw", "Pitch", "Roll"), LIMITS, strict=True):
        name = axis + "Deg"
        pose.addProperty(
            "App::PropertyFloatConstraint",
            name,
            "Angles",
            f"{axis} in degrees, {lo} to {hi}",
        )
        setattr(pose, name, (0.0, float(lo), float(hi), 1.0))
        # FloatConstraint bounds can be lost when reopening a dynamic property.
        rotations.append(f"min(max(Pose.{name}; {lo}); {hi})")
    yaw_deg, pitch_deg, roll_deg = rotations
    pitch = f"rotation(vector(0;1;0);{pitch_deg})"
    roll = f"rotation(vector(1;0;0);{roll_deg})"
    yaw = f"rotation(vector(0;0;1);{yaw_deg})"
    expressions = {
        "Pitch": f"placement({vector(PIVOT)};{pitch})",
        "Tilt": f"placement({vector(PIVOT)};{pitch}*{roll})",
        "Camera": f"placement({vector(PIVOT)};{pitch}*{roll}*{yaw})",
    }
    # Keep all linkage calculations native so the document moves without a macro.
    for i, side in enumerate(SIDES):
        calc = doc.addObject("App::VarSet", side + "IK")
        calc.Label = side + " linkage (derived)"

        def value(key, expression, kind="Float", calc=calc):
            calc.addProperty("App::Property" + kind, key, "Dimensions")
            calc.setExpression(key, expression)
            calc.setEditorMode(key, 1)

        value(
            "Anchor", f"{pitch}*{roll}*{vector(LUG[i])} - {vector(MOTOR[i])}", "Vector"
        )
        value("Span", "sqrt(Anchor.x^2 + Anchor.z^2)")
        value(
            "TipAngle",
            f"atan2(Anchor.z; Anchor.x) - acos((Span^2 + Anchor.y^2 + {CRANK**2 - ROD**2}) / ({2 * CRANK} * Span))",
            "Angle",
        )
        value(
            "Tip",
            f"vector({CRANK} * cos(TipAngle);0;{CRANK} * sin(TipAngle))",
            "Vector",
        )
        value("LinkAxis", "Anchor - Tip", "Vector")
        key = calc.Name
        expressions[side + "Drive"] = (
            f"placement({vector(PIVOT + SHAFT[i])};rotation(vector(0;1;0);-{key}.TipAngle))"
        )
        axis = key + ".LinkAxis"
        expressions[side + "Rod"] = (
            f"placement({vector(PIVOT + MOTOR[i])}+{key}.Tip;"
            f"rotation(vector(0;1;0);atan2({axis}.x;{axis}.z))*"
            f"rotation(vector(1;0;0);-asin({axis}.y/{ROD})))"
        )
    for group, label in LABELS.items():
        member = doc.addObject("App::Part", group)
        member.Label = label
        if group in expressions:
            member.setExpression("Placement", expressions[group])
    doc.recompute()


def check_pose(doc, frames=frames):
    for q in product(*[(lo, 0, hi) for lo, hi in LIMITS]):
        doc.Pose.YawDeg, doc.Pose.PitchDeg, doc.Pose.RollDeg = q
        doc.recompute()
        for key, t in frames(*q).items():
            actual = doc.getObject(key).Placement
            if not actual.isSame(placement(t), 1e-6):
                raise ValueError(f"{key} at {q}: {actual}, expected {placement(t)}")
    doc.Pose.YawDeg, doc.Pose.PitchDeg, doc.Pose.RollDeg = 70, 42, -20
    doc.recompute()
    for key, t in frames(60, 40, -15).items():
        assert doc.getObject(key).Placement.isSame(placement(t), 1e-6), key
    doc.Pose.YawDeg = doc.Pose.PitchDeg = doc.Pose.RollDeg = 0
    doc.recompute()
    assert not [o.Name for o in doc.Objects if not o.isValid()]
    print("Validated 27 FreeCAD poses against the analytical model")


def colour(item):
    """Inspection colours separate the motor cases from the two cradles."""
    if item.name in ("LeftCase", "RightCase"):
        return "217687"
    if item.name == "YawCase":
        return "c47a32"
    if item.name in ("Crown", "LeftTemple", "RightTemple", "Chin"):
        return "2c2e31"
    if item.name in ("Gimbal", "LeftCrank", "RightCrank", "Journal"):
        return "748391"
    if item.part in ("Neck-Coupler", "KBRM-03"):
        return "222931"
    if item.part.startswith(("R4-", "Neck-")):
        return "3b4855"
    return "a4abb2"


def create(
    target=TARGET,
    kinematics=motion,
    make_parts=parts,
    document_name="CzesioR4",
    paint=colour,
):
    """Run from FreeCAD with the GUI active, to persist colours and lens transparency."""
    import FreeCADGui as Gui
    from oak4 import rgb

    source_path = str(loads.CAD / "assemblies/Head.FCStd")
    if any(d.FileName == source_path for d in App.listDocuments().values()):
        raise RuntimeError("Close the R3 assembly before regenerating")
    if target.exists():
        raise FileExistsError(f"Move {target.name} aside before regenerating")
    source = App.openDocument(source_path)
    try:
        model = make_parts(source)
        doc = App.newDocument(document_name)
        controls(doc, kinematics)
        for i in model:
            host = doc.getObject(i.group)
            if i.name == "Oak":
                feature = host.newObject("App::Part", "Oak")
                feature.Placement = i.shape.Placement
                for optical in source.Oak.LinkedObject.Group:
                    if not hasattr(optical, "Shape") or optical.Shape.isNull():
                        continue
                    o = feature.newObject("Part::Feature", "Optical" + optical.Name)
                    o.Label = optical.Label
                    o.Shape = optical.Shape.copy()
                    o.ViewObject.DisplayMode = "Shaded"
                    o.ViewObject.ShapeAppearance = optical.ViewObject.ShapeAppearance
                    o.ViewObject.Transparency = optical.ViewObject.Transparency
            else:
                feature = host.newObject("Part::Feature", i.name)
                feature.Shape = i.shape.copy()
                feature.ViewObject.DisplayMode = "Shaded"
                feature.ViewObject.ShapeColor = rgb(paint(i))
                feature.ViewObject.LineWidth = 1.0
            feature.Label = f"{i.part}  ·  {i.name}"
            feature.addProperty("App::PropertyString", "OrderCode", "Parts")
            feature.OrderCode = i.part
            feature.addProperty("App::PropertyFloat", "EstimatedGrams", "Parts")
            feature.EstimatedGrams = i.body.mass * 1000
        doc.recompute()
        check_pose(doc, kinematics.frames)
        view = Gui.getDocument(doc.Name).activeView()
        view.setCameraOrientation(
            App.Rotation(
                App.Vector(0, 0, 1),
                App.Vector(0, 0, 1),
                App.Vector(1, -0.82, 0.38),
                "ZYX",
            )
        )
        view.fitAll()
        Gui.updateGui()
        doc.saveAs(str(target))
    finally:
        App.closeDocument(source.Name)


def verify(target=TARGET, kinematics=motion, model=None):
    if model is None:
        from model import build

        model = build()
    doc = App.openDocument(str(target))
    try:
        check_pose(doc, kinematics.frames)
        for i in model:
            obj = doc.getObject(i.name)
            assert (
                obj.OrderCode == i.part
                and obj.getParentGeoFeatureGroup().Name == i.group
            )
            assert abs(obj.EstimatedGrams - i.body.mass * 1000) < 1e-5, i.name
            assert abs(obj.Shape.Volume - i.shape.Volume) < 1e-4, i.name
            assert obj.Shape.CenterOfGravity.isEqual(i.shape.CenterOfGravity, 1e-5), (
                i.name
            )
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    verify()
