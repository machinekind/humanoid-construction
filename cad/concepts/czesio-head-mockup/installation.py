"""Non-printing mounting and cable references for the fixed head."""

from math import cos, pi, sin, sqrt

from mockup import (
    CHEEK,
    CHEST,
    CORNERS,
    CROWN,
    EYE,
    M2_POCKET,
    M3_POCKET,
    NECK,
    PCB,
    SEAT,
    SIDES,
    USB_Z,
    VISOR,
    App,
    Part,
    V,
    X,
    Y,
    Z,
    box,
    cylinder,
    rounded,
    wire,
)

# Port centres on the camera and on the downward-facing Pi 5 in Controllers.
USB_X = PCB - 3.227
PI_PORT = V(22.1, 67.6, -73.6)


def camera():
    """DM1098OAKW envelope, not a component-level board model."""
    board = box(SEAT, PCB, -51.298, 47, EYE - 28, EYE + 7)
    for y, z in CORNERS:
        # The corner seats are open to the board edge along the diagonal.
        slot = box(51, 56, y, y + 5, z - 1.375, z + 1.375)
        angle = (45 if y > 0 else 135) * (1 if z > EYE else -1)
        slot.rotate(V(0, y, z), X, angle)
        board = board.cut(slot.fuse(cylinder(2.75, (51, y, z), X, 5)))
    module = box(43, SEAT, -28.16, 11.84, EYE - 27.35, EYE + 2.65)
    radio = box(PCB, PCB + 3.3, 12.9, 30.9, EYE - 18.7, EYE + 6.8)
    jack = box(PCB - 12.677, SEAT, -50.975, -36.475, EYE - 22.6, EYE - 13.6)
    usb = rounded(
        box(PCB - 4.827, SEAT, -51.643, -43.743, USB_Z - 4.47, USB_Z + 4.47), 1, Y
    )
    serial = box(PCB, PCB + 2.7, -52.496, -46.926, EYE - 16.69, EYE - 8.79)
    sensors, lenses, flex = [], [], []
    for y in (-37.5, 0, 37.5):
        h, r, depth = (4.25, 2.75, 4.4) if y else (5, 4.3, 6.18)
        block = box(PCB, PCB + 1.7, y - h, y + h, EYE - h, EYE + h)
        sensors.append(block.fuse(cylinder(2 * r, (PCB + 1.7, y, EYE), X, depth - 2)))
        lenses.append(cylinder(2 * r - 0.8, (PCB + depth - 0.3, y, EYE), X, 0.3))
        if y:
            flex.append(box(PCB + 0.84, PCB + 0.95, y - 4, y + 4, EYE - 23.75, EYE - h))
    return {
        "Board": board,
        "ComputeModule": module,
        "Radio": radio,
        "PowerJack": jack,
        "USBC": usb,
        "MicroUSB": serial,
        "Sensors": Part.makeCompound(sensors),
        "Lenses": Part.makeCompound(lenses),
        "Ribbons": Part.makeCompound(flex),
    }


def hexagon(width, length):
    radius = width / sqrt(3)
    corners = [
        (radius * cos(i * pi / 3), radius * sin(i * pi / 3), 0) for i in range(6)
    ]
    return Part.Face(wire(corners)).extrude(Z * length)


def joint(d, length, stack, seat, axis, rotate_nut=False):
    """Seat is on the part. Stack excludes the washer and includes the nut pocket."""
    head, key, across, height = {
        2: (3.8, 1.5, 4, 1.6),
        3: (5.5, 2.5, 5.5, 2.4),
        4: (7, 3, 7, 3.2),
    }[d]
    screw = cylinder(d, (0, 0, -length), Z, length).fuse(
        cylinder(head, (0, 0, 0), Z, d)
    )
    socket = hexagon(key, d)
    socket.translate(Z * (d * 0.5))
    # Small-series PA DIN 433 at the PCB, standard DIN 125 A on PETG.
    outer, bore, washer = {2: (4.5, 2.2, 0.3), 3: (7, 3.2, 0.5), 4: (9, 4.3, 0.8)}[d]
    ring = cylinder(outer, (0, 0, -washer), Z, washer)
    parts = [screw.cut(socket), ring.cut(cylinder(bore, (0, 0, -washer), Z, washer))]
    if stack:
        grip = stack + washer - (M2_POCKET if d == 2 else M3_POCKET)[1]
        assert length - grip - height >= {2: 0.8, 3: 1.0}[d]
        nut = hexagon(across, height).cut(cylinder(d + 0.2, (0, 0, 0), Z, height))
        if rotate_nut:
            nut.rotate(V(), Z, 30)
        nut.translate(-Z * (grip + height))
        parts.append(nut)
    group = Part.makeCompound(parts)
    group.Placement = App.Placement(V(*seat) + axis * washer, App.Rotation(Z, axis))
    return group


def fasteners():
    return {
        "RailFixings": [joint(4, 12, 0, (x, y, 6), Z) for x, y in CHEST],
        "CarrierFixings": [joint(3, 14, 12, (38, y, z), X) for y, z in NECK],
        "BoardFixings": [joint(2, 25, PCB - 32, (PCB, y, z), X) for y, z in CORNERS],
        "VisorFixings": [joint(3, 35, 32, (64, y, z), X) for y, z in VISOR],
        "CheekFixings": [
            joint(3, 14, 12, (x, 81 * s, z), Y * s) for s in SIDES for x, z in CHEEK
        ],
        "CrownFixings": [
            joint(3, 14, 12, (x, 81 * s, z), Y * s, rotate_nut=True)
            for s in SIDES
            for x, z in CROWN
        ],
    }


def route():
    """An example 4.5 mm jacket with 20 mm centreline bends between mouldings."""
    corners = [
        V(32, -65, USB_Z),
        V(-39, -65, USB_Z),
        V(-39, 65, USB_Z),
        V(-39, 65, PI_PORT.z),
        V(-39, 116, PI_PORT.z),
        V(PI_PORT.x, 116, PI_PORT.z),
        V(PI_PORT.x, 94.6, PI_PORT.z),
    ]
    edges = []
    tail = corners[0]
    for a, b, c in zip(corners, corners[1:], corners[2:]):
        u, v = (a - b).normalize(), (c - b).normalize()
        assert abs(u.dot(v)) < 1e-8
        start, end = b + u * 20, b + v * 20
        mid = b + (u + v) * (20 - 20 / sqrt(2))
        edges.extend([Part.makeLine(tail, start), Part.Arc(start, mid, end).toShape()])
        tail = end
    edges.append(Part.makeLine(tail, corners[-1]))
    return Part.Wire(edges)


def harness():
    # A rear-facing USB-C elbow and a straight USB-A plug below the shoulder.
    plug = rounded(
        box(USB_X - 3.75, USB_X + 3.75, -69.5, -51.643, USB_Z - 5.5, USB_Z + 5.5),
        1.8,
        Y,
    )
    strain = rounded(box(32, USB_X, -69.5, -60.5, USB_Z - 4.5, USB_Z + 4.5), 2, X)
    host = rounded(
        box(
            PI_PORT.x - 8.5,
            PI_PORT.x + 8.5,
            PI_PORT.y,
            94.6,
            PI_PORT.z - 4.5,
            PI_PORT.z + 4.5,
        ),
        1,
        Y,
    )
    path = route()
    profile = Part.Wire([Part.makeCircle(2.25, path.Vertexes[0].Point, X)])
    return {
        "CameraPlug": plug.fuse(strain).removeSplitter(),
        "USBLead": path.makePipeShell([profile], True, False),
        "PiPlug": host,
    }
