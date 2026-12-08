"""Verify the equivalent mounts and all original mate equations in an open robot."""

import math

from freecad_assemblies import V, Z, require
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
    print(f"Compared {len(original)} source and {len(active)} native equations "
          f"at rank {source_rank} ({6*len(free)-source_rank} free motions)", flush=True)
