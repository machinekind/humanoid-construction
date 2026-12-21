"""Independently removable controller brackets on the R7 Humanoid rail and wall taps."""

from itertools import product

from mechanics import (
    Pose,
    R,
    V,
    X,
    Y,
    Z,
    bore,
    box,
    cylinder,
    joint,
    moved,
    rounded,
    socket,
)

# A second M4 washer under each rear lug lifts the print off the QR films.
SHIM = 0.8
RBE = Pose(V(-46.5, 3.35, 3), R(Y, Z, X, "ZXY"))
ROBOT_PI = Pose(V(-76.5 - SHIM, 11.3, -135), R(-Y, Z, -X, "ZXY"))
RBE_HOLES = tuple(
    RBE.multVec(V(u, v, 0)) for u, v in product((-43.542, 43.542), (-24.604, 24.604))
)
PI_HOLES = tuple(product((-29, 29), (-24.5, 24.5)))
REAR = tuple(V(-65.5, y, -77.28586078185) for y in (-12, 57))
RAIL = tuple(V(-62.5, y, 0) for y in (-10, 10))


def rbe_frame():
    # Print the flat board side down. Separate nylon spacers clear the solder side.
    frame = rounded(box(-53.5, -49.5, -52, 54, -38, 37), 4, X)
    for y in (-29, 0, 29):
        frame = frame.cut(rounded(box(-55, -48, y - 9, y + 9, -30, -7), 3, X))
        frame = frame.cut(rounded(box(-55, -48, y - 9, y + 9, 12, 30), 3, X))
    for p in RBE_HOLES:
        frame = bore(frame, p - X * 9, X, 3, 8)
    ear = box(-68, -53, -16, 16, 0, 6)
    for p in RAIL:
        ear = bore(ear, p - Z, Z, 4, 8)
    return frame.fuse(ear).removeSplitter()


def pi_frame():
    frame = rounded(box(-70.5, -65.5, -46, 47, -179, -94), 6, X)
    for y in (-29, 0, 29):
        frame = frame.cut(rounded(box(-72, -64, y - 9, y + 9, -152, -118), 4, X))
    for p, (a, b) in zip(REAR, [(-18, -6), (36, 63)], strict=True):
        ear = rounded(box(-70.5, -65.5, a, b, -110, p.z + 6), 4, X)
        frame = frame.fuse(bore(ear, p + X, -X, 4, 7))
    frame.translate(-SHIM * X)
    for u, v in PI_HOLES:
        p = ROBOT_PI.multVec(V(u, v, 0))
        frame = frame.fuse(cylinder(7.5, p, X, 6.5))
        frame = socket(frame, 2.5, p + X * 11, -X, Y, 4.2, 11, bridged=True)
    return frame.removeSplitter()


def brackets():
    return {"RbeFrame": rbe_frame(), "RobotPiFrame": pi_frame()}


def fasteners():
    return {
        "RbeRail": [joint(4, 12, p + 6 * Z, Z) for p in RAIL],
        "RbeMount": [
            joint(3, 14, p + 2.630074 * X, X, 9.630074, spacer=(2.630074, 3, 7))
            for p in RBE_HOLES
        ],
        "RobotPiWall": [
            joint(4, 12, p - (5 + SHIM) * X, -X, spacer=(5, SHIM, 9)) for p in REAR
        ],
        "RobotPiMount": [
            joint(2.5, 12, ROBOT_PI.multVec(V(u, v, 1.6)), -X, 8.4, Y)
            for u, v in PI_HOLES
        ],
    }


def plugs():
    return {
        "RobotPower": moved(box(-27.3, -15.3, -49.6, -29.6, 0.1, 7.1), ROBOT_PI),
        "RobotEthernet": moved(box(55.6, 90.6, -25.3, -10.3, 3.1, 16.1), ROBOT_PI),
    }
