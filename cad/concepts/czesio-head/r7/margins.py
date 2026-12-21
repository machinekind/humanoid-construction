"""Find candidate tight pairs on meshes. Remeasure the worst poses on solids."""

from itertools import product

import fcl

import check
import kinematics as g
from hardware import SIDES

# isort: split
import fit
from model import R, V, Y, Z, moved, pose


def record(best, key, gap, q, *parts):
    assert gap > 0, (key, q, gap)
    if key not in best or gap < best[key][0]:
        best[key] = gap, q, parts


def verify(best):
    for k, (gap, q, (a, ta, b, tb)) in best.items():
        relative = tb.inverse() * ta
        distance, x, y = min(
            (moved(s, relative).distToShape(t)[0], x, y)
            for x, s in a.items()
            for y, t in b.items()
        )
        print(
            k, x, y, tuple(map(float, q)), round(gap, 3), round(distance, 3), flush=True
        )
        assert distance > 0 and abs(distance - gap) < 0.18, (k, gap, distance)


def extended(q):
    return any(
        abs(v) > 0 and (v < lo or v > hi)
        for v, (lo, hi) in zip(q, g.motion.LIMITS, strict=True)
    )


def jaw(items):
    d = {i.name: i.shape for i in items}
    best = {}
    mask = {"Mask": d["Mask"]}
    m = fit.mesh(list(mask.values()))
    # Both hands and the skin are mirrored, so positive yaw suffices here.
    for group, end in [("Base", "Post"), ("Pitch", "PitchPin")]:
        d2 = {s + end: d[s + end] for s, _ in SIDES}
        b = fit.mesh(list(d2.values()))
        for p, r in product(
            check.samples(1, 5, 0) if group == "Base" else [0], check.samples(2, 2, 0)
        ):
            loc = check.at((0, p, r))
            base = loc[group].inverse() * loc["Camera"]
            for y in range(0, 67, 2):
                q = y, p, r
                t = base * pose(rot=R(Z, y))
                fit.transform(m, t)
                record(
                    best, (end, extended(q)), fcl.distance(m, b), q, mask, t, d2, pose()
                )
    verify(best)


def linkage(items, boards, chest):
    best = {}
    d = {i.name: i.shape for i in items}
    fixed = {**chest, **{k: check.envelope(s) for k, s in boards.items()}}
    for key, objects in [("Chest", chest), ("Boards", {k: fixed[k] for k in boards})]:
        body = fit.mesh(list(objects.values()))
        for side, _ in SIDES:
            for group in (side + "Drive", side + "Rod"):
                a = {i.name: i.shape for i in items if i.group == group}
                m = fit.mesh(list(a.values()))
                for p, r in product(check.samples(1, 1, 0), check.samples(2, 1, 0)):
                    t = check.at((0, p, r))[group]
                    fit.transform(m, t)
                    record(
                        best,
                        (key, extended((0, p, r))),
                        fcl.distance(m, body),
                        (p, r),
                        a,
                        t,
                        objects,
                        pose(),
                    )
    verify(best)
    for k in ("Pi", "RBE"):
        gap, name = min(
            (fixed[k].distToShape(i.shape)[0], i.name)
            for i in items
            if i.group == "Base" and i.name.endswith(("Case", "Hanger"))
        )
        print(k, name, "case or hanger", round(gap, 3))
    for k in ["LeftCase", "RightCase"]:
        s = d[k]
        print(
            k,
            "closest chest",
            min((round(s.distToShape(t)[0], 3), n) for n, t in chest.items()),
        )


def sockets(items):
    best = {}
    for index, (side, _) in enumerate(SIDES):
        for end in ("Lower", "Upper"):
            upper = end == "Upper"
            group = "Tilt" if upper else side + "Drive"
            names = {side + end + "Socket", side + end + "Nut"}
            a = {i.name: i.shape for i in items if i.name in names}
            b = {
                i.name: i.shape
                for i in items
                if i.group == group
                and (
                    i.name in ["Yoke", side + "Crank"]
                    or (i.name.startswith(side + end) and not i.name.endswith("Ball"))
                )
            }
            m, n = fit.mesh(list(a.values())), fit.mesh(list(b.values()))
            for p, r, error in product(
                check.samples(1, 5, 0), check.samples(2, 5, 0), (-0.125, 0, 0.125)
            ):
                sol = g.solve(p, r, g.ROD + error)
                z = V(*(sol.lugs[index] - sol.tips[index])).normalize()
                x = Y.cross(z).normalize()
                origin = pose(
                    *(sol.tips[index] + g.PIVOT), rot=R(x, z.cross(x), z, "ZXY")
                )
                tb = (
                    check.at((0, p, r))["Tilt"]
                    if upper
                    else pose(*g.AXLES[index], rot=R(Y, -sol.angles[index]))
                )
                fit.transform(n, tb)
                for spin in (-5, 0, 5):
                    ta = origin * pose(z=error if upper else 0, rot=R(Z, spin))
                    fit.transform(m, ta)
                    record(
                        best,
                        (end, abs(spin), extended((0, p, r))),
                        fcl.distance(m, n),
                        (p, r, error, spin),
                        a,
                        ta,
                        b,
                        tb,
                    )
    verify(best)


if __name__ == "__main__":
    items, boards, chest = check.installed()
    sockets(items)
    jaw(items)
    linkage(items, boards, chest)
