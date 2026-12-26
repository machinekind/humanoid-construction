"""Head Pi 5, Waveshare 33364 and connector clearances. The Pi faces up, ports aft."""

from math import sqrt

from mechanics import Part, Pose, R, V, X, Y, Z, box, cylinder, joint, ring, rounded
from optics import USB
from support import FEET, TOP, UNDER
from torso import PI_HOLES

# Soldered bush faces in the Waveshare STEP. Reference the stack to the top of the PCB.
STAND, BUSH, EXTENSION = 15, 4.5, 7
UPPER = TOP + STAND + 1.4
WAVE = Pose(V(23.5, 45.75, UPPER), R(Z, 180))
HEAD_PI = Pose(V(-9, -17.75, UPPER + BUSH + EXTENSION), R(Z, 180))
PORT = HEAD_PI.multVec(V(55.6, 1.1, 13.6))
POWER = HEAD_PI.multVec(V(-21.3, -29.6, 3.6))
JACKS = [45.75 - d for d in (75.5, 55.5, 35.5, 15.5)]
EXIT = V(38, USB.y - 13.357, USB.z)
HOST = PORT - 27 * X
RADIUS = (V(0, HOST.y, HOST.z) - V(0, EXIT.y, EXIT.z)).Length / 2


def board():
    # Keep the taller five-pin variant in the clearance check. The product photo
    # shows unpopulated pads. Raise the Pi above either version.
    plate = rounded(box(-61.5, 23.5, -45.75, 45.75, UPPER - 1.0, UPPER), 3, Z)
    bushes = []
    for x in (-38, 20):
        for y, h in [(-42.25, BUSH), (6.75, BUSH), (42.75, 7)]:
            p = V(x, y, UPPER - 1.4)
            plate = plate.cut(cylinder(4.2, p, Z, 2))
            bushes.append(
                ring(4.19, 2.5, p, Z, 1.4).fuse(ring(5.5, 2.5, p + 1.4 * Z, Z, h))
            )
    chips = box(-42, 22, -38, 38, UPPER - 5.3, UPPER - 1)
    for x in (-38, 20):
        chips = chips.cut(cylinder(5, (x, 6.75, UPPER - 6), Z, 7))
    feet = [ring(5.5, 2.5, (x, y, TOP), Z, STAND) for x, y in FEET]
    risers = []
    for u, v in PI_HOLES:
        p = HEAD_PI.multVec(V(u, v, 0))
        risers.append(ring(5, 2.65, p, -Z, EXTENSION))
        if p.y > 0:
            # The two inboard posts terminate above the network magnetics.
            risers.append(cylinder(4.5, p + 1.6 * Z, Z, 2))
    ports = []
    for y in JACKS:
        jack = box(-64.83, -47.2, y - 8.3, y + 8.3, UPPER - 8, UPPER + 3.2)
        jack = jack.cut(box(-66, -54, y - 6.5, y + 6.5, UPPER - 7, UPPER + 2.2))
        ports.append(jack)
        plate = plate.cut(box(-65, -47.2, y - 8.3, y + 8.3, UPPER - 2, UPPER + 1))
    return {
        "Waveshare33364": plate,
        "BoardBushes": Part.makeCompound(bushes),
        "StackFeet": Part.makeCompound(feet),
        "PiSpacers": Part.makeCompound(risers),
        "EthernetBank": Part.makeCompound(ports),
        "NetworkChips": chips,
        "Auxiliary": box(-27, -11, 25, 38, UPPER, UPPER + 5),
        "OptionHeader": box(19, 22, -10, 3, UPPER, UPPER + 9),
        "PcieFold": box(24.5, 35.5, -34, -16, UPPER + 2, UPPER + 22),
    }


def mounts():
    # Pass through the four exposed outer posts. No threads shared with the Pi
    # and no access needed behind the two crowded inboard posts.
    joints = []
    for x, y in FEET:
        z = HEAD_PI.Base.z + 1.6 if y < 0 else UPPER + 7
        length = 40 if y < 0 else 35
        joints.append(joint(2, length, V(x, y, z), Z, z - UNDER, backing=(6, 0.5)))
    return {"StackMount": joints}


def cable_path():
    # A single half-turn in the inclined plane of the two ends of the USB lead.
    a = V(-104, EXIT.y, EXIT.z)
    b = V(-104, HOST.y, HOST.z)
    apex = (a + b) / 2 - X * RADIUS
    return Part.Wire(
        [Part.makeLine(EXIT, a), Part.Arc(a, apex, b).toShape(), Part.makeLine(b, HOST)]
    )


def jacket(wire, normal, radius):
    disk = Part.Wire([Part.makeCircle(radius, wire.Vertexes[0].Point, normal)])
    return wire.makePipeShell([disk], True, False)


def wiring():
    plug = rounded(
        box(
            USB.x - 3.75, USB.x + 3.75, USB.y - 17.857, USB.y, USB.z - 5.5, USB.z + 5.5
        ),
        1.8,
        Y,
    )
    strain = rounded(
        box(EXIT.x, USB.x, EXIT.y - 4.5, EXIT.y + 4.5, EXIT.z - 4.5, EXIT.z + 4.5), 2, X
    )
    host = rounded(
        box(HOST.x, PORT.x, PORT.y - 8.5, PORT.y + 8.5, PORT.z - 4.5, PORT.z + 4.5),
        1,
        X,
    )
    x, y, z = POWER
    supply = rounded(box(x - 6, x + 6, y, y + 20, z - 3.5, z + 3.5), 1, Y)
    a = V(x, 34.5, z)
    b = V(x, 54.5, z - 20)
    mid = a + 20 * Y / sqrt(2) - 20 * (1 - 1 / sqrt(2)) * Z
    power = Part.Wire(
        [
            Part.makeLine(POWER + 20 * Y, a),
            Part.Arc(a, mid, b).toShape(),
            Part.makeLine(b, V(x, b.y, 64)),
        ]
    )
    return {
        "CameraPlug": plug.fuse(strain).removeSplitter(),
        "CameraLead": jacket(cable_path(), X, 2.25),
        "HostPlug": host,
        "HeadSupply": supply,
        "HeadDrop": jacket(power, Y, 2.1),
    }


def access():
    return {
        "PatchPlugs": Part.makeCompound(
            [box(-103, -64.83, y - 8, y + 8, UPPER - 9, UPPER + 4) for y in JACKS]
        )
    }
