"""Neck-side harness envelopes. All endpoints are expressed at the torso rails."""

import sys

import numpy as np

import cassette
import kinematics as g
from hardware import SIDES

# isort: split
from model import Part, V, X, Y, Z, box, moved, placement

sys.path.insert(0, str(g.HERE.parent / "r5"))
import harness

CAMERA_GUIDE = tuple(cassette.CAMERA_GUIDE)
CAMERA_TANGENT = np.array(cassette.CAMERA_TANGENT)
MOTOR_GUIDE = tuple(cassette.MOTOR_GUIDE)
MOTOR_TANGENT = np.array(cassette.MOTOR_TANGENT)
MOTOR_EXIT = np.array([0, 21.5, -14])
RADII = {"Camera": 3.5, "Yaw": 2.4, "Left": 2.5, "Right": 2.5}


def fair(seed, length, start, end, count=48, steps=140):
    """Smooth the camera loop with equal-length segments and clamped tangents.

    Relax the direction differences. Project back onto unit spheres and correct
    the integrated tangent so both anchors stay fixed. This is a geometric
    regulariser, without a jacket material model or external forces.
    """
    ds = length / count
    arc = np.linalg.norm(np.diff(seed, axis=1), axis=-1).cumsum(axis=1)
    grid = np.column_stack((np.zeros(len(seed)), arc))
    u = np.linspace(0, length, count + 1)
    line = np.array(
        [
            [np.interp(u, s, x) for x in path.T]
            for s, path in zip(grid, seed, strict=True)
        ]
    ).transpose(0, 2, 1)
    t = np.diff(line, axis=1) / ds
    t[:, 0], t[:, -1] = start, end
    target = (seed[:, -1] - seed[:, 0]) / ds
    mid = t[:, 1:-1]
    for i in range(steps + 6):
        if i < steps:
            mid[:] += 0.46 * (t[:, 2:] + t[:, :-2] - 2 * mid)
        mid[:] /= np.linalg.norm(mid, axis=-1, keepdims=True)
        residual = target - t.sum(1)
        jac = (count - 2) * np.eye(3) - mid.transpose(0, 2, 1) @ mid
        mid[:] += np.linalg.solve(jac, residual[..., None]).transpose(0, 2, 1)
    assert np.max(abs(np.linalg.norm(t, axis=2) - 1)) < 1e-6
    radius = ds / np.linalg.norm(np.diff(t, axis=1), axis=-1).max(1)
    points = np.concatenate([seed[:, :1], seed[:, :1] + ds * t.cumsum(axis=1)], 1)
    np.testing.assert_allclose(points[:, -1], seed[:, -1], atol=1e-5)
    return points, radius


def routes(course):
    frames = g.frames(*course.T)
    cam = frames["Camera"][0]
    direction = -cam[:, :, 0]
    start = g.PIVOT + cam @ g.PORT + harness.BOOT * direction
    seed, _, _ = harness.paths(
        270, CAMERA_GUIDE, CAMERA_TANGENT, start=start, direction=direction
    )
    line, radius = fair(seed, 270, direction, CAMERA_TANGENT)
    tilt = frames["Tilt"][0]
    motor, bend, _ = harness.paths(
        140,
        MOTOR_GUIDE,
        MOTOR_TANGENT,
        1.69,
        start=g.PIVOT + tilt @ MOTOR_EXIT,
        direction=tilt @ np.array([-np.sin(0.53), 0, -np.cos(0.53)]),
    )
    # The motor tail enters the left through-joint below the free span.
    line = np.concatenate(
        (line, line[:, -1:] + np.arange(6, 31, 6)[None, :, None] * CAMERA_TANGENT),
        axis=1,
    )
    motor = np.concatenate((motor[:, ::4], motor[:, -1:] + 11 * MOTOR_TANGENT), axis=1)
    paths = {"Camera": line, "Yaw": motor}
    angle = np.linspace(0, np.pi / 2, 17)
    for side, sign in SIDES:
        turn = np.column_stack(
            (
                5 - 16 * np.sin(angle),
                np.full_like(angle, 11.5 * sign),
                -42 + 16 * np.cos(angle),
            )
        )
        points = np.vstack([turn, [-11, 11.5 * sign, -63.5]])
        paths[side] = np.broadcast_to(points, (len(course), *points.shape))
    return paths, {"Camera": radius, "Yaw": bend}


# One pass-through harness with two short motor drops. The three J3507s
# each have a single power/CAN port. Neither the host CAN channel nor a
# connector upstream of the head boundary has been assigned by the project.
CHAIN = ("Feed", "RightTap", "Jumper", "LeftTap", "YawLead", "YawPlug")
DROPS = (("RightTap", "RightLead", "RightPlug"), ("LeftTap", "LeftLead", "LeftPlug"))


def trunk():
    # Allow for two insulated in-line joints. Only the motor drops enter
    # the fixed motor sockets. The onward conductors stay in the loom.
    return {
        "Feed": Part.makeCylinder(2.5, 7.5, V(-11, -11.5, -81), Z),
        "RightTap": box(-16, -6, -16.5, -6.5, -73.5, -63.5),
        "Jumper": Part.makeCylinder(2.5, 12.5, V(-11, -6.5, -68.5), Y),
        "LeftTap": box(-22, -6, 6, 17, -73.5, -63.5),
    }


def boots():
    # Allow 1 mm at the M12 mating face and 0.1 mm at each case relief.
    return {
        "Camera": (
            "Camera",
            Part.makeCylinder(8, harness.BOOT - 1, V(*g.PORT) - X, -X),
        ),
        "Yaw": ("Tilt", box(-6, 6, 19.4, 23.9, -14, -5)),
        **{
            side: ("Base", box(5, 12.6, *sorted([sign * 8.6, sign * 14.15]), -32, -20))
            for side, sign in SIDES
        },
    }


def motor_drop(side):
    # A true quarter circle and a straight tail keep the socket and
    # junction faces square. A spline over the long last chord overshoots.
    y = dict(SIDES)[side] * 11.5
    start, end = V(5, y, -26), V(-11, y, -42)
    a = 16 / np.sqrt(2)
    elbow = Part.Arc(start, V(5 - a, y, -42 + a), end).toShape()
    spine = Part.Wire([elbow, Part.makeLine(end, V(-11, y, -63.5))])
    ring = Part.Wire([Part.makeCircle(RADII[side], start, -X)])
    return spine.makePipeShell([ring], True, False)


def pipe(points, radius):
    curve = Part.BSplineCurve()
    curve.interpolate([V(*p) for p in points])
    wire = Part.Wire([curve.toShape()])
    ring = Part.Wire(
        [Part.makeCircle(radius, V(*points[0]), curve.tangent(curve.FirstParameter)[0])]
    )
    part = wire.makePipeShell([ring], True, False)
    assert part.isValid() and len(part.Solids) == 1
    return part


def neutral():
    paths, _ = routes(np.zeros((1, 3)))
    loc = {k: placement(v) for k, v in g.frames(0, 0, 0).items()}
    return {
        **cassette.plugs(),
        **trunk(),
        **{k + "Plug": moved(s, loc[grp]) for k, (grp, s) in boots().items()},
        **{k + "Lead": pipe(paths[k][0], RADII[k]) for k in ("Camera", "Yaw")},
        **{side + "Lead": motor_drop(side) for side, _ in SIDES},
    }
