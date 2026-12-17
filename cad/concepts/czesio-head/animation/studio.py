"""Build the three films as one editable, self-contained Blender timeline."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

MM = 0.001
MATERIALS = {}


def linear(colour):
    return [
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        for v in (b / 255 for b in bytes.fromhex(colour))
    ] + [1]


def shader(name, colour, metal, rough):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = linear(colour)
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = mat.diffuse_color
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return mat, p


def material(name, colour, level):
    part = name.rstrip("0123456789")
    if level in ("oak", "lens"):
        kind = part
        metal, rough = {
            "OAK Mask": (0.05, 0.47),
            "OAK Window": (0.50, 0.33),
            "OAK Pupil": (0.35, 0.13),
            "OAK Ring": (0.63, 0.28),
            "OAK Barrel": (0.23, 0.42),
            "OAK Optic": (0.70, 0.29),
            "OAK Bezel": (0.13, 0.45),
            "OAK StatusLED": (0.02, 0.22),
        }.get(kind, (0.04, 0.50) if colour == "242329" else (0.67, 0.39))
    elif (
        name in ("Crown", "LeftTemple", "RightTemple", "Jaw")
        or name == "Controllers"
        and colour == "2c2e31"
    ):
        kind, metal, rough = "Printed PA12", 0.0, 0.66
    elif colour in (
        "2c3036",
        "2c2e31",
        "2b2d30",
        "272a2f",
        "32363d",
        "353942",
        "1f2125",
    ):
        kind, metal, rough = "Anodised aluminium", 0.77, 0.36
    elif colour in ("21242a", "30343b", "373941", "545658"):
        kind, metal, rough = "Dark metal", 0.66, 0.35
    elif colour in (
        "a4a7a9",
        "a7aaac",
        "969799",
        "afb3b7",
        "a3a6a7",
        "bbc1c8",
        "525558",
        "787f87",
        "86888a",
        "b2b5b8",
    ):
        kind, metal, rough = "Hardware", 0.80, 0.29
    elif colour in ("191a1c", "181a1d", "17191d", "f6f6f1", "ffffff"):
        kind, metal, rough = "Film", 0.0, 0.74
    else:
        kind, metal, rough = "Polymer", 0.04, 0.55
    key = (kind, colour)
    if key in MATERIALS:
        return MATERIALS[key]
    mat, p = shader(f"{kind} · {colour}", colour, metal, rough)
    MATERIALS[key] = mat
    if part == "OAK Window":
        mat.surface_render_method = "BLENDED"
        mat.use_transparency_overlap = False
        p.inputs["Alpha"].default_value = 0.22
        p.inputs["Coat Weight"].default_value = 0.09
        p.inputs["Specular IOR Level"].default_value = 0.21
        p.inputs["Coat Roughness"].default_value = 0.12
    elif part == "OAK StatusLED":
        p.inputs["Emission Color"].default_value = (0.0, 0.62, 1.0, 1.0)
        p.inputs["Emission Strength"].default_value = 3.0
    elif part == "OAK Mask":
        p.inputs["Specular IOR Level"].default_value = 0.045
    elif part == "OAK Pupil":
        # A soft, off-axis catchlight deepens the reflection in the shallow lens.
        tree = mat.node_tree
        coord = tree.nodes.new("ShaderNodeTexCoord")
        proj = tree.nodes.new("ShaderNodeVectorMath")
        proj.operation = "MULTIPLY"
        proj.inputs[1].default_value = (0, 0.88, 1.48)
        tree.links.new(coord.outputs["Generated"], proj.inputs[0])
        radius = tree.nodes.new("ShaderNodeVectorMath")
        radius.operation = "DISTANCE"
        radius.inputs[1].default_value = (0, 0.30, 1.06)
        tree.links.new(proj.outputs[0], radius.inputs[0])
        fade = tree.nodes.new("ShaderNodeMapRange")
        fade.interpolation_type = "SMOOTHSTEP"
        fade.inputs["From Max"].default_value = 0.215
        fade.inputs["To Min"].default_value = 0.155
        fade.inputs["To Max"].default_value = 0.0
        tree.links.new(radius.outputs["Value"], fade.inputs[0])
        p.inputs["Emission Color"].default_value = (0.62, 0.76, 1.0, 1.0)
        tree.links.new(fade.outputs[0], p.inputs["Emission Strength"])
    elif kind == "Printed PA12":
        tree = mat.node_tree
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2600
        noise.inputs["Detail"].default_value = 1.6
        coords = tree.nodes.new("ShaderNodeTexCoord")
        tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.20
        bump.inputs["Distance"].default_value = 0.000027
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


def collection(scene, name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def make_object(col, name, data=None):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    return ob


def geometry(folder, item, col, parent):
    name, level, colour = item["name"], item["level"], item["colour"]
    label = name + " · " + colour if parent is None else name
    with np.load(folder / item["path"]) as data:
        verts, faces = data["vertices"] * MM, data["faces"]
    mesh = bpy.data.meshes.new(label)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(3 * len(faces))
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 3, 3, dtype="i"))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.set_sharp_from_angle(angle=0.61)
    ob = make_object(col, label, mesh)
    ob.parent = parent
    mesh.materials.append(material(name, colour, level))
    if (level == "head" and not name.startswith("Link")) or (
        level == "body" and colour in ("2c3036", "2c2e31", "2b2d30", "272a2f")
    ):
        bevel = ob.modifiers.new("Edge highlights", "BEVEL")
        bevel.width = 0.00035
        bevel.segments = 3
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = 0.62
        bevel.harden_normals = True
        normals = ob.modifiers.new("Machined flats", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
    return ob


def build_robot(scene, folder, data, groups):
    rig = {}
    cols = {"Fixed": collection(scene, "Czesio · fixed chassis")}
    origin = make_object(cols["Fixed"], "Chest datum")
    origin.location = Vector(data["datum"]) * MM
    origin.empty_display_size = 0.01
    for name in groups:
        cols[name] = collection(scene, name)
        ob = make_object(cols[name], name + " frame")
        ob.parent = origin
        ob.rotation_mode = "QUATERNION"
        ob.empty_display_size = 0.012
        rig[name] = ob
    for item in data["meshes"]:
        group = item["group"]
        geometry(folder, item, cols[group], rig.get(group))
    return rig


def key_pose(ob, t, loc, rot):
    ob.location = loc
    if ob.rotation_quaternion.dot(rot) < 0:
        rot.negate()
    ob.rotation_quaternion = rot
    for prop in ("location", "rotation_quaternion"):
        ob.keyframe_insert(data_path=prop, frame=t)


def animate(scene, col, rig, anim):
    camera = make_object(
        col, "Presentation camera", bpy.data.cameras.new("Studio camera")
    )
    scene.camera = camera
    camera.rotation_mode = "QUATERNION"
    camera.data.clip_start = 0.025
    camera.data.clip_end = 30.0
    camera.data.sensor_width = 36.0
    camera.data.sensor_fit = "HORIZONTAL"
    scene.frame_start = 1
    scene.frame_end = len(anim["samples"])
    scene.render.fps = anim["fps"]
    for shot, frame in anim["markers"].items():
        scene.timeline_markers.new(shot, frame=frame)
    for t, s in enumerate(anim["samples"], 1):
        for name, (x, y, z, qx, qy, qz, qw) in s["groups"].items():
            ob = rig[name]
            if name == "Bridge":
                continue
            key_pose(ob, t, Vector((x, y, z)) * MM, Quaternion((qw, qx, qy, qz)))
        az, el, span, x, z, focal = s["camera"]
        a, e = math.radians(az), math.radians(el)
        direction = Vector(
            (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        )
        target = Vector((x, 0, z)) * MM
        distance = span * MM * focal / 36
        key_pose(
            camera,
            t,
            target + direction * distance,
            (-direction).to_track_quat("-Z", "Y"),
        )
        camera.data.lens = focal
        camera.data.keyframe_insert(data_path="lens", frame=t)
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:
                            k.interpolation = "LINEAR"
    # Alternate synchronous views of the outer flanges for the final shot.
    for side, sign in (("Left", 1), ("Right", -1)):
        cam = make_object(
            col, side + " linkage", bpy.data.cameras.new(side + " detail")
        )
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.lens = 114
        cam.data.clip_start = 0.01
        cam.data.clip_end = 8.0
        sight = Vector((0.03, sign, 0.090)).normalized()
        cam.location = Vector((-0.043, sign * 0.050, 1.149)) + sight * (
            0.076 * 114 / 36
        )
        cam.rotation_euler = (-sight).to_track_quat("-Z", "Y").to_euler()
    scene.frame_set(1)


def gradient(tree):
    """Match the cyclorama and the distant floor in screen space."""
    coords = tree.nodes.new("ShaderNodeTexCoord")
    scaled = tree.nodes.new("ShaderNodeVectorMath")
    scaled.operation = "MULTIPLY"
    scaled.inputs[1].default_value = (1.53, 1, 0)
    tree.links.new(coords.outputs["Window"], scaled.inputs[0])
    radius = tree.nodes.new("ShaderNodeVectorMath")
    radius.operation = "DISTANCE"
    radius.inputs[1].default_value = (0.69, 0.49, 0)
    tree.links.new(scaled.outputs[0], radius.inputs[0])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].color = (0.076, 0.097, 0.135, 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (0.007, 0.010, 0.017, 1.0)
    tree.links.new(radius.outputs["Value"], ramp.inputs["Fac"])
    return ramp.outputs[0]


def set_stage(scene, col):
    scene.world = bpy.data.worlds.new("Graphite studio")
    tree = scene.world.node_tree
    bg = tree.nodes["Background"]
    sky = tree.nodes.new("ShaderNodeTexEnvironment")
    studio = (
        Path(bpy.utils.system_resource("DATAFILES")) / "studiolights/world/studio.exr"
    )
    sky.image = bpy.data.images.load(str(studio))
    sky.image.pack()
    tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.25
    backdrop = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(gradient(tree), backdrop.inputs["Color"])
    path = tree.nodes.new("ShaderNodeLightPath")
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    tree.links.new(bg.outputs[0], mix.inputs[1])
    tree.links.new(backdrop.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes["World Output"].inputs[0])
    mesh = bpy.data.meshes.new("Floor")
    mesh.from_pydata(
        [(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)]
    )
    make_object(col, "Floor", mesh)
    mat, surface = shader("Satin floor", "484f5a", 0.27, 0.53)
    mesh.materials.append(mat)
    tree = mat.node_tree
    point = tree.nodes.new("ShaderNodeNewGeometry")
    radius = tree.nodes.new("ShaderNodeVectorMath")
    radius.operation = "LENGTH"
    tree.links.new(point.outputs["Position"], radius.inputs[0])
    ramp = tree.nodes.new("ShaderNodeMapRange")
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value = 0.41
    ramp.inputs["From Max"].default_value = 1.94
    tree.links.new(radius.outputs["Value"], ramp.inputs[0])
    back = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(gradient(tree), back.inputs[0])
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(ramp.outputs[0], mix.inputs[0])
    tree.links.new(surface.outputs[0], mix.inputs[1])
    tree.links.new(back.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes["Material Output"].inputs[0])


def lights(col):
    def area(name, pos, aim, power, colour, size, shadows):
        data = bpy.data.lights.new(name, "AREA")
        light = make_object(col, name, data)
        light.location = pos
        light.rotation_euler = (
            (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        )
        data.energy = power
        data.color = colour
        data.shape = "RECTANGLE"
        data.size, data.size_y = size
        data.use_shadow = shadows
        if name == "Crank highlights":
            data.specular_factor = 0.12
        if name == "Mechanism strip":
            data.specular_factor = 0.38
        if shadows:
            data.shadow_maximum_resolution = 0.0006

    area(
        "Large key",
        (1.3, -1.45, 2.25),
        (0, 0, 0.92),
        49,
        (1, 0.94, 0.87),
        (1.05, 1.9),
        True,
    )
    area(
        "Side strip",
        (0.45, 1.1, 1.28),
        (0, 0, 1.04),
        26,
        (0.77, 0.87, 1),
        (0.31, 1.75),
        True,
    )
    area(
        "Back strip",
        (-1.05, -0.56, 1.62),
        (0, 0, 0.98),
        45,
        (0.66, 0.80, 1),
        (0.54, 1.6),
        True,
    )
    area(
        "Top diffuser",
        (-0.24, 0.28, 2.34),
        (0, 0, 1.07),
        23,
        (1, 0.97, 0.94),
        (1, 0.63),
        False,
    )
    area(
        "Neck bounce",
        (0.55, 0, 0.89),
        (0, 0, 1.14),
        3.8,
        (1, 0.90, 0.76),
        (0.76, 0.17),
        False,
    )
    area(
        "Mechanism strip",
        (0.055, -0.5, 1.26),
        (-0.03, 0, 1.15),
        4.1,
        (0.77, 0.87, 1.0),
        (0.115, 0.54),
        False,
    )
    area(
        "Crank highlights",
        (-0.41, 0.03, 1.08),
        (-0.03, 0, 1.15),
        2.4,
        (1.0, 0.92, 0.82),
        (0.18, 0.44),
        False,
    )


def main(folder, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Czesio · Head studies"
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 10
    scene.eevee.shadow_ray_count = 2
    scene.eevee.shadow_step_count = 8
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.25
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 8
    scene.render.use_persistent_data = True
    scene.render.filepath = "//frames/"
    data = json.loads((folder / "geometry.json").read_text())
    anim = json.loads((folder / "motion.json").read_text())
    assert len(data["feet"]) == 2 and max(map(abs, data["feet"].values())) < 0.001
    rig = build_robot(scene, folder, data, anim["samples"][0]["groups"])
    stage = collection(scene, "Studio")
    animate(scene, stage, rig, anim)
    set_stage(scene, stage)
    lights(stage)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.clip_start = 0.01
                space.region_3d.view_perspective = "CAMERA"
                space.shading.color_type = "MATERIAL"
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    main(Path(args[0]).resolve(), Path(args[1]).resolve())
