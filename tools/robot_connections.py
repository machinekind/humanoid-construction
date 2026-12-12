"""Equivalent FreeCAD joints for the repeated mounting constraints in the full robot."""

from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import combinations

import FreeCAD as App
import JointObject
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
    # Native connectors include the outer assembly rotation. Occurrences,
    # mirror planes and the source mate operands all use assembly coordinates.
    local = joint.Document.Assembly.Placement.inverse()
    frames = tuple(local * UtilsAssembly.getJcsGlobalPlc(getattr(joint, f"Placement{i}"), r)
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


UNIT_Z = "create(<<vector>>; 0; 0; 1)"
ZERO = "create(<<vector>>; 0; 0; 0)"


def frame_expression(connection, frames, key_sign):
    """Intersect the selected geometry in the component's own coordinate system."""
    p, rotation = frames[connection.anchor]
    z = f"({rotation} * {UNIT_Z})"
    if connection.seat:
        q, seat_rotation = frames[connection.seat]
        n = f"({seat_rotation} * {UNIT_Z})"
    if connection.key:
        key_point, key_rotation = frames[connection.key]
        k = f"({key_rotation} * {UNIT_Z})"
    if connection.key_mode == "Corner":
        # Intersection of three planes, measured from a point on the first plane.
        height1 = f"vdot({n}; {q} - {p})"
        height2 = f"vdot({k}; {key_point} - {p})"
        origin = (f"{p} + (vcross({k}; {z}) * {height1} + vcross({z}; {n}) * {height2})"
                  f" / vdot({z}; vcross({n}; {k}))")
        azimuth = n
    elif connection.key_mode == "Plane pair":
        along_plane = f"vcross({z}; vcross({n}; {z}))"
        origin = f"{p} + {along_plane} * (vdot({n}; {q} - {p}) / vdot({n}; {along_plane}))"
        azimuth, z = z, f"vcross({z}; {n})"
    elif connection.key_mode == "Crossing axes":
        # The point on the first bore closest to the second bore.
        normal = f"vcross({k}; vcross({z}; {k}))"
        origin = f"{p} + {z} * (vdot({normal}; {key_point} - {p}) / vdot({normal}; {z}))"
        azimuth = k
    else:
        origin = f"{p} + {z} * vdot({z}; {q} - {p})" if connection.seat else p
        if connection.kind == "Revolute":
            return f"create(<<placement>>; {origin}; {rotation})"
        azimuth = f"({key_point} - {p})" if connection.key_mode == "Offset bore" else k
        if key_sign:
            azimuth = f"(vcross({z}; {k}) * {key_sign})"
    rotation = f"create(<<rotation>>; {azimuth}; {ZERO}; {z}; <<ZXY>>)"
    return f"create(<<placement>>; {origin}; {rotation})"


def source_frame(mate, side, start, groups, drivers, nodes):
    """Express a source marker relative to the moving body, independently of its current pose."""
    end = mate.roots[side-1]
    terms, rotations = [], []
    for connection, direction in groups.path(start, end):
        joint = drivers[connection].Name
        terms.extend((f"{joint}.Placement{direction}", f"minvert({joint}.Placement{3-direction})"))
        rotations.extend((f"{joint}.Placement{direction}.Rotation", f"minvert({joint}.Placement{3-direction}.Rotation)"))
    ref = getattr(mate.joint, f"Reference{side}")
    path = ref[1][0].rpartition(".")[0]
    for child in ref[0].getSubObjectList(path + "." if path else "")[1:]:
        if child not in nodes:
            nodes.append(child)
        terms.append(f"MountObjects[{nodes.index(child)}].Placement")
        rotations.append(terms[-1] + ".Rotation")
    marker = f"{mate.joint.Name}.Placement{side}"
    point = marker + ".Base"
    if side == 1 and mate.kind in ("Plane", "Line in plane"):
        # A later edit to a seating distance moves its effective plane along
        # the first marker's normal, just as a native distance joint does.
        # FreeCAD serializes adjacent products without grouping. Keep the
        # translation explicit so reopening the file cannot scale the origin.
        point = f"({marker}.Base + {marker}.Rotation * {UNIT_Z} * {mate.joint.Name}.Distance / 1 mm)"
    return ("(" + " * ".join([*terms, point]) + ")",
            "(" + " * ".join([*rotations, marker+".Rotation"]) + ")")


def make_connection(group, connection, groups, drivers):
    anchor = connection.anchor
    joint = group.newObject("App::FeaturePython", connection.kind + "Mount")
    JointObject.Joint(joint, JointObject.JointTypes.index(connection.kind))
    joint.Label = f"{connection.kind} · {anchor.roots[0].Label} / {anchor.roots[1].Label}"
    joint.addProperty("App::PropertyString", "Construction", "Mount")
    joint.Construction = connection.reason
    joint.addProperty("App::PropertyLinkList", "SourceMates", "Mount", "Source features that define this joint")
    joint.SourceMates = [m.joint for m in connection.witnesses]
    joint.Detach1 = joint.Detach2 = True
    joint.Reference1, joint.Reference2 = [(root, ["", ""]) for root in anchor.roots]
    nodes, bindings = [], {}
    for side, root in enumerate(anchor.roots, 1):
        frames = {}
        key_sign = 0
        for mate in connection.witnesses:
            source_side = 1 if groups.root(mate.roots[0]) == groups.root(root) else 2
            frames[mate] = source_frame(mate, source_side, root, groups, drivers, nodes)
            if connection.key_mode == "Right angle" and mate is connection.key and side == 2:
                first = mate.frames[2-source_side].Rotation.multVec(Z)
                second = mate.frames[source_side-1].Rotation.multVec(Z)
                key_sign = 1 if anchor.direction.cross(second).dot(first) > 0 else -1
        bindings["Placement"+str(side)] = frame_expression(connection, frames, key_sign)
    if nodes:
        joint.addProperty("App::PropertyXLinkList", "MountObjects", "Mount frames",
                          "Components and datums on the paths to the source faces")
        joint.MountObjects = nodes
    for name, expr in bindings.items():
        joint.setExpression(name, expr)
    if App.GuiUp:
        JointObject.ViewProviderJoint(joint.ViewObject)
    joint.Visibility = False
    return joint


def make_mounts(group):
    originals = list(group.Group)
    plan, mapping = connection_plan(list(mounting_mates(originals)))
    drivers, groups = {}, RigidGroups()
    for connection in plan:
        drivers[connection] = make_connection(group, connection, groups, drivers)
        if connection.kind == "Fixed":
            groups.add(connection)
    for mate, chain in mapping.items():
        joint = mate.joint
        # The reverse links are for navigation only. The driver already depends
        # on the source markers, so these must not create a recompute cycle.
        joint.addProperty("App::PropertyLinkListHidden", "SolverJoints", "Mount",
                          "Native joints that enforce this source mate")
        joint.SolverJoints = [drivers[c] for c in chain]
        joint.addProperty("App::PropertyString", "SuppressionReason", "Mount")
        joint.SuppressionReason = (chain[0].reason if len(chain) == 1 else
                                   "Enforced through the listed mounting joints between the two occurrences.")
        joint.Suppressed = True
    # Keep each driver next to the source joint from which its anchor was selected.
    by_anchor = {c.anchor.joint: j for c, j in drivers.items()}
    group.Group = [obj for old in originals for obj in ([by_anchor[old], old] if old in by_anchor else [old])]
    group.Document.recompute()
    return drivers
