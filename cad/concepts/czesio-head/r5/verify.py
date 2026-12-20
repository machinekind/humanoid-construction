"""Reopen the prototype and check the actual seats, staged access and motion."""

import sys

import geometry as g

# isort: split
import fit

import design


def pin_gaps(items, minima):
    """Resolve the closest socket neighbours on the original B-reps."""
    for upper in (True, False):
        gap, (p, r, error, spin, side) = minima["end", upper, 5]
        index = g.motion.SIDES.index(side)
        sol = g.solve(p, r, g.ROD + error)
        axis = design.V(*(sol.lugs[index] - sol.tips[index])).normalize()
        x = design.Y.cross(axis).normalize()
        base = design.pose(
            *(sol.tips[index] + g.PIVOT), design.R(x, axis.cross(x), axis, "ZXY")
        )
        end = "Upper" if upper else "Lower"
        name = f"{side}{end}Socket"
        socket = design.moved(
            next(i.shape for i in items if i.name == name),
            base * design.pose(z=error if upper else 0, rot=design.R(design.Z, spin)),
        )
        group = "Tilt" if upper else side + "Drive"
        mount = (
            design.old.placement(g.frames(0, p, r)[group])
            if upper
            else design.pose(
                *(g.PIVOT + g.SHAFT[index]), design.R(design.Y, -sol.angles[index])
            )
        )
        distance, neighbour = min(
            (socket.distToShape(design.moved(i.shape, mount))[0], i.name)
            for i in items
            if i.group == group and i.part != "igubal-Ball"
        )
        print(name, neighbour, "B-rep gap mm", distance)
        assert distance > 0 and abs(distance - gap) < 0.02


def check(tasks):
    items = design.build()
    for task in tasks:
        if task == "seats":
            fit.seats(items, g.frames, g.PIVOT, g.ROD)
        elif task == "neutral":
            fit.neutral(items, g.frames)
        elif task == "service":
            before_ring = {i.name for i in items if i.group != "Base"}
            fit.service(
                items,
                g.frames,
                g.PIVOT,
                {
                    "LeftPostStop": before_ring,
                    "RightPostStop": before_ring,
                    "YawStop": {"Hood", "Oak"},
                },
            )
        elif task == "sweep":
            # Add samples just inside the six measured mechanical stops.
            fit.sweep(items, g.frames, ((-65.8, 65.8), (-16.9, 41.0), (-16.0, 16.0)))
        elif task == "sockets":
            gaps = fit.sockets(items, g.solve, g.frames, g.PIVOT, g.SHAFT, g.ROD)
            pin_gaps(items, gaps)
        else:
            raise ValueError(task)


if __name__ == "__main__":
    check(sys.argv[1:] or ["seats", "neutral", "service", "sweep", "sockets"])
