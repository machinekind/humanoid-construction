"""Write the two installed neutral section cuts as a self-contained SVG."""

import check
import kinematics as g

# isort: split
import fit
from model import X, Y

INK = "#142b40"
MOTOR = "#187875"
NECK = "#c06933"
BOARD = "#879e65"
FRAME = "#426681"
CAMERA = "#ccdae1"
MASK = "#2b3846"
BODY = "#97a4ad"


def colour(name):
    if name.startswith("Chest/"):
        return BODY
    if name in ("Mask", "NeckGuard"):
        return MASK
    if name == "Oak":
        return CAMERA
    if name in ("RBE", "Pi"):
        return BOARD
    if name == "YawCase":
        return NECK
    if name.endswith("Case"):
        return MOTOR
    return FRAME


def draw():
    items, boards, chest = check.installed()
    shapes = (
        chest
        | {k: check.envelope(s) for k, s in boards.items()}
        | fit.world(items, (0, 0, 0), g.frames)
    )
    lines = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1190" viewBox="0 0 1600 1190">
<title>Czesio R7 | Two neutral sections at the chest rails, dimensions in mm</title>
<rect width="1600" height="1190" fill="#f2f6f7"/>
<g font-family="DejaVu Sans, sans-serif" fill="#142b40">
<path d="M40 104 H1560 M800 124 V1100 M40 1110 H1560" stroke="#bccbd2" stroke-width="2"/>"""
    ]

    def write(x, y, text, size=18, fill=INK, bold=False, anchor="start"):
        lines.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{700 if bold else 400}" font-size="{size}" fill="{fill}">{text}</text>'
        )

    def line(x, y, u, v, fill=INK, dash="none", width=1.5):
        lines.append(
            f'<path d="M{x} {y} L{u} {v}" stroke="{fill}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
        )

    write(46, 66, "CZESIO    /    R7", 33, INK, True)
    write(1550, 64, "NEUTRAL SECTIONS     •     MILLIMETRES", 21, FRAME, True, "end")
    for x, name, c in [
        (48, "Fixed drives", MOTOR),
        (315, "Moving yaw drive", NECK),
        (645, "Camera envelope", CAMERA),
        (980, "Board envelopes", BOARD),
        (1324, "PA12 shell", MASK),
    ]:
        lines.append(
            f'<rect x="{x}" y="1143" width="30" height="20" rx="3" fill="{c}"/>'
        )
        write(x + 43, 1160, name, 19)
    for cx, axis, offset, other, title in [
        (399, X, 32, 1, "A     FRONT     /     X = 32"),
        (1202, Y, 20, 0, "B     RIGHT SIDE     /     Y = 20"),
    ]:
        write(cx - 344, 151, title, 21, FRAME, True)
        scale = 2.4
        z0 = 642

        def at(u, z, cx=cx, scale=scale, z0=z0):
            return cx + u * scale, z0 - z * scale

        lines.append(
            f'<clipPath id="crop{cx}"><rect x="{cx - 350}" y="173" width="700" height="919"/></clipPath><g clip-path="url(#crop{cx})">'
        )
        for n, s in shapes.items():
            if n == "Oak":
                s = check.envelope(s)
            b = s.BoundBox
            if (
                (b.XMin > offset or b.XMax < offset)
                if other
                else (b.YMin > offset or b.YMax < offset)
            ):
                continue
            for solid in s.Solids:
                path = []
                for wire in solid.slice(axis, offset):
                    v = wire.discretize(Deflection=0.06)
                    if len(v) < 3 or (v[-1] - v[0]).Length > 0.01:
                        continue
                    path.append(
                        "M"
                        + " ".join(
                            f"{u:.2f},{w:.2f}"
                            for u, w in (at(a[other], a.z) for a in v)
                        )
                        + "Z"
                    )
                if path:
                    lines.append(
                        f'<path d="{" ".join(path)}" fill="{colour(n)}" fill-rule="evenodd" stroke="{INK}" stroke-width="1.1" stroke-linejoin="round"/>'
                    )
        lines.append("</g>")
        line(cx - 350, z0, cx + 350, z0, "#b24a3b", "10 5", 2)
        write(cx + 346, z0 - 30, "Z = 0", 16, "#a13829", True, "end")
        if other:
            line(*at(0, 6), *at(0, 112), INK, "10 5")
            line(*at(0, 128), *at(0, 188), INK, "10 5")
            write(*at(0, 119), "OAK 4 D Wide", 20, INK, True, "middle")
            write(*at(0, 76), "YAW", 17, "white", True, "middle")
            for x in (-27, 27):
                write(*at(x, -28), "−26", 17, "white", True, "middle")
            line(*at(-50, 64), *at(50, 64), INK, "6 4")
            write(*at(-52, 62), "64", 18, INK, True, "end")
            for z, label in [(-3, "−3"), (-49, "−49")]:
                line(*at(46, z), *at(76, z), MOTOR)
                write(*at(79, z - 2), label, 17, MOTOR, True)
            line(*at(68, -3), *at(68, -49), MOTOR)
            for z in (-3, -49):
                line(*at(66, z - 2), *at(70, z + 2), MOTOR)
        else:
            line(*at(29, 12), *at(29, 189), INK, "10 5")
            write(*at(33, 185), "X = 29", 16, INK, True)
            line(*at(-5, 64), *at(65, 64), INK, "6 4")
            write(*at(-9, 62), "64", 18, INK, True, "end")
            line(*at(-45, 20), *at(-74, 40), BOARD)
            write(*at(-76, 39), "RBE", 17, INK, True, "end")
            write(*at(32, -28), "−26", 17, "white", True, "middle")
            line(*at(-86, -135), *at(-114, -116), BOARD)
            write(*at(-117, -113), "Pi", 19, INK, True, "end")
            line(*at(32, -57), *at(32, -33), INK, "6 4")
            line(*at(32, -19), *at(32, 9), INK, "6 4")
            write(*at(-128, 166), "Forward   →", 18, FRAME)
            line(*at(-76, 20), *at(-119, 60), NECK)
            write(*at(-132, 65), "Lead guide", 16, INK, True)
    return "\n".join([*lines, "</g></svg>", ""])


if __name__ == "__main__":
    (g.HERE / "installed" / "Sections.svg").write_text(draw())
