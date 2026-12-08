"""Equivalent FreeCAD joints for the repeated mounting constraints in the full robot."""

from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import combinations

import UtilsAssembly

from freecad_assemblies import Z


@dataclass(eq=False)
class Mate:
    joint: object
    kind: str
    roots: tuple
    frames: tuple

    @property
    def direction(self):
        return self.frames[0].Rotation.multVec(Z)

    @property
    def point(self):
        return self.frames[0].Base


def describe(joint):
    refs = (joint.Reference1, joint.Reference2)
    kind = joint.JointType
    if kind == "Distance":
        elements = [r[1][0].split(".")[-1] for r in refs]
        if any(e.startswith("Vertex") for e in elements):
            kind = "Point in plane"
        elif any(e.startswith("Edge") for e in elements):
            kind = "Line in plane"
        else:
            kind = "Plane"
    frames = tuple(UtilsAssembly.getJcsGlobalPlc(getattr(joint, f"Placement{i}"), r)
                   for i, r in enumerate(refs, 1))
    return Mate(joint, kind, tuple(r[0] for r in refs), frames)


def mounting_mates(joints):
    """Dimensioned gaps, tangencies, point-on-bore mates and live mirrors stay independent."""
    for joint in joints:
        if not hasattr(joint, "JointType") or not joint.Label2:
            continue
        mate = describe(joint)
        if mate.kind != "Point in plane" and not (joint.JointType == "Distance" and joint.Distance.Value):
            yield mate


def parallel(a, b):
    return a.cross(b).Length < 1e-6


def transverse(a, b):
    return abs(a.dot(b)) < 1e-6


@dataclass(eq=False)
class Connection:
    kind: str
    anchor: Mate
    seat: object
    key: object
    key_mode: str
    reason: str

    @property
    def witnesses(self):
        return list(dict.fromkeys(m for m in (self.anchor, self.seat, self.key) if m is not None))


def classify(mates):
    """Construct a frame from physical axes and planes, on the saved assembly branch."""
    planes = [m for m in mates if m.kind == "Plane"]
    axes = [m for m in mates if m.kind == "Cylindrical"]
    if not axes:
        for first, second, third in combinations(planes, 3):
            if abs(first.direction.cross(second.direction).dot(third.direction)) > 1e-3:
                return Connection("Fixed", first, second, third, "Corner",
                                  "Three independent seating planes locate the corner and orient both parts.")
        if len(planes) == len(mates):
            for first, second in combinations(planes, 2):
                travel = first.direction.cross(second.direction)
                if travel.Length < 1e-3:
                    continue
                travel.normalize()
                if all(transverse(travel, m.direction) for m in planes):
                    return Connection("Slider", first, second, None, "Plane pair",
                                      "Two nonparallel seating planes allow travel along their intersection.")
        return None

    axis = axes[0]
    z = axis.direction
    for other in axes[1:]:
        if z.cross(other.direction).Length > 1e-3:
            return Connection("Fixed", axis, other, other, "Crossing axes",
                              "Two nonparallel bore axes fix the orientation and the position along each bore.")

    # A plane normal to the bore removes sliding while allowing every angle
    # of rotation. The same holds for a line seated in such a plane.
    seat = next((m for m in mates if m.kind in ("Plane", "Line in plane") and parallel(z, m.direction)), None)
    key, mode, reason = None, "", ""
    for other in axes[1:]:
        if parallel(z, other.direction) and (other.point-axis.point).cross(z).Length > 0.01:
            key, mode, reason = other, "Offset bore", "Two distinct parallel bores prevent rotation."
            break
    if key is None:
        for other in mates:
            if other.kind in ("Parallel", "Plane") and z.cross(other.direction).Length > 1e-3:
                key, mode, reason = other, "Direction", "The transverse mounting direction sets the angle about the bore."
                break
            if (other.kind == "Perpendicular" and all(transverse(z, f.Rotation.multVec(Z)) for f in other.frames)
                    and transverse(other.direction, other.frames[1].Rotation.multVec(Z))):
                key, mode, reason = other, "Right angle", "The right angle between transverse directions prevents rotation."
                break
    if key and seat:
        return Connection("Fixed", axis, seat, key, mode, reason + " The seating plane stops axial travel.")
    if seat is None:
        if key and all(transverse(z, m.direction) for m in mates if m.kind in ("Plane", "Line in plane")):
            return Connection("Slider", axis, None, key, mode, reason + " Travel along the bore is free.")
        return None
    # Only replace the entire group by a hinge if a finite rotation about
    # this bore leaves each of its additional selections satisfied.
    for other in mates:
        if other.kind == "Cylindrical":
            if not parallel(z, other.direction) or (other.point-axis.point).cross(z).Length > 1e-5:
                return None
        elif other.kind not in ("Plane", "Line in plane", "Parallel") or not parallel(z, other.direction):
            return None
    return Connection("Revolute", axis, seat, None, "",
                      "The common bore axis and its perpendicular seating plane leave rotation about the bore free.")


class RigidGroups:
    """The unique chain of proven fixed joints also gives their relative frame transforms."""

    def __init__(self):
        self.parents = {}
        self.edges = defaultdict(list)

    def root(self, body):
        while body in self.parents:
            body = self.parents[body]
        return body

    def add(self, connection):
        a, b = connection.anchor.roots
        self.parents[self.root(a)] = self.root(b)
        self.edges[a].append((b, connection, 1))
        self.edges[b].append((a, connection, 2))

    def path(self, start, end):
        if start == end:
            return []
        seen = {start}
        todo = deque([(start, [])])
        while todo:
            node, path = todo.popleft()
            for other, joint, side in self.edges[node]:
                if other in seen:
                    continue
                steps = [*path, (joint, side)]
                if other == end:
                    return steps
                seen.add(other)
                todo.append((other, steps))
        raise ValueError(f"No fixed connection between {start.Label} and {end.Label}")


def connection_plan(mates):
    groups = RigidGroups()
    fixed = []
    while True:
        pairs = defaultdict(list)
        for mate in mates:
            a, b = map(groups.root, mate.roots)
            if a != b:
                pairs[frozenset((a, b))].append(mate)
        guides = []
        for pair in pairs.values():
            if len(pair) < 2:
                continue
            joint = classify(pair)
            if joint and joint.kind == "Fixed":
                fixed.append(joint)
                groups.add(joint)
                break  # Other pairs now see the two groups as one rigid body.
            if joint:
                guides.append((joint, pair))
        else:
            break
    mapping = {}
    for mate in mates:
        a, b = mate.roots
        if groups.root(a) == groups.root(b):
            mapping[mate] = [c for c, _ in groups.path(a, b)]
    for guide, pair in guides:
        a, b = guide.anchor.roots
        for mate in pair:
            x, y = mate.roots
            if groups.root(a) != groups.root(x):
                x, y = y, x
            mapping[mate] = [*(c for c, _ in groups.path(x, a)), guide, *(c for c, _ in groups.path(b, y))]
    return fixed + [c for c, _ in guides], mapping
