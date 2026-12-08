"""Verify the equivalent mounts and all original mate equations in an open robot."""

import math

from freecad_assemblies import P, R, V, Z, require
from robot_connections import connection_plan, describe, mounting_mates


def check_connections(group):
    plan, mapping = connection_plan(list(mounting_mates(group.Group)))
    actual = {tuple(j.SourceMates): j for j in group.Group if "SourceMates" in j.PropertiesList}
    require(len(actual) == len(plan), "Mount joint count differs")
    drivers = {}
    for connection in plan:
        witnesses = tuple(m.joint for m in connection.witnesses)
        joint = actual[witnesses]
        drivers[connection] = joint
        require(not joint.Suppressed and joint.JointType == connection.kind and joint.Construction == connection.reason
                and (joint.Reference1[0], joint.Reference2[0]) == connection.anchor.roots,
                f"{joint.Label}: mounting features, joint type or construction differs")
        require({name for name, _ in joint.ExpressionEngine} >= {"Placement1", "Placement2"},
                f"{joint.Label}: mount connector is missing its expression")
    expected = {m.joint: [drivers[c] for c in chain] for m, chain in mapping.items()}
    for joint in group.Group:
        if hasattr(joint, "JointType") and joint.Label2:
            require(joint.Suppressed == (joint in expected), f"{joint.Label}: wrong suppression state")
            if joint.Suppressed:
                require(joint.SolverJoints == expected[joint] and joint.SuppressionReason,
                        f"{joint.Label}: missing or incorrect solver connections")


def check_residuals(group):
    """Measure all the markers again after the native solver and the pattern expressions have run."""
    for joint in group.Group:
        if not hasattr(joint, "JointType"):
            continue
        mate = describe(joint)
        first, second = mate.frames
        z, other = (f.Rotation.multVec(Z) for f in mate.frames)
        delta = second.Base-first.Base
        kind = mate.kind
        angle, distance = 0.0, 0.0
        if kind in ("Cylindrical", "Revolute", "Plane", "Parallel"):
            angle = z.cross(other).Length
        elif kind in ("Fixed", "Slider"):
            angle = math.remainder((first.Rotation.inverted()*second.Rotation).Angle, 2*math.pi)
        elif kind in ("Line in plane", "Perpendicular"):
            angle = z.dot(other)
        if kind in ("Fixed", "Revolute"):
            distance = delta.Length
        elif kind in ("Cylindrical", "Slider"):
            distance = delta.cross(z).Length
        elif kind in ("Plane", "Point in plane", "Line in plane"):
            distance = delta.dot(z)-joint.Distance.Value
        require(abs(distance) < 1e-5 and abs(angle) < 1e-6,
                f"{joint.Label}: mate residual {distance:.8g} mm, angular residual {angle:.8g}")


def recompute_patterns(doc, placements_before_solve):
    # FreeCAD 1.1.4 clears the touched flag on occurrences moved by the solver.
    # Mark those occurrences for recompute so their copies see the solved poses.
    for obj, before in placements_before_solve.items():
        if not before.isSame(obj.Placement, 1e-7):
            obj.touch()
    doc.recompute()
    for obj in doc.Assembly.Group:
        if "SourceOccurrence" in obj.PropertiesList:
            for name, expression in obj.ExpressionEngine:
                if name in ("Placement", "LinkPlacement"):
                    require(obj.Placement.isSame(obj.evalExpression(expression), 1e-5),
                            f"{obj.Label}: pattern still shows the pose before solving")


def check_motion_space(group):
    """Compare the source and active tangent spaces as a cross-check on the geometric constructions."""
    import numpy as np

    grounds = {j.ObjectToGround for j in group.Group if hasattr(j, "ObjectToGround")}
    joints = [describe(j) for j in group.Group if hasattr(j, "JointType")]
    free = sorted({body for m in joints for body in m.roots} - grounds, key=lambda o: o.Name)
    columns = {body: 6*i for i, body in enumerate(free)}
    original, active = [], []
    for mate in joints:
        first, second = mate.frames
        x, y, z = (np.array(tuple(first.Rotation.multVec(v))) for v in (V(1, 0, 0), V(0, 1, 0), Z))
        other = np.array(tuple(second.Rotation.multVec(Z)))
        # Scale the translational lever arms in units of 100 mm.
        p = np.array(tuple(second.Base)) / 100
        space = (x, y, z)
        angular, linear = {
            "Fixed": (space, space), "Revolute": ((x, y), space), "Slider": (space, (x, y)),
            "Cylindrical": ((x, y), (x, y)), "Plane": ((x, y), (z,)), "Parallel": ((x, y), ()),
            "Perpendicular": ((np.cross(z, other),), ()), "Line in plane": ((np.cross(z, other),), (z,)),
            "Point in plane": ((), (z,)),
        }[mate.kind]
        rows = [np.r_[np.zeros(3), n] for n in angular]
        rows.extend(np.r_[n, np.cross(p, n)] for n in linear)
        for row in rows:
            equation = np.zeros(6*len(free))
            for root, sign in zip(mate.roots, (-1, 1)):
                if root in columns:
                    c = columns[root]
                    equation[c:c+6] = sign*row
            if "SourceMates" not in mate.joint.PropertiesList:
                original.append(equation)
            if not mate.joint.Suppressed:
                active.append(equation)

    def rank(rows):
        singular = np.linalg.svd(rows, compute_uv=False)
        # With the archived SolidWorks precision there is a gap between
        # residuals below 1e-7 and independent equations above 1e-5.
        require(not np.any((singular >= 1e-7) & (singular <= 1e-5)), "Ambiguous numerical rank of robot mates")
        return int(np.count_nonzero(singular > 1e-6))

    source_rank = rank(original)
    require(rank(active) == source_rank and rank([*original, *active]) == source_rank,
            "Native joints and source mates allow different instantaneous motions")
    print(f"Compared {len(original)} original and {len(active)} reduced solver equations "
          f"including mirror connections, rank {source_rank} ({6*len(free)-source_rank} free motions)", flush=True)


def check_edited_robot(assembly, source):
    """Exercise the board slide and a patterned fastener in the complete mechanism."""
    doc = assembly.Document
    seat, gap = doc.Coincident87, doc.Distance1
    hinge, = seat.SolverJoints
    base, bolt = hinge.Reference1[0], hinge.Reference2[0]
    original = bolt.Placement
    relative = base.Placement.inverse() * original
    axis = describe(hinge).frames[0]
    local_axis = base.Placement.Rotation.inverted().multVec(axis.Rotation.multVec(Z))
    links = {o.SourceOccurrence: o for o in assembly.Group if "SourceOccurrence" in o.PropertiesList}
    pattern = doc.CircularPattern14
    circular, mirrored = {}, []
    for feature in source["features"]:
        for member in feature["members"]:
            if member["seed"] != bolt.SourceOccurrence:
                continue
            copy = links[member["name"]]
            if feature["kind"] == "Mirror":
                mirrored.append((copy, copy.Placement))
            else:
                require(feature["name"] == pattern.Label2, "Unexpected circular pattern for the thigh screw")
                circular[member["ordinal"]] = (copy, copy.Placement)
    require(len(circular) == 9 and len(mirrored) == 1, "Missing members of the thigh screw patterns")
    support = pattern.SupportFrame
    # Infer a single step from two archived instances. This also tests the
    # two screws with individual offsets without reusing the import formula.
    step = support.inverse() * circular[1][1] * original.inverse() * support
    plane = source["mirror_plane"]
    point, normal = V(*plane[:3])*1000, V(*plane[3:])

    def reflect(p):
        return p - normal * (2 * normal.dot(p-point))

    # The comparison opens the document just for this check and closes it
    # without saving. All production joints remain in their normal state.
    gap.Distance = 16.5
    seat.Distance = 0.6
    turned = axis * P(V(), R(Z, 17)) * axis.inverse() * original
    turned.move(axis.Rotation.multVec(V(0.4, 0, 0)))
    bolt.Placement = turned
    doc.recompute()
    placements = {o: o.Placement for o in links.values()}
    require(assembly.solve() == 0, "Full robot did not solve after the mounting edits")
    recompute_patterns(doc, placements)
    check_residuals(doc.Joints)
    for joint, expected in ((gap, 16.5), (seat, 0.6)):
        first, second = describe(joint).frames
        measured = (second.Base-first.Base).dot(first.Rotation.multVec(Z))
        require(abs(measured-expected) < 1e-5, f"{joint.Label}: expected {expected} mm, measured {measured} mm")
    now = base.Placement.inverse() * bolt.Placement
    rotation = now.Rotation*relative.Rotation.inverted()
    angle = math.degrees(math.remainder(rotation.Angle, 2*math.pi)) * rotation.Axis.dot(local_axis)
    require(abs(angle-17) < 0.05, f"The free screw rotated by {angle:.5g} degrees after solving")

    current = pattern.SupportFrame
    move = current.inverse() * bolt.Placement * original.inverse() * support
    for ordinal, (copy, before) in circular.items():
        indexed = step.pow(ordinal)
        expected = current * indexed * move * indexed.inverse() * support.inverse() * before
        require(copy.Placement.isSame(expected, 1e-5), f"{copy.Label}: wrong motion in circular pattern")
    motion = bolt.Placement * original.inverse()
    for copy, before in mirrored:
        for p in (V(), V(10, 0, 0), V(0, 20, 0)):
            expected = reflect(motion.multVec(reflect(before.multVec(p))))
            require((copy.Placement.multVec(p)-expected).Length < 1e-5, f"{copy.Label}: wrong mirrored motion")
    print(f"Compared edited board gap, screw seating, {angle:.3f}-degree rotation and ten pattern copies",
          flush=True)
