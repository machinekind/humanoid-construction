"""Check the neck loom against the assembled robot and itself."""

import argparse
from itertools import combinations, pairwise, product

import fcl
import numpy as np

import cassette
import check
import kinematics as g
import loom
from loom import RADII, boots, harness, neutral, routes

# isort: split
import fit
from model import R, V, Z, pose


def capsule(a, b, r):
    delta = V(*(b - a))
    obj = fcl.CollisionObject(fcl.Capsule(r, delta.Length))
    fit.transform(obj, pose(*((a + b) / 2), rot=R(Z, delta)))
    return obj


def continuity(solids):
    """Match the actual solid contacts against the one-feed harness drawing."""
    edges = {
        frozenset(pair) for leg in (loom.CHAIN, *loom.DROPS) for pair in pairwise(leg)
    }
    parts = {n: solids[n] for n in set.union(*(set(e) for e in edges))}
    assert {n for n in parts if n.endswith("Plug")} == {
        "RightPlug",
        "LeftPlug",
        "YawPlug",
    }
    actual = set()
    for (a, first), (b, second) in combinations(parts.items(), 2):
        if (
            first.BoundBox.intersect(second.BoundBox)
            and first.distToShape(second)[0] < 1e-5
        ):
            actual.add(frozenset((a, b)))
    assert edges == actual, (edges - actual, actual - edges)
    print("Motor loom contacts", len(actual), "single feed and three motor plugs")


def fixed_trunk(solids, base):
    trunk = {k: fit.mesh([solids[k]]) for k in loom.trunk()}
    for name, part in trunk.items():
        assert not check.touches(part, base), name
    return trunk


def check_trunk(q, leads, joints):
    # The last capsule of each drop seats on its named joint. Test every
    # other segment against that same joint, including the moving yaw loop.
    for name, chain in leads.items():
        for joint, mesh in joints.items():
            for j, part in enumerate(chain):
                contact = check.touches(part, mesh)
                allowed = (
                    joint == ("RightTap" if name == "Right" else "LeftTap")
                    and name != "Camera"
                    and j == len(chain) - 1
                )
                assert contact == allowed, (q, name, joint, j, contact)


def run(stops=False):
    items, boards, chest = check.installed()
    scene = {k: [i.shape for i in items if i.group == k] for k in g.frames(0, 0, 0)}
    scene["Base"].extend(
        [
            *chest.values(),
            *check.upright_arms().values(),
            *map(check.envelope, boards.values()),
            *cassette.plugs().values(),
        ]
    )
    groups = {k: fit.mesh(v) for k, v in scene.items()}
    plugs = {k: (grp, fit.mesh([s])) for k, (grp, s) in boots().items()}
    # Check the displayed swept solids and not just their control polygons.
    rest = fit.world(items, (0, 0, 0), g.frames)
    installed = neutral()
    continuity(installed)
    joints = fixed_trunk(installed, groups["Base"])
    for name, part in installed.items():
        mesh = fit.mesh([part])
        for k, s in rest.items():
            if s.BoundBox.intersect(part.BoundBox) and check.touches(
                mesh, fit.mesh([s])
            ):
                assert fit.penetration(part, s) < 0.001, (name, k)
    course = harness.COURSE
    if stops:
        # Use the same grid as the rigid assembly, including 0.1 degrees
        # inside each stop. A loop that clears the working box can still
        # catch the rear of the mask when the drives overrun.
        course = np.asarray(
            list(
                product(
                    check.samples(0, 5), check.samples(1, 2.5), check.samples(2, 2.5)
                )
            )
        )
    paths, radii = routes(course)
    for name, bends in radii.items():
        path = paths[name]
        print(
            name,
            "minimum bend",
            bends.min(),
            "at",
            course[bends.argmin()],
            "limits",
            path.min((0, 1)),
            path.max((0, 1)),
        )
    # Each free span is a chain of capsules. Adjacent spans of one lead
    # intentionally overlap. Check nonlocal spans separated by four diameters.
    for name, path in paths.items():
        for points in path:
            arc = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=-1).cumsum()]
            far = np.triu(arc[None, :] - arc[:, None] > 8 * RADII[name], 1)
            mids = (points[:-1] + points[1:]) / 2
            reach = np.diff(arc) / 2 + RADII[name]
            gaps = (
                np.linalg.norm(mids[None, :] - mids[:, None], axis=-1)
                - reach[None, :]
                - reach[:, None]
            )
            for a, b in np.argwhere(far[1:, :-1] & (gaps <= 0)):
                assert not check.touches(
                    capsule(*points[a : a + 2], RADII[name]),
                    capsule(*points[b : b + 2], RADII[name]),
                ), name
    closest = {pair: 1e6 for pair in combinations(paths, 2)}
    for j, q in enumerate(course):
        loc = check.at(q)
        for k, obj in groups.items():
            fit.transform(obj, loc[k])
        for joint, part in joints.items():
            for k, body in groups.items():
                if k != "Base":
                    assert not check.touches(part, body), (q, joint, k)
        leads = {}
        for name, (grp, plug) in plugs.items():
            fit.transform(plug, loc[grp])
            chain = [capsule(a, b, RADII[name]) for a, b in pairwise(paths[name][j])]
            leads[name] = [plug, *chain]
            for k, body in groups.items():
                for index, m in enumerate(leads[name]):
                    if check.touches(m, body):
                        raise ValueError(
                            (q, name, index, k, paths[name][j, max(index - 1, 0)])
                        )
        check_trunk(q, leads, joints)
        for (a, b), previous in closest.items():
            if j and {a, b} == {"Left", "Right"}:
                continue
            if q[0] != course[0, 0] and "Camera" not in (a, b):
                continue
            gap = min(fcl.distance(u, v) for u in leads[a] for v in leads[b])
            assert gap > 0, (q, a, b, gap)
            closest[a, b] = min(previous, gap)
    print("Harness poses", len(course))
    for k, gap in closest.items():
        print(*k, "minimum separation", round(gap, 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stops", action="store_true", help="include travel up to the mechanical stops"
    )
    run(parser.parse_args().stops)
