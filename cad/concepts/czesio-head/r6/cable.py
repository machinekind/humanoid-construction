"""Screen one camera loop against the R6 parts and the installed electronics."""

import numpy as np

import face
import layout as g
import packaging_check

# isort: split
import harness


def check():
    port = np.array([-28.89 + face.FORWARD, 18.38, 46.81])
    rotation = g.frames(*harness.COURSE.T)["Camera"][0]
    exits = g.PIVOT + rotation @ port
    directions = -rotation[:, :, 0]
    start = exits + harness.BOOT * directions
    items = face.build()
    obstacles = list(packaging_check.obstacles().values())
    for length, ratio in ((340, 0.85), (300, 0.70)):
        path, radius, chord = harness.paths(
            length, ratio=ratio, start=start, direction=directions
        )
        print(
            length,
            ratio,
            "minimum bend radius",
            radius.min(),
            "at",
            harness.COURSE[radius.argmin()],
        )
        print(
            "Chord range",
            chord.min(),
            chord.max(),
            "bounds",
            path.min((0, 1)),
            path.max((0, 1)),
        )
        contacts = harness.collisions(
            path,
            items=items,
            frames=g.frames,
            exits=exits,
            directions=directions,
            obstacles=obstacles,
        )
        assert not contacts


if __name__ == "__main__":
    check()
