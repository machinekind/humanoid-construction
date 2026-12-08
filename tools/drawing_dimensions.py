"""Resolve SolidWorks drawing witnesses against a native TechDraw projection (millimetres)."""

import math
import re


def model_number(number):
    # All three RB000155 projections include the fillets present in the CNC
    # package's SolidWorks part and absent from its released STEP file.
    return number + "-design" if number == "RB000155_01" else number


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def unit(vector):
    length = math.hypot(*vector)
    return (vector[0] / length, vector[1] / length)


def source_origin(view, center):
    return tuple(
        view["position"][j]
        + view["translation"][j]
        + view["scale"] * sum(c * row[j] for c, row in zip(center, view["rotation"]))
        for j in (0, 1)
    )


def plain_text(text):
    return (
        text.replace("<MOD-DIAM>", "⌀")
        .replace("<MOD-DEG>", "°")
        .replace("<HOLE-DEPTH>", "↧")
        .replace("\r\n", "\n")
    )


def dimension_text(text):
    # SolidWorks stores the signs and values of the two limits in separate stacks.
    stacks = re.findall(r"<STACK [^>]+>(.*?)<OVER>(.*?)</STACK>", text)
    bare = re.sub(r"<STACK [^>]+>.*?</STACK>", "", text).strip()
    bare = plain_text(bare)
    upper = lower = ""
    if stacks:
        upper, lower = (
            "".join(v.strip() for v in column).replace("°", "") for column in zip(*stacks)
        )
    match = re.match(
        r"(?P<prefix>(?:\d+\s*[xX]\s*)?(?:[⌀RM]\s*)?)(?P<number>\d+(?:\.\d+)?)(?P<suffix>[\s\S]*)",
        bare,
    )
    if not match:
        return None, bare, upper, lower
    return match, bare, upper, lower


class Projection:
    def __init__(self, view, geometry):
        self.origin = source_origin(view, geometry["center"])
        self.scale = view["scale"]
        self.vertices = geometry["vertices"]
        self.edges = geometry["edges"]
        self.bounds = geometry.get("bounds", [])
        self.datums = {}

    def construction_vertex(self, point):
        if any(math.dist(point, v) < 0.0001 for v in self.vertices):
            return
        self.datums[len(self.vertices)] = point
        self.vertices.append(point)

    def local(self, point):
        return tuple(x / self.scale for x in sub(point, self.origin))

    def dimension(self, dimension):
        graphics = dimension["graphics"]
        arrows = [self.local(g["points"][0]) for g in graphics if g["kind"] == "Polygone"]
        segments = [
            (self.local((g["x1"], g["y1"])), self.local((g["x2"], g["y2"])))
            for g in graphics
            if g["kind"] == "Segment"
        ]
        arcs = [self.local((g["cx"], g["cy"])) for g in graphics if g["kind"] == "Arc"]
        match, _, _, _ = dimension_text(dimension["formatted"])
        if not arrows:
            return ("Annotation", [], None)
        value = float(match["number"])
        if len(arrows) == 1 or "⌀" in match["prefix"]:
            result = self.radial(arrows, segments, match, value)
            if result or len(arrows) == 1:
                return result
        if "°" in match["suffix"][:2]:
            return self.angular(arrows, arcs[0], segments, value)
        return self.linear(arrows, segments, value)

    def radial(self, arrows, segments, match, value):
        tip = arrows[0]
        along = sub(arrows[1], tip) if len(arrows) == 2 else sub(segments[0][1], segments[0][0])
        direction = unit(along)
        radius = value if "R" in match["prefix"] else value / 2
        expected = "Radius" if "R" in match["prefix"] else "Diameter"
        thread = "M" in match["prefix"]
        candidates = []
        for i, edge in enumerate(self.edges):
            if edge[0] not in ("circle", "ellipse"):
                continue
            center, actual = edge[1:3]
            delta = sub(center, tip)
            on_axis = abs(cross(delta, direction))
            distance = math.hypot(*delta)
            at_rim = abs(distance - radius)
            radius_error = abs(actual - radius)
            if len(arrows) == 2:
                # With two extension lines the arrowheads are outside the circle.
                # The near ends of both witness lines locate its tangent points.
                if len(segments) >= 2:
                    ends = [
                        a
                        for a, b in segments
                        if math.dist(a, b) > 0.001 and abs(dot(unit(sub(b, a)), direction)) < 0.0001
                    ]
                else:
                    ends = []
                if len(ends) >= 2:
                    center_error = math.dist(center, [(a + b) / 2 for a, b in zip(*ends[:2])])
                    if center_error > 0.025 or abs(math.dist(*ends[:2]) / 2 - radius) > 0.025:
                        continue
                    on_axis = at_rim = center_error
                elif math.dist(center, [(a + b) / 2 for a, b in zip(*arrows)]) > 0.03:
                    continue
            if thread:
                at_rim = min(at_rim, abs(distance - actual))
            if on_axis > (0.06 if thread else 0.02) or at_rim > 0.035:
                continue
            if thread:
                # A tapped hole is normally modelled at its minor diameter.
                if actual > radius + 0.02 or actual < radius * 0.68:
                    continue
            elif radius_error > 0.025 or edge[0] != "circle":
                continue
            candidates.append((on_axis + at_rim + radius_error, i, actual))
        if candidates:
            _, i, actual = min(candidates)
            if len(arrows) == 2 and len(segments) >= 2 and self.bounds:
                axis = (
                    0 if abs(direction[0]) > 0.99999 else 1 if abs(direction[1]) > 0.99999 else None
                )
                if axis is not None and abs(dot(unit(sub(*segments[0])), direction)) < 0.0001:
                    c = self.edges[i][1]
                    same = [
                        j
                        for j, e in enumerate(self.edges)
                        if e[0] == "circle"
                        and math.dist(c, e[1]) < 0.0001
                        and abs(e[2] - actual) < 0.0001
                    ]
                    span = max(self.bounds[j][axis + 2] for j in same) - min(
                        self.bounds[j][axis] for j in same
                    )
                    if abs(span - value) < 0.001:
                        return (
                            "ExtentX" if axis == 0 else "ExtentY",
                            [f"Edge{j}" for j in same],
                            span,
                        )
                    # The drawing can dimension the full generating circle
                    # past the end of a trimmed arc. Its model-driven tangent
                    # points are supplied by a projected construction line.
                    for j, edge in enumerate(self.edges):
                        if edge[0] != "line" or len(edge[-1]) != 2:
                            continue
                        a, b = edge[-1]
                        if all(min(math.dist(p, a), math.dist(p, b)) < 0.0001 for p in ends[:2]):
                            return "ExtentX" if axis == 0 else "ExtentY", [f"Edge{j}"], value
            return (
                "Thread" if thread else expected,
                [f"Edge{i}"],
                actual if expected == "Radius" else 2 * actual,
            )
        return None

    def linear(self, arrows, segments, value):
        u = unit(sub(arrows[1], arrows[0]))
        if abs(u[1]) < 0.00002:
            kind = "DistanceX"
        elif abs(u[0]) < 0.00002:
            kind = "DistanceY"
        else:
            kind = "Distance"
        ends = []
        for tip in arrows:
            witnesses = [
                a
                for a, b in segments
                if math.dist(a, b) > 0.001
                and abs(dot(unit(sub(b, a)), u)) < 0.0001
                and abs(dot(sub(a, tip), u)) < 0.025
            ]
            target = min(witnesses, key=lambda a: math.dist(a, tip)) if witnesses else tip
            choices = [
                (math.dist(p, target), i, p)
                for i, p in enumerate(self.vertices)
                if abs(dot(sub(p, tip), u)) < 0.015
            ]
            ends.append(choices)
        pairs = []
        for da, i, a in ends[0]:
            for db, j, b in ends[1]:
                vector = sub(a, b)
                actual = math.hypot(*vector) if kind == "Distance" else abs(dot(vector, u))
                if abs(actual - value) <= 0.016 and (
                    kind != "Distance" or abs(cross(vector, u)) < 0.025
                ):
                    pairs.append((da + db, i, j, actual))
        if pairs:
            _, i, j, actual = min(pairs)
            return kind, [f"Vertex{i}", f"Vertex{j}"], actual
        # A hole centre can be dimensioned to a straight side rather than a vertex.
        for side, other in ((0, 1), (1, 0)):
            for _, j, point in sorted(ends[other]):
                for i, edge in enumerate(self.edges):
                    if edge[0] != "line" or len(edge[-1]) != 2:
                        continue
                    a, b = edge[-1]
                    tangent = unit(sub(b, a))
                    if abs(dot(u, tangent)) > 0.0001 or abs(dot(sub(a, arrows[side]), u)) > 0.015:
                        continue
                    along = dot(sub(point, a), tangent)
                    actual = abs(cross(sub(point, a), tangent))
                    if -0.015 <= along <= math.dist(a, b) + 0.015 and abs(actual - value) <= 0.015:
                        return "Distance", [f"Edge{i}", f"Vertex{j}"], actual
        return None

    def angular(self, arrows, center, segments, value):
        ends = []
        for tip in arrows:
            direction = unit(sub(tip, center))
            witness = [
                a
                for a, b in segments
                if math.dist(a, b) > 0.001
                and abs(cross(unit(sub(a, b)), direction)) < 0.0001
                and abs(cross(sub(a, center), direction)) < 0.02
            ]
            target = min(witness, key=lambda p: math.dist(p, tip)) if witness else tip
            choices = [
                (math.dist(p, target), i, p)
                for i, p in enumerate(self.vertices)
                if abs(cross(sub(p, center), direction)) < 0.015
                and dot(sub(p, center), direction) > 0.1
            ]
            ends.append(choices)
        middle = [
            (math.dist(center, p), i, p)
            for i, p in enumerate(self.vertices)
            if math.dist(center, p) < 0.02
        ]
        pairs = []
        for _, j, c in middle:
            for d1, i, a in ends[0]:
                for d2, k, b in ends[1]:
                    x, y = unit(sub(a, c)), unit(sub(b, c))
                    actual = math.degrees(math.atan2(abs(cross(x, y)), dot(x, y)))
                    if abs(actual - value) < 0.018:
                        pairs.append((d1 + d2, i, j, k, actual))
        if pairs:
            _, i, j, k, actual = min(pairs)
            return "Angle3Pt", [f"Vertex{n}" for n in (i, j, k)], actual
        # A virtual sharp may lie beyond both physical edges.
        rays = []
        for tip in arrows:
            u = unit(sub(tip, center))
            choices = []
            for i, edge in enumerate(self.edges):
                if edge[0] != "line" or len(edge[-1]) != 2:
                    continue
                a, b = edge[-1]
                if max(abs(cross(sub(pt, center), u)) for pt in (a, b)) > 0.02:
                    continue
                if max(dot(sub(pt, center), u) for pt in (a, b)) < 0.01:
                    continue
                if abs(cross(unit(sub(a, b)), u)) < 0.0001:
                    choices.append((min(math.dist(pt, center) for pt in (a, b)), i))
            if not choices:
                return None
            rays.append(f"Edge{min(choices)[1]}")
        return "Angle", rays, value
