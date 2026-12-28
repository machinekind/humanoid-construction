"""Generate the portable head and the installation with two independent torso brackets."""

from pathlib import Path

import optics
import shell
import stack
import support
import torso
from mechanics import App, Part, Pose, R, V, Z, moved

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[2]
HEAD = HERE / "Fixed-R7.FCStd"
INSTALLED = HERE / "Czesio-with-Fixed-R7.FCStd"
COLOUR = {
    "OakBoard": "186745",
    "ComputeModule": "273036",
    "Heatsink": "a9b0b4",
    "Radio": "818c94",
    "PowerJack": "222326",
    "MicroUSB": "90979b",
    "OakUSB": "919ba0",
    "Sensors": "141820",
    "Lenses": "263961",
    "Ribbons": "c78440",
    "HeadPi": "206342",
    "Waveshare33364": "134d87",
    "PiSpacers": "aaa8a1",
    "PcieFold": "d4843d",
    "NetworkChips": "222834",
    "StackFeet": "b18f58",
    "BoardBushes": "9ea9b3",
    "EthernetBank": "959fa6",
    "Auxiliary": "ded8bc",
    "CameraLead": "e07c33",
    "HeadDrop": "258888",
    "Visor": "171c34",
    "Pedestal": "3d4954",
    "Deck": "475463",
    "Hood": "37424d",
    "Jaw": "37424d",
    "PatchPlugs": "658a9f",
}


def rgb(value):
    return tuple(c / 255 for c in bytes.fromhex(value))


def group(parent, name, label):
    obj = parent.newObject("App::Part", name)
    obj.Label = label
    return obj


def feature(parent, name, shape):
    obj = parent.newObject("Part::Feature", name)
    obj.Shape = shape
    view = obj.ViewObject
    view.DisplayMode = "Shaded"
    view.ShapeColor = rgb(COLOUR.get(name, "333a45"))
    view.AngularDeflection = 8
    view.Deviation = 0.1
    if name == "Visor":
        # Optional light edge paint, confined to the outer bevel.
        view.DiffuseColor = [
            rgb("bfc3c5")
            if f.CenterOfMass.x < optics.LIP - 0.01
            and (
                abs(f.CenterOfMass.y) > 68
                or f.CenterOfMass.z < 105
                or f.CenterOfMass.z > 143
            )
            else view.ShapeColor[:3]
            for f in shape.Faces
        ]
    if name == "HeadPi":
        view.DiffuseColor = [
            rgb("a0aaa9" if f.CenterOfMass.x < -41.6 else "2c373e")
            if f.CenterOfMass.z > stack.HEAD_PI.Base.z + 1.61
            else view.ShapeColor[:3]
            for f in shape.Faces
        ]
    return obj


def populate(parent, name, label, shapes):
    host = group(parent, name, label)
    for key, s in shapes.items():
        feature(host, key, Part.makeCompound(s) if isinstance(s, list) else s)
    return host


def link(parent, name, reference, position):
    obj = parent.newObject("App::Link", name)
    obj.LinkedObject = reference
    obj.LinkPlacement = position
    obj.Label = reference.Label
    return obj


def save(doc, path, centre, span):
    import FreeCADGui as Gui

    doc.recompute()
    for obj in doc.Objects:
        if not obj.isValid():
            raise ValueError(f"{obj.Label} — {obj.getStatusString()}")
    q = R(V(1, 0, 0), Z, V(1, -0.65, 0.28), "ZYX")
    pos = " ".join(map(str, V(*centre) + q.multVec(Z) * 2600))
    rot = " ".join(map(str, [*q.Axis, q.Angle]))
    Gui.getDocument(doc.Name).activeView().setCamera(f"""OrthographicCamera {{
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
    if doc.FileName:
        doc.save()
    else:
        doc.saveAs(str(path))


def head():
    return {
        "Pedestal": support.pedestal(),
        "Deck": support.deck(),
        "Carrier": optics.carrier(),
        "Visor": optics.visor(),
        "Hood": shell.hood(),
        "Jaw": shell.jaw(),
    }


def create():
    controllers = App.openDocument(str(CAD / "assemblies/Controllers.FCStd"), False)
    doc = App.newDocument("FixedR7")
    root = doc.addObject("App::Part", "FixedHead")
    root.Label = "Fixed R7 · shoulder rail datum"
    populate(root, "Prints", "PETG · six finished parts", head())
    populate(root, "Camera", "OAK-D-IoT-75 · DM1098OAKW", optics.camera())
    pi = moved(controllers.Pi.LinkedObject.Shape, stack.HEAD_PI)
    populate(
        root,
        "Compute",
        "Head Pi 5 and 33364 · mounting envelopes",
        {"HeadPi": pi} | stack.board(),
    )
    populate(root, "Wiring", "Camera USB 3 and head power exit", stack.wiring())
    populate(
        root,
        "Hardware",
        "Head fasteners",
        optics.fasteners() | support.fasteners() | stack.mounts(),
    )
    access = populate(root, "Access", "Four patch plug allowances", stack.access())
    access.Visibility = False
    save(doc, HEAD, (-6, 0, 87), 286)

    robot = App.openDocument(str(CAD / "assemblies/Czesio.FCStd"), False)
    scene = App.newDocument("CzesioWithFixedR7")
    scene.saveAs(str(INSTALLED))
    base = scene.addObject("App::Part", "Installation")
    base.Label = "Czesio · standing"
    link(base, "Robot", robot.Assembly, Pose())
    rail = group(base, "Rail", "Shoulder rails · fixed R7 and torso controllers")
    rail.setExpression(
        "Placement",
        f"{robot.Name}#Component017.Placement * placement(vector(0;0;237.17586101649);rotation(vector(0;0;1);0))",
    )
    link(rail, "Head", root, Pose())
    populate(rail, "Brackets", "PETG · two torso mounts", torso.brackets())
    host = group(rail, "Boards", "Robot Pi 5 and RBE V2.0")
    link(host, "RobotPi", controllers.Pi.LinkedObject, torso.ROBOT_PI)
    link(host, "RbeBoard", controllers.RBE.LinkedObject, torso.RBE)
    populate(rail, "Fixings", "Torso fasteners and spacers", torso.fasteners())
    populate(
        rail, "Service", "Robot Pi · plug allowances", torso.plugs()
    ).Visibility = False
    save(scene, INSTALLED, (-6, 0, 1062), 492)
