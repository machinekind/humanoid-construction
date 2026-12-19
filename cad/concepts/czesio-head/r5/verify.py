"""Reopen the prototype and check the actual seats, staged access and motion."""

import sys

import geometry as g

# isort: split
import fit

import design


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
            fit.sockets(items, g.solve, g.frames, g.PIVOT, g.SHAFT, g.ROD)
        else:
            raise ValueError(task)


if __name__ == "__main__":
    check(sys.argv[1:] or ["seats", "neutral", "service", "sweep", "sockets"])
