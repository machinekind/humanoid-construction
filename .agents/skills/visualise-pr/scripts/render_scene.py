# /// script
# requires-python = ">=3.10"
# dependencies = ["embreex", "numpy", "pillow"]
# ///
"""Render an exported scene in its saved colours.

    uv run render_scene.py <scene-dir> <out.png> [options]

Join an option to a value that starts with a minus sign: --view=-90,0

The view is orthographic. Next to the image, <out>.json records the scale
and centre of the view and where each visible solid landed in pixels, for
placing leaders and labels. The image is trimmed to the model. To render the
other version in the same frame, repeat the --centre, --scale and --size that
the script prints.
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from PIL import Image, ImageFilter

KEY_LIGHT = np.array([-0.55, 0.74, 0.5])  # right, up, toward the viewer
FILL_LIGHT = np.array([0.74, 0.47, -0.28])
AMBIENT, KEY, FILL = 0.80, 0.40, 0.18
OCCLUSION_FLOOR = 0.4  # brightness left in a fully enclosed recess
OCCLUSION_REACH = 30.0  # mm
RAY_BATCH = 2_000_000


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--view", default="35,25", metavar="AZ,EL",
                        help="where the viewer stands, in degrees: azimuth from +X towards +Y, elevation above the horizon")
    parser.add_argument("--up", default="0,0,1", metavar="X,Y,Z", help="direction shown as up")
    parser.add_argument("--datum", metavar="REGEX",
                        help="use the frame of the first matching solid, to align two revisions on one part")
    parser.add_argument("--only", metavar="REGEX", help="render only matching solids")
    parser.add_argument("--hide", metavar="REGEX", help="leave matching solids out")
    parser.add_argument("--centre", metavar="X,Y,Z", help="point shown at the image centre, in mm")
    parser.add_argument("--scale", type=float, metavar="PX_PER_MM", help="fixed scale; fitted to the image if omitted")
    parser.add_argument("--size", default="1600x1200", metavar="WxH", help="largest image size in pixels; exact when --scale is given")
    parser.add_argument("--outline", action="append", default=[], metavar="REGEX=#RRGGBB[@PERCENT]",
                        help="outline matching solids in a colour and keep their own colours; "
                             "@PERCENT also washes them with it at that opacity; repeatable")
    parser.add_argument("--occlusion", type=int, default=16, metavar="RAYS", help="shadow rays per sample, 0 to disable")
    parser.add_argument("--supersample", type=int, default=2, metavar="N", help="N x N samples per pixel")
    return parser.parse_args()


def vector(text):
    return np.array([float(value) for value in text.split(",")])


def matches(pattern, instance):
    return re.search(pattern, f"{instance['path']} | {instance['part']}") is not None


def load(scene_dir, arguments):
    """Return the visible instances with their meshes placed in the view frame."""
    scene = json.loads((scene_dir / "scene.json").read_text())
    instances = scene["instances"]
    frame = np.eye(4)
    if arguments.datum:
        datum = next((i for i in instances if matches(arguments.datum, i)), None)
        if datum is None:
            raise SystemExit(f"no solid matches --datum {arguments.datum!r}")
        frame = np.linalg.inv(np.array(datum["matrix"]))
    chosen = [
        i for i in instances
        if (not arguments.only or matches(arguments.only, i)) and not (arguments.hide and matches(arguments.hide, i))
    ]
    if not chosen:
        raise SystemExit("no solid left to render")
    meshes = {}
    for instance in chosen:
        if instance["mesh"] not in meshes:
            meshes[instance["mesh"]] = np.load(scene_dir / "meshes" / f"{instance['mesh']}.npz")
        instance["matrix"] = frame @ np.array(instance["matrix"])
    return chosen, meshes


def camera(arguments):
    """Return the rows right, up and back of the view rotation."""
    azimuth, elevation = np.deg2rad(vector(arguments.view))
    back = np.array([np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)])
    up = vector(arguments.up)
    if abs(np.dot(back, up / np.linalg.norm(up))) > 0.999:
        up = np.array([-np.cos(azimuth), -np.sin(azimuth), 0.0])  # looking along the up axis
    right = np.cross(up, back)
    right /= np.linalg.norm(right)
    return np.array([right, np.cross(back, right), back])


def assemble(instances, meshes, rotation):
    """Concatenate all meshes in view coordinates."""
    vertices, triangles, normals, colours, owners = [], [], [], [], []
    offset = 0
    for index, instance in enumerate(instances):
        mesh = meshes[instance["mesh"]]
        matrix = rotation @ instance["matrix"][:3]
        points = mesh["vertices"] @ matrix[:, :3].T + matrix[:, 3]
        faces = mesh["triangles"]
        corners = points[faces]
        facet = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        smooth = np.zeros_like(points)
        for corner in range(3):
            np.add.at(smooth, faces[:, corner], facet)
        smooth /= np.maximum(np.linalg.norm(smooth, axis=1, keepdims=True), 1e-12)
        vertices.append(points)
        triangles.append(faces + offset)
        normals.append(smooth)
        colours.append(mesh["colours"])
        owners.append(np.full(len(faces), index))
        offset += len(points)
    return (np.concatenate(vertices).astype("float32"), np.concatenate(triangles).astype("int32"),
            np.concatenate(normals), np.concatenate(colours), np.concatenate(owners))


def cast(scene, origins, directions, reach=None):
    """Trace rays in batches; return per-ray results as a dictionary."""
    parts = []
    for start in range(0, len(origins), RAY_BATCH):
        stop = start + RAY_BATCH
        distances = None if reach is None else np.full(len(origins[start:stop]), reach, "float32")
        parts.append(scene.run(origins[start:stop], directions[start:stop], dists=distances, output=True))
    return {key: np.concatenate([part[key] for part in parts]) for key in parts[0]}


def render(arguments):
    instances, meshes = load(arguments.scene, arguments)
    rotation = camera(arguments)
    vertices, triangles, normals, colours, owners = assemble(instances, meshes, rotation)

    width, height = (int(value) for value in arguments.size.lower().split("x"))
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    centre = (low + high) / 2 if arguments.centre is None else rotation @ vector(arguments.centre)
    scale = arguments.scale
    if scale is None:
        extent = (high - low)[:2] / 0.94  # the model with a margin
        scale = min(width / extent[0], height / extent[1])
        width, height = (int(np.ceil(value)) for value in extent * scale)

    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, vertices, triangles)

    samples = arguments.supersample
    columns = (np.arange(width * samples) + 0.5) / samples
    rows = (np.arange(height * samples) + 0.5) / samples
    grid_x, grid_y = np.meshgrid(columns, rows)
    origins = np.stack([
        (grid_x.ravel() - width / 2) / scale + centre[0],
        (height / 2 - grid_y.ravel()) / scale + centre[1],
        np.full(grid_x.size, high[2] + 10.0),
    ], axis=1).astype("float32")
    towards = np.tile(np.array([0, 0, -1], "float32"), (len(origins), 1))
    hits = cast(scene, origins, towards)

    hit = hits["primID"] >= 0
    facet = hits["primID"][hit]
    weights = np.stack([1 - hits["u"][hit] - hits["v"][hit], hits["u"][hit], hits["v"][hit]], axis=1)
    normal = (normals[triangles[facet]] * weights[:, :, None]).sum(axis=1)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    normal[normal[:, 2] < 0] *= -1
    points = origins[hit] + towards[hit] * hits["tfar"][hit, None]

    light = (AMBIENT + KEY * np.clip(normal @ (KEY_LIGHT / np.linalg.norm(KEY_LIGHT)), 0, None)
             + FILL * np.clip(normal @ (FILL_LIGHT / np.linalg.norm(FILL_LIGHT)), 0, None))
    if arguments.occlusion:
        light *= OCCLUSION_FLOOR + (1 - OCCLUSION_FLOOR) * openness(scene, points, normal, arguments.occlusion)

    shaded = np.zeros((height * samples * width * samples, 4))
    shaded[hit, :3] = np.clip(colours[facet] * light[:, None], 0, 255)
    shaded[hit, 3] = 255
    owner = np.full(len(origins), -1)
    owner[hit] = owners[facet]

    shaded = shaded.reshape(height, samples, width, samples, 4)
    alpha = shaded[..., 3:].mean(axis=(1, 3))
    colour = (shaded[..., :3] * shaded[..., 3:]).sum(axis=(1, 3)) / np.maximum(shaded[..., 3:].sum(axis=(1, 3)), 1)
    image = Image.fromarray(np.concatenate([colour, alpha], axis=2).round().astype("uint8"), "RGBA")
    owner = owner.reshape(height, samples, width, samples)[:, 0, :, 0]

    for outline in arguments.outline:
        pattern, _, colour_code = outline.rpartition("=")
        colour_code, _, percent = colour_code.partition("@")
        selected = np.array([matches(pattern, i) for i in instances] + [False])[owner]
        image = mark(image, selected, colour_code, float(percent or 0) / 100)

    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(arguments.output)
    describe(arguments, instances, owner, rotation, centre, scale, width, height)
    print(f"{arguments.output}  {width}x{height} px  {len(instances)} solids")
    print("same frame: --centre=" + ",".join(f"{value:.4f}" for value in rotation.T @ centre)
          + f" --scale={scale:.6f} --size={width}x{height}")


def openness(scene, points, normal, rays):
    """Return the fraction of the hemisphere above each point that is unobstructed."""
    rng = np.random.default_rng(1)
    helper = np.where(np.abs(normal[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]])
    tangent = np.cross(normal, helper)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    bitangent = np.cross(normal, tangent)
    start = (points + normal * 0.01).astype("float32")
    clear = np.zeros(len(points))
    for ray in range(rays):
        radius = np.sqrt((ray + rng.random(len(points))) / rays)
        angle = 2 * np.pi * rng.random(len(points))
        direction = (tangent * (radius * np.cos(angle))[:, None] + bitangent * (radius * np.sin(angle))[:, None]
                     + normal * np.sqrt(1 - radius**2)[:, None]).astype("float32")
        clear += cast(scene, start, direction, OCCLUSION_REACH)["primID"] < 0
    return clear / rays


def mark(image, selected, colour_code, wash):
    """Draw an outline around the selected pixels and wash them at the given opacity."""
    rgb = tuple(int(colour_code.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    flat = Image.new("RGBA", image.size, (*rgb, 255))
    inside = Image.fromarray(selected.astype("uint8") * 255)
    image = Image.composite(flat, image, inside.point(lambda value: value * wash))
    width = max(3, round(min(image.size) / 400) * 2 + 1)
    grown = np.array(inside.filter(ImageFilter.MaxFilter(width))) > 0
    outline = Image.fromarray((grown & ~selected).astype("uint8") * 255).filter(ImageFilter.GaussianBlur(0.6))
    return Image.composite(flat, image, outline)


def describe(arguments, instances, owner, rotation, centre, scale, width, height):
    """Write the pixel position of every visible solid next to the image."""
    solids = []
    for index, instance in enumerate(instances):
        rows, columns = np.nonzero(owner == index)
        if not len(rows):
            continue
        origin = rotation @ instance["matrix"][:3, 3]
        # The mean can fall on another part, so take the pixel of this solid nearest to it.
        nearest = np.argmin((columns - columns.mean()) ** 2 + (rows - rows.mean()) ** 2)
        solids.append({
            "path": instance["path"],
            "part": instance["part"],
            "visible_centre": [int(columns[nearest]), int(rows[nearest])],
            "visible_box": [int(columns.min()), int(rows.min()), int(columns.max()), int(rows.max())],
            "origin": [round(float(width / 2 + (origin[0] - centre[0]) * scale), 1),
                       round(float(height / 2 - (origin[1] - centre[1]) * scale), 1)],
        })
    arguments.output.with_suffix(".json").write_text(json.dumps({
        "size": [width, height],
        "px_per_mm": float(scale),
        "view": arguments.view,
        "centre": [round(float(value), 4) for value in rotation.T @ centre],
        "solids": solids,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    render(parse_arguments())
