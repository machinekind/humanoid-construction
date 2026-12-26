"""Czesio rail frame, mm. X forward, Y left, Z up. Dimensions are before slicing."""

from math import sqrt

import FreeCAD as App
import Part

V, R, Pose = App.Vector, App.Rotation, App.Placement
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
SIDES = (-1, 1)
# Clearance, washer OD, washer thickness, head OD, key, nut AF and height.
HARDWARE = {
    2: (2.5, 4.5, 0.3, 3.8, 1.5, 4, 1.6),
    2.5: (3.1, 5, 0.5, 4.5, 2, 5, 2),
    3: (3.6, 7, 0.5, 5.5, 2.5, 5.5, 2.4),
    4: (4.6, 9, 0.8, 7, 3, 7, 3.2),
}


def moved(shape, placement):
    result = shape.copy()
    result.Placement = placement * result.Placement
    return result


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def wire(points):
    vertices = [V(*p) for p in points]
    return Part.makePolygon(vertices + vertices[:1])


def section(points, normal, start, end):
    u, v = [axis for axis in (X, Y, Z) if axis != normal]
    loop = wire([tuple(normal * start + u * a + v * b) for a, b in points])
    return Part.Face(loop).extrude(normal * (end - start))


def cylinder(diameter, start, axis, length):
    return Part.makeCylinder(diameter / 2, length, V(*start), axis)


def rounded(solid, radius, axis):
    edges = [
        e for e in solid.Edges if abs(e.tangentAt(e.FirstParameter).dot(axis)) > 0.999
    ]
    return solid.makeFillet(radius, edges)


def bore(shape, point, axis, diameter, length):
    return shape.cut(cylinder(HARDWARE[diameter][0], point, axis, length))


def polygon(point, axis, up, profile, length):
    side = axis.cross(up)
    loop = wire([tuple(point + side * u + up * v) for u, v in profile])
    return Part.Face(loop).extrude(axis * length)


def hexagon(point, axis, up, width, length, roof=False):
    a = width / 2
    h = a / sqrt(3)
    top = [(0.8, h + a - 0.8), (-0.8, h + a - 0.8)] if roof else [(0, 2 * h)]
    return polygon(
        point, axis, up, [(0, -2 * h), (a, -h), (a, h), *top, (-a, h), (-a, -h)], length
    )


def socket(
    shape, d, mouth, axis, up, depth, length, *, bridged=False, transverse=False
):
    """Hex pocket and clearance hole. Axis points from the nut to the screw head."""
    diameter, *_, flats, _height = HARDWARE[d]
    width = flats + (0.3 if d == 2 else 0.4)
    start = mouth - axis
    seat = hexagon(start, axis, up, width, depth + 1, transverse)
    r = diameter / 2
    if bridged:
        # Two 0.20 mm ledges over a bed-facing pocket, as on the fixed IoT carrier.
        def strip(h, end):
            return polygon(
                start, axis, up, [(-r, -h), (r, -h), (r, h), (-r, h)], end + 1
            )

        seat = seat.fuse(seat.translated(axis * 0.2).common(strip(width, depth + 0.2)))
        seat = seat.fuse(strip(r, depth + 0.4))
    if transverse:
        r /= sqrt(2)
        roof = [(-r, r), (r, r), (0.4, 2 * r - 0.4), (-0.4, 2 * r - 0.4)]
        seat = seat.fuse(polygon(start, axis, up, roof, length + 2))
    return bore(shape.cut(seat), start, axis, d, length + 2)


def ring(od, inner, point, axis, length):
    return cylinder(od, point, axis, length).cut(cylinder(inner, point, axis, length))


def joint(d, length, seat, axis, grip=None, up=Z, spacer=None, backing=None):
    """Seat is the washer contact plane. Grip ends at the near face of the nut."""
    _, od, t, head, key, af, h = HARDWARE[d]
    if abs(axis.dot(up)) > 0.99:
        up = X
    bearing = seat + axis * t
    screw = cylinder(d, bearing - axis * length, axis, length)
    screw = screw.fuse(cylinder(head, bearing, axis, d))
    screw = screw.cut(hexagon(bearing + axis * (d / 2), axis, up, key, d))
    parts = [screw, ring(od, d + 0.2, seat, axis, t)]
    if backing:
        diameter, thickness = backing
        parts.append(ring(diameter, d + 0.2, seat - axis * grip, -axis, thickness))
        grip += thickness
    if grip is not None:
        assert length - grip - t - h >= 0.75
        tip = seat - axis * (grip + h)
        nut = hexagon(tip, axis, up, af, h)
        parts.append(nut.cut(cylinder(d + 0.2, tip, axis, h)))
    if spacer:
        gap, height, outside = spacer
        parts.append(ring(outside, d + 0.2, seat - axis * gap, -axis, height))
    return Part.makeCompound(parts)
