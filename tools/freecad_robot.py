"""Build the full RoboParty robot from its library parts and four linked subassemblies."""

from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path

import FreeCAD as App
import JointObject
import Part
import UtilsAssembly

from freecad_assemblies import P, R, V, Z, library_frame, occurrence_placement, require, source_property
from parts_index import CAD

SUBASSEMBLIES = {"ATOM01胸椎装配体.SLDASM": "Chest", "ATOM01手臂装配体（右）装配体.SLDASM": "Right-Arm",
                 "镜向ATOM01手臂装配体（右）装配体.SLDASM": "Mirrored-Arm", "三合一(1).SLDASM": "RBE-Board-Assembly"}


def library_object(model, index, library, directory):
    if model["part"]:
        number = index[model["file"].casefold()]
        doc = App.openDocument(str(library[number]), True)
        roots = [o for o in doc.Objects if getattr(o, "PartNumber", None) == number]
        require(len(roots) == 1, f"{model['file']}: could not identify {number} in {doc.FileName}")
        return roots[0], number
    number = SUBASSEMBLIES[model["file"]]
    path = directory / (number + ".FCStd")
    if not path.is_file():
        path = CAD / "assemblies" / path.name
    return App.openDocument(str(path), True).Assembly, number


def root_links(assembly, source, index, library, directory):
    roots = {}
    links = {}
    for occ in source["models"][source["root"]]["occurrences"]:
        model = source["models"][occ["model"]]
        if occ["model"] not in roots:
            roots[occ["model"]] = library_object(model, index, library, directory)
        obj, number = roots[occ["model"]]
        kind = "App::Link" if model["part"] else "Assembly::AssemblyLink"
        link = assembly.newObject(kind, "RobotComponent" + occ["id"])
        link.LinkedObject = obj
        link.Label = f"{number} ({occ['number']})"
        source_property(link, "SourceOccurrence", occ["name"])
        source_property(link, "SourceConfiguration", occ["config"])
        link.Placement = occurrence_placement(occ["transform"]) * library_frame(number, obj)
        link.Visibility = occ["visible"]
        links[occ["name"]] = link
    App.setActiveDocument(assembly.Document.Name)
    assembly.Document.recompute()
    return links


@dataclass
class Instance:
    root: object
    prefix: str
    object: object
    placement: object
    filename: str
    source_placement: object

    def reference(self, element):
        sub = self.prefix + element
        return (self.root, [sub, sub])


def component_paths(source, links, index, *, set_visibility=False):
    """Match the native subassembly hierarchy, including the board's embedded package links."""
    result = {}
    def visit(path, obj, prefix, parent, occ):
        model = source["models"][occ["model"]]
        root = links[path[0]]
        world = parent * obj.Placement
        target = obj.getLinkedObject(True) if obj.TypeId == "App::Link" else obj
        expected = occurrence_placement(occ["transform"])
        result[path] = Instance(root, prefix, target, world, model["file"], parent * expected)
        if model["part"] and (number := index.get(model["file"].casefold())):
            expected = expected * library_frame(number, target)
        require(obj.Placement.isSame(expected, 1e-5), f"{'/'.join(path)}: local placement differs")
        if set_visibility and obj.Document == root.Document:
            obj.Visibility = occ["visible"]
        require(obj.Visibility == occ["visible"], f"{'/'.join(path)}: visibility differs")
        if model["part"]:
            return
        children = [o for o in obj.Group if o.TypeId in ("App::Part", "App::Link", "Assembly::AssemblyLink")]
        for child, ref in zip(children, model["occurrences"], strict=True):
            # AssemblyLink instances have local links to the source occurrence.
            origin = child if hasattr(child, "SourceOccurrence") else getattr(child, "LinkedObject", None)
            if getattr(origin, "SourceOccurrence", None):
                require(origin.SourceOccurrence == ref["name"] and origin.SourceConfiguration == ref["config"],
                        f"{'/'.join(path)}: nested occurrence or configuration differs")
            elif source["models"][ref["model"]]["part"]:
                package = source["models"][ref["model"]]["name"]
                target = child.getLinkedObject(True)
                require(target.Label == package or (package.startswith("Board~")
                        and getattr(target, "PartNumber", None) == "RBE-Board-design"),
                        f"{'/'.join(path)}: wrong board package {package}")
            else:
                require(child.Label == ref["name"], f"{'/'.join(path)}: embedded component differs")
            visit((*path, ref["name"]), child, prefix + child.Name + ".", world, ref)
    for occ in source["models"][source["root"]]["occurrences"]:
        visit((occ["name"],), links[occ["name"]], "", P(), occ)
    return result


def current_path(path):
    # The mate feature tree names revision 03, the persisted selector still uses 02.
    return tuple(s.replace("RB000167_02_通用连接件-", "RB000167_03_通用连接件-") for s in path)


@dataclass
class Surface:
    element: str
    kind: str
    point: object
    direction: object
    radius: float
    centre: object


def mounting_geometry(obj):
    if obj.TypeId == "App::Part":
        # A link to a multi-body part resolves Body.FaceN, not the aggregate FaceN.
        return [replace(surface, element=child.Name + "." + surface.element)
                for child in obj.Group if child.TypeId == "PartDesign::Body"
                for surface in mounting_geometry(child)]
    shape = obj.Shape
    result = []
    for i, face in enumerate(shape.Faces, 1):
        sf = face.Surface
        if isinstance(sf, Part.Plane):
            kind, point, axis, radius = "plane", sf.Position, sf.Axis, 0
        elif isinstance(sf, Part.Cylinder):
            kind, point, axis, radius = "cylinder", sf.Center, sf.Axis, sf.Radius
        elif isinstance(sf, Part.Cone):
            kind, point, axis, radius = "cone", sf.Apex, sf.Axis, 0
        elif isinstance(sf, Part.Sphere):
            kind, point, axis, radius = "sphere", sf.Center, Z, sf.Radius
        else:
            continue
        result.append(Surface(f"Face{i}", kind, point, axis, radius, face.CenterOfMass))
    def edges(shape, prefix):
        for i, edge in enumerate(shape.Edges, 1):
            if edge.Length < 1e-8:
                continue
            curve = edge.Curve
            if isinstance(curve, Part.Circle):
                yield Surface(f"{prefix}Edge{i}", "circle", curve.Center, curve.Axis, curve.Radius, edge.CenterOfMass)
            elif isinstance(curve, Part.Line):
                yield Surface(f"{prefix}Edge{i}", "line", curve.Location, curve.Direction, 0, edge.CenterOfMass)
    result.extend(edges(shape, ""))
    for sketch in getattr(obj, "Group", ()):
        if sketch.TypeId == "Sketcher::SketchObject":
            result.extend(edges(sketch.Shape, sketch.Name + "."))
        elif sketch.TypeId in ("PartDesign::Plane", "PartDesign::Line", "PartDesign::Point"):
            kind, element = {"PartDesign::Plane": ("plane", "Face1"), "PartDesign::Line": ("line", "Edge1"),
                             "PartDesign::Point": ("point", "Vertex1")}[sketch.TypeId]
            plc = sketch.Placement
            result.append(Surface(sketch.Name + "." + element, kind, plc.Base, plc.Rotation.multVec(Z), 0, plc.Base))
    return result



def mirror_plane(group, source, paths):
    planes = []
    for i, support in enumerate(source["mirror_supports"], 1):
        inst = paths[tuple(support["path"])]
        frame = support["frame"]
        inverse = inst.placement.inverse()
        point = inverse.multVec(V(*frame[:3])*1000)
        axis = inverse.Rotation.multVec(V(*frame[3:]))
        matches = [f for f in mounting_geometry(inst.object) if f.kind == "plane"
                   and axis.cross(f.direction).Length < 1e-7 and abs((point-f.point).dot(axis)) < 0.001]
        require(matches, f"Could not locate mirror support {i} on {inst.object.Label}")
        face = min(matches, key=lambda g: (point-g.centre).Length)
        plane = group.newObject("PartDesign::Plane", "PanelFace")
        plane.Label = f"Chest panel face {i}"
        plane.AttachmentSupport = [(inst.root, inst.prefix + face.element)]
        plane.MapMode = "FlatFace"
        plane.Visibility = False
        planes.append(plane.Name)
    plane = group.newObject("PartDesign::Plane", "MirrorPlane")
    plane.Label = "Mirror plane"
    plane.Label2 = "镜像面"
    first, second = [n + ".Placement" for n in planes]
    plane.setExpression("Placement", f"create(<<placement>>; ({first}.Base + {second}.Base) / 2; {first}.Rotation)")
    plane.Visibility = False
    reflection = App.Matrix()
    reflection.A33 = -1
    plane.addProperty("App::PropertyMatrix", "LocalReflection", "Mirror")
    plane.LocalReflection = reflection
    plane.addProperty("App::PropertyMatrix", "Reflection", "Mirror")
    plane.setExpression("Reflection", "Placement.Matrix * LocalReflection * minvert(Placement.Matrix)")
    group.Document.recompute()
    frame = source["mirror_plane"]
    normal = V(*frame[3:])
    require(normal.cross(plane.Placement.Rotation.multVec(Z)).Length < 1e-6
            and abs((plane.Placement.Base - V(*frame[:3])*1000).dot(normal)) < 1e-5,
            "The bisector of the linked chest panels differs from the SolidWorks mirror plane")
    return plane


def pattern_step(feature, links):
    by_seed = {}
    for member in feature["members"]:
        seed = member["seed"]
        ordered = by_seed.setdefault(seed, {0: links[seed]})
        ordered[member["ordinal"]] = links[member["name"]]
    for copies in by_seed.values():
        for i in sorted(copies):
            if i+1 in copies:
                return copies[i+1].Placement * copies[i].Placement.inverse()
    raise ValueError(f"{feature['name']}: no pair of consecutive instances")


def component_patterns(assembly, source, links, paths):
    group = assembly.newObject("App::DocumentObjectGroup", "ComponentPatterns")
    group.Label = "Component patterns"
    plane = mirror_plane(group, source, paths)
    for feature in source["features"]:
        kind = feature["kind"]
        obj = group.newObject("App::FeaturePython", kind + "Pattern" + str(feature["number"]))
        obj.Label = f"{kind} pattern {feature['number']}"
        obj.Label2 = feature["name"]
        if not feature["members"]:
            continue
        if kind == "Mirror":
            obj.addProperty("App::PropertyLink", "Plane", "Pattern")
            obj.Plane = plane
        else:
            support = paths[tuple(feature["support"])]
            scope = support.root.Name + ".Placement"
            if support.prefix:
                scope += " * " + support.prefix.rstrip(".") + ".Placement"
            obj.addProperty("App::PropertyPlacement", "SupportFrame", "Pattern")
            obj.setExpression("SupportFrame", scope)
            obj.addProperty("App::PropertyPlacement", "Step", "Pattern", "One step in the support frame")
            obj.Step = support.placement.inverse() * pattern_step(feature, links) * support.placement
        for member in feature["members"]:
            copy, seed = links[member["name"]], links[member["seed"]]
            order = member["ordinal"]
            if kind == "Mirror":
                # Reflected components can reuse their seed model or have a
                # separately authored opposite-hand model with a different origin.
                copy.addProperty("App::PropertyMatrix", "MirrorTransform", "Pattern",
                                 "Mapping from this model's frame to the reflected seed frame")
                copy.MirrorTransform = (plane.Reflection * seed.Placement.Matrix).inverse() * copy.Placement.Matrix
                expression = f"create(<<placement>>; {obj.Name}.Plane.Reflection * {seed.Name}.Placement.Matrix * MirrorTransform)"
            else:
                support_ref = f"{obj.Name}.SupportFrame"
                expression = (f"{support_ref} * ({obj.Name}.Step ^ {order}) * "
                              f"minvert({support_ref}) * {seed.Name}.Placement")
                # These two screws have an individual offset in both the resolved
                # configuration and its XML tree. All other instances follow the step.
                if feature["name"] == "局部圆周阵列14" and order in (4, 5):
                    nominal = support.placement * obj.Step.pow(order) * support.placement.inverse() * seed.Placement
                    copy.addProperty("App::PropertyPlacement", "InstanceOffset", "Pattern")
                    copy.InstanceOffset = nominal.inverse() * copy.Placement
                    expression += " * InstanceOffset"
            copy.setExpression("Placement" if copy.TypeId == "Assembly::AssemblyLink" else "LinkPlacement", expression)
    assembly.Document.recompute()
    for occ in source["models"][source["root"]]["occurrences"]:
        link = links[occ["name"]]
        require(link.Placement.isSame(paths[(occ["name"],)].placement, 1e-5),
                f"{occ['name']}: the component pattern differs from the saved SolidWorks placement")


def transformed(surface, placement):
    return replace(surface, point=placement.multVec(surface.point), centre=placement.multVec(surface.centre),
                   direction=placement.Rotation.multVec(surface.direction))


def source_surface(kind, values):
    p = V(*values[:3]) * 1000
    direction = Z if kind == "sphere" else V(*values[3:6])
    radius = values[-1]*1000 if kind in ("circle", "sphere", "cylinder") else 0
    return Surface("", kind, p, direction, radius, p)


def same_axis(a, b):
    return (a.direction.cross(b.direction).Length < 1e-6
            and (a.point-b.point).cross(a.direction).Length < 0.002)


def same_plane(a, b):
    return a.direction.cross(b.direction).Length < 1e-6 and abs((a.point-b.point).dot(a.direction)) < 0.002


def resolved_operands(mate, source, paths, geometries):
    raw = [source_surface(o["kind"], o["frame"]) for o in mate["operands"]]
    if all(ref.kind != "circle" for ref in raw):
        return raw
    choices = []
    for operand, pick in zip(mate["operands"], raw):
        if pick.kind != "circle":
            choices.append([pick])
            continue
        inst = paths[current_path(operand["path"])]
        if inst.filename in source["circular_edges"]:
            edges = (transformed(source_surface("circle", edge), inst.source_placement)
                     for edge in source["circular_edges"][inst.filename])
        else:  # Transferred STEP in its original frame.
            edges = (transformed(edge, inst.placement) for edge in geometries[inst.object] if edge.kind == "circle")
        choices.append([g for g in edges if abs(g.radius-pick.radius) < 0.001])
    equivalent = same_plane if any(g.kind == "plane" for g in raw) else same_axis
    pairs = [pair for pair in product(*choices) if equivalent(*pair)]
    require(pairs, f"{mate['name']}: no source edges satisfy the selected radii and mate")
    # Prefer the exact saved pick if it still lies on the part. Older picks may
    # differ by hundreds of mm. Never use proximity to repair an ambiguous mate.
    def retained(pair):
        return sum((g.point-p.point).Length < 0.001 and g.direction.cross(p.direction).Length < 1e-6
                   for g, p in zip(pair, raw) if p.kind == "circle")
    matches = max(map(retained, pairs))
    pairs = [p for p in pairs if retained(p) == matches]
    require(all(equivalent(pair[0], pairs[0][0]) for pair in pairs),
            f"{mate['name']}: multiple distinct mounting axes or planes satisfy the source selection")
    return pairs[0]


def mate_roles(mate, frames):
    kinds = [g.kind for g in frames]
    if "sphere" in kinds:
        return "Distance", ["point" if k == "sphere" else "line" for k in kinds]
    if mate["type"] == 4:
        return "Distance", ["plane" if k == "plane" else "line" for k in kinds]
    if mate["type"] == 3:
        if set(kinds) == {"line", "plane"}:
            return "Perpendicular", kinds
        return "Parallel", kinds
    if "line" in kinds:
        return "Distance", kinds
    if mate["type"] == 1 or "cylinder" in kinds:
        return "Cylindrical", ["axis", "axis"]
    return "Distance", ["plane", "plane"]


def mounting_element(geometry, desired, role):
    """Match the actual supporting plane, line or point before considering finite face extents."""
    if role == "axis":
        candidates = [g for g in geometry if g.kind in ("circle", "cylinder", "cone", "line")
                      and same_axis(g, desired)]
    elif role == "plane":
        candidates = [g for g in geometry if g.kind == "plane" and same_plane(g, desired)]
    elif role == "line":
        candidates = [g for g in geometry if g.kind == "line" and same_axis(g, desired)]
    elif role == "point":
        candidates = [g for g in geometry if g.kind == "point" and (g.point-desired.point).Length < 0.002]
    else:
        raise ValueError(f"Unknown mounting reference {role}")
    if not candidates:
        return None
    return min(candidates, key=lambda g: (g.kind != desired.kind, round(abs(desired.radius-g.radius), 3),
                                         (desired.point-g.centre).Length))


def missing_arm_reference(operand):
    return operand["path"] == ["ATOM01手臂装配体（右）装配体-1", "RB000152_02_手臂1-2"]


def joint_frames(mate, frames, roles, joint_type):
    first, second = frames
    delta = second.point - first.point
    directions = [f.direction for f in frames]
    points = [f.point for f in frames]
    distance = 0.0
    if joint_type == "Parallel":
        require(first.direction.cross(second.direction).Length < 1e-6, f"{mate['name']}: not parallel")
        directions = [first.direction, first.direction]
    elif roles == ["plane", "plane"] or joint_type == "Cylindrical":
        matched = same_plane(first, second) if roles == ["plane", "plane"] else same_axis(first, second)
        require(matched, f"{mate['name']}: source mounting geometry is inconsistent")
        points = [first.point, first.point]
        directions = [first.direction, first.direction]
    elif "point" in roles:
        axis, point = frames[roles.index("line")], frames[roles.index("point")]
        require((point.point-axis.point).cross(axis.direction).Length < 0.002, f"{mate['name']}: off-axis centre")
        points = [point.point, point.point]
        directions = [axis.direction, axis.direction]
    else:
        plane_i = roles.index("plane")
        plane, line = frames[plane_i], frames[1-plane_i]
        require(abs(plane.direction.dot(line.direction)) < 1e-6, f"{mate['name']}: line is not parallel to plane")
        if joint_type == "Distance":
            distance = line.radius if mate["type"] == 4 else mate.get("distance", 0)*1000
            separation = (line.point-plane.point).dot(plane.direction)
            require(abs(abs(separation)-distance) < 0.002, f"{mate['name']}: source separation differs")
            if separation < 0:
                directions[plane_i] = -plane.direction
    # The two JCS of a coincident or concentric mate share one origin and
    # handedness only after independently establishing coincidence or coaxiality.
    world = [P(V(*(round(x, 8) for x in p)), R(Z, V(*(round(x, 11) for x in n))))
             for p, n in zip(points, directions)]
    return world, distance


def robot_joint(group, mate, frames, paths, geometries):
    joint_type, roles = mate_roles(mate, frames)
    locations, distance = joint_frames(mate, frames, roles, joint_type)
    kind = {0: "Coincident", 1: "Concentric", 3: "Parallel", 4: "Tangent", 5: "Distance"}[mate["type"]]
    number = "".join(c for c in mate["name"] if c.isdigit())
    joint = group.newObject("App::FeaturePython", kind + number)
    JointObject.Joint(joint, JointObject.JointTypes.index(joint_type))
    joint.Label = f"{kind} {number}"
    joint.Label2 = mate["label"]
    if joint_type == "Distance":
        joint.Distance = distance
    if "point" in roles:
        # A spherical head is free to slide and turn in the rod bore. Ondsel
        # drops its distance-to-line equation at zero radius. Constraining the
        # centre to two planes containing the bore gives the two radial equations.
        rod, head = (paths[current_path(o["path"])] for o in mate["operands"])
        axis = mounting_element(geometries[rod.object], transformed(frames[0], rod.placement.inverse()), "line")
        centre = mounting_element(geometries[head.object], transformed(frames[1], head.placement.inverse()), "point")
        require(axis and centre, f"{mate['name']}: missing rod axis or spherical centre")
        for suffix in ("XY", "XZ"):
            plane = axis.element.split(".")[0] + suffix + ".Face1"
            target = joint
            if suffix == "XZ":
                target = group.newObject("App::FeaturePython", joint.Name + "XZ")
                JointObject.Joint(target, JointObject.JointTypes.index("Distance"))
                target.Label = joint.Label + " (second bore plane)"
                target.Label2 = mate["label"]
            target.Detach1 = target.Detach2 = True
            target.Reference1, target.Reference2 = rod.reference(plane), head.reference(centre.element)
            require(UtilsAssembly.getObject(target.Reference1).TypeId == "PartDesign::Plane",
                    f"{mate['name']}: missing plane through the rod bore")
            datum = UtilsAssembly.getGlobalPlacement(target.Reference1)
            point = UtilsAssembly.getGlobalPlacement(target.Reference2).Base
            residual = datum.inverse().multVec(point).z
            require(abs(residual) < 1e-5, f"{mate['name']}: sphere centre differs from the native bore")
            target.Placement1, target.Placement2 = P(V(0, 0, residual), R()), P()
            if App.GuiUp:
                JointObject.ViewProviderJoint(target.ViewObject)
            target.Visibility = False
        return joint
    for side, (operand, frame, role, world) in enumerate(zip(mate["operands"], frames, roles, locations), 1):
        path = current_path(operand["path"])
        if missing_arm_reference(operand):
            # Two old selectors name a deleted arm occurrence (-2). The assembly
            # connector is present, in the saved arm frame. Do not select a face
            # on its differently placed replacement (-3).
            inst = paths[path[:1]]
            ref = inst.reference("")
            source_property(joint, "SourceReference"+str(side), "/".join(operand["path"]))
            parent = inst.placement
        else:
            inst = paths[path]
            geometry = transformed(frame, inst.placement.inverse())
            mount = mounting_element(geometries[inst.object], geometry, role)
            require(mount is not None, f"{mate['name']}: missing {role} on {'/'.join(path)}")
            ref = inst.reference(mount.element)
            require(ref[0].getSubObject(ref[1][0]) is not None, f"{mate['name']}: unresolved {ref[1][0]}")
            parent = UtilsAssembly.getGlobalPlacement(ref)
            if path != tuple(operand["path"]):
                source_property(joint, "SourceReference"+str(side), "/".join(operand["path"]))
        obj = UtilsAssembly.getObject(ref)
        if obj is not None and obj.TypeId == "PartDesign::Plane":
            # A datum face is unbounded, so FreeCAD cannot use its centroid.
            # Its own XY frame is the mounting plane and follows the datum.
            setattr(joint, f"Detach{side}", True)
            setattr(joint, f"Reference{side}", ref)
            setattr(joint, f"Placement{side}", parent.inverse() * world)
        else:
            try:
                raw = UtilsAssembly.findPlacement(ref, joint_type == "Distance")
            except (ValueError, RuntimeError) as error:
                raise ValueError(f"{mate['name']} on {ref[0].Label}.{ref[1][0]}: {error}") from error
            setattr(joint, f"Reference{side}", ref)
            setattr(joint, f"Offset{side}", raw.inverse() * parent.inverse() * world)
    if App.GuiUp:
        JointObject.ViewProviderJoint(joint.ViewObject)
    joint.Visibility = False
    return joint


def geometric_references(source, paths):
    result = {}
    for mate in source["mates"]:
        for ref in mate["operands"]:
            if missing_arm_reference(ref):
                continue
            obj = paths[current_path(ref["path"])].object
            if obj not in result:
                result[obj] = mounting_geometry(obj)
    return result


def robot_mates(assembly, source, paths):
    group = assembly.newObject("Assembly::JointGroup", "Joints")
    for name in source["fixed"]:
        link = paths[(name,)].root
        ground = group.newObject("App::FeaturePython", "GroundJoint")
        JointObject.GroundedJoint(ground, link)
        if App.GuiUp:
            JointObject.ViewProviderGroundedJoint(ground.ViewObject)
        ground.Label = "Ground " + link.Label
        ground.Visibility = False
    geometries = geometric_references(source, paths)
    for mate in source["mates"]:
        frames = resolved_operands(mate, source, paths, geometries)
        robot_joint(group, mate, frames, paths, geometries)
    # FreeCAD's solver only follows native joints. Hardware mated to a
    # mirrored part must follow the evaluated mirror as its seed moves.
    constrained = {op["path"][0] for m in source["mates"] for op in m["operands"]}
    chest = paths[tuple(source["mirror_supports"][0]["path"][:1])].root
    for feature in source["features"]:
        for member in feature["members"]:
            if member["name"] not in constrained:
                continue
            require(feature["kind"] == "Mirror", f"{member['name']}: expected a mirrored support")
            seed = paths[(member["seed"],)].root
            copy = paths[(member["name"],)].root
            mirror = assembly.Document.getObject("MirrorPattern" + str(feature["number"]))
            relation = group.newObject("App::FeaturePython", "MirrorRelation")
            JointObject.Joint(relation, JointObject.JointTypes.index("Fixed"))
            relation.Label = f"{mirror.Label} · {copy.Label}"
            relation.Detach1 = relation.Detach2 = True
            relation.Reference1, relation.Reference2 = (chest, ["", ""]), (copy, ["", ""])
            relation.setExpression("Placement1", f"create(<<placement>>; minvert({chest.Name}.Placement.Matrix) * "
                                   f"{mirror.Name}.Plane.Reflection * {seed.Name}.Placement.Matrix * {copy.Name}.MirrorTransform)")
            if App.GuiUp:
                JointObject.ViewProviderJoint(relation.ViewObject)
            relation.Visibility = False
    assembly.Document.recompute()


def build_robot(assembly, source, index, library, directory):
    from robot_connections import make_mounts

    links = root_links(assembly, source, index, library, directory)
    paths = component_paths(source, links, index, set_visibility=True)
    component_patterns(assembly, source, links, paths)
    robot_mates(assembly, source, paths)
    make_mounts(assembly.Document.Joints)


def selected_surface(ref):
    shape = ref[0].getSubObject(ref[1][0])
    if shape.ShapeType == "Vertex":
        return Surface("", "point", shape.Point, Z, 0, shape.Point)
    if shape.ShapeType == "Edge":
        curve = shape.Curve
        if isinstance(curve, Part.Line):
            return Surface("", "line", curve.Location, curve.Direction, 0, curve.Location)
        if isinstance(curve, Part.Circle):
            return Surface("", "circle", curve.Center, curve.Axis, curve.Radius, curve.Center)
    if shape.ShapeType == "Face":
        face = shape.Surface
        if isinstance(face, Part.Plane):
            return Surface("", "plane", face.Position, face.Axis, 0, face.Position)
        if isinstance(face, Part.Cylinder):
            return Surface("", "cylinder", face.Center, face.Axis, face.Radius, face.Center)
        if isinstance(face, Part.Cone):
            return Surface("", "cone", face.Apex, face.Axis, 0, face.Apex)
    raise ValueError(f"{ref[0].Label}: unsupported mounting element {ref[1][0]}")


def check_robot_mates(doc, source, paths):
    from robot_connections import describe

    by_label = {}
    for joint in doc.Joints.Group:
        if hasattr(joint, "JointType") and joint.Label2:
            by_label.setdefault(joint.Label2, []).append(joint)
    require(by_label.keys() == {m["label"] for m in source["mates"]}, "Source mate list differs")
    geometry = geometric_references(source, paths)
    for mate in source["mates"]:
        frames = resolved_operands(mate, source, paths, geometry)
        kind, roles = mate_roles(mate, frames)
        expected, distance = joint_frames(mate, frames, roles, kind)
        joints = by_label[mate["label"]]
        require(len(joints) == (2 if "point" in roles else 1), f"{mate['name']}: joint count differs")
        bore_normals = []
        for joint in joints:
            require(joint.JointType == kind, f"{joint.Label}: mate type differs")
            connectors = describe(joint).frames
            if kind == "Distance":
                require(abs(joint.Distance.Value-distance) < 1e-7, f"{joint.Label}: distance differs")
            for i, (op, frame, role, target) in enumerate(zip(mate["operands"], frames, roles, expected), 1):
                ref = getattr(joint, f"Reference{i}")
                path = current_path(op["path"])
                require(ref[0] == paths[path[:1]].root, f"{joint.Label}: wrong occurrence")
                if missing_arm_reference(op):
                    require(ref[1][0] == "" and getattr(joint, f"SourceReference{i}") == "/".join(op["path"]),
                            f"{joint.Label}: saved arm reference differs")
                else:
                    require(ref[1][0].startswith(paths[path].prefix), f"{joint.Label}: wrong nested occurrence")
                    actual = selected_surface(ref)
                    if "point" in roles:
                        if role == "line":
                            require(actual.kind == "plane" and abs(actual.direction.dot(frame.direction)) < 1e-6
                                    and abs((frame.point-actual.point).dot(actual.direction)) < 0.002,
                                    f"{joint.Label}: datum plane misses the rod bore")
                            bore_normals.append(actual.direction)
                        else:
                            require(actual.kind == "point" and (actual.point-frame.point).Length < 0.002,
                                    f"{joint.Label}: spherical centre differs")
                        continue
                    if role == "plane":
                        require(actual.kind == "plane" and same_plane(actual, frame), f"{joint.Label}: wrong face")
                    else:
                        require(actual.kind != "plane" and same_axis(actual, frame), f"{joint.Label}: wrong axis")
                connector = connectors[i-1]
                require((connector.Base-target.Base).Length < 1e-5
                        and connector.Rotation.multVec(Z).dot(target.Rotation.multVec(Z)) > 1-1e-9,
                        f"{joint.Label}: connector differs from the SolidWorks frame")
        if bore_normals:
            require(abs(bore_normals[0].dot(bore_normals[1])) < 1e-6, f"{mate['name']}: bore planes are parallel")


def compare_robot(assembly, source, index, library, directory):
    doc = assembly.Document
    require(assembly.SourceConfiguration == source["config"], "Robot configuration differs")
    links = {o.SourceOccurrence: o for o in assembly.Group if "SourceOccurrence" in o.PropertiesList}
    occurrences = source["models"][source["root"]]["occurrences"]
    require(len(links) == len(occurrences), "Robot occurrence count differs")
    for occ in occurrences:
        link = links[occ["name"]]
        model = source["models"][occ["model"]]
        require(link.SourceConfiguration == occ["config"], f"{link.Label}: wrong active configuration")
        expected, number = library_object(model, index, library, directory)
        require(link.LinkedObject == expected, f"{link.Label}: link does not point to {number}")
        if not model["part"]:
            require(link.TypeId == "Assembly::AssemblyLink" and link.Rigid, f"{link.Label}: invalid subassembly")
    paths = component_paths(source, links, index)
    for inst in paths.values():
        number = index.get(inst.filename.casefold())
        if number:
            require(inst.object.PartNumber == number and Path(inst.object.Document.FileName).resolve() == library[number],
                    f"{inst.filename}: wrong linked library file")
    ground = {g.ObjectToGround.SourceOccurrence for g in doc.Joints.Group if hasattr(g, "ObjectToGround")}
    require(ground == set(source["fixed"]), "Robot grounded occurrences differ")
    check_robot_mates(doc, source, paths)
    from check_robot_joints import check_connections, check_motion_space
    check_connections(doc.Joints)
    check_motion_space(doc.Joints)

    features = {o.Label2: o for o in doc.ComponentPatterns.Group if "Pattern" in o.Name}
    require(features.keys() == {f["name"] for f in source["features"]}, "Robot pattern list differs")
    patterned = set()
    mated = {o["path"][0] for m in source["mates"] for o in m["operands"]}
    driven = {j.Reference2[0]: j for j in doc.Joints.Group if j.Name.startswith("MirrorRelation")}
    for feature in source["features"]:
        obj = features[feature["name"]]
        for member in feature["members"]:
            copy, seed = links[member["name"]], links[member["seed"]]
            patterned.add(copy)
            expr, = copy.ExpressionEngine
            require(seed.Name+".Placement" in expr[1] and obj.Name+"." in expr[1], f"{copy.Label}: wrong pattern seed")
            if feature["kind"] == "Mirror":
                require(obj.Plane == doc.MirrorPlane, f"{copy.Label}: wrong mirror plane")
                if member["name"] in mated:
                    relation = driven.pop(copy)
                    require(not relation.Suppressed and seed in relation.OutList and obj in relation.OutList,
                            f"{copy.Label}: solver connection does not follow its mirror")
            else:
                support = paths[tuple(feature["support"])]
                require(obj.SupportFrame.isSame(support.placement, 1e-5), f"{obj.Label}: wrong support")
    require(not driven and patterned == {link for link in links.values() if link.ExpressionEngine},
            "Robot pattern membership differs")
    print(f"Compared robot geometry: {len(paths)} occurrences, {len(source['mates'])} mates, "
          f"{len(patterned)} pattern instances", flush=True)
