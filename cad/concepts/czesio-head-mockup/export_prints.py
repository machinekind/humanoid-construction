"""Export the six parts and two printer-independent 3MF plates, in millimetres."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from mockup import (
    M2,
    M2_POCKET,
    M3,
    M3_POCKET,
    M4,
    App,
    V,
    X,
    Y,
    Z,
    box,
    cross_hole,
    cylinder,
    prints,
    rear_pocket,
)

HERE = Path(__file__).resolve().parent
R = App.Rotation
# Plate centres are measured from the front left corner of a 250 x 210 mm bed.
LAYOUT = {
    "01-Mount": [
        ("Pedestal", R(), 90, 153),
        ("Carrier", R(Z, X, Y, "XYZ"), 90, 52),
        ("Visor", R(Y, 90), 205, 105),
    ],
    "02-Shell": [
        ("Crown", R(Z, 90) * R(X, 180), 91, 73),
        ("LeftCheek", R(X, -90), 91, 171),
        ("RightCheek", R(Z, 90) * R(X, 90), 211, 105),
    ],
}


def on_bed(shape, rotation, x, y):
    import MeshPart

    part = shape.copy()
    part.Placement = App.Placement(V(), rotation) * part.Placement
    bounds = part.optimalBoundingBox(False)
    part.translate(V(x - bounds.Center.x, y - bounds.Center.y, -bounds.ZMin))
    mesh = MeshPart.meshFromShape(
        Shape=part, LinearDeflection=0.035, AngularDeflection=0.22, Relative=False
    )
    if not mesh.isSolid() or abs(mesh.Volume / shape.Volume - 1) > 0.001:
        raise ValueError(f"Bad mesh at {x}, {y}")
    return mesh


def write_plate(path, parts):
    """3MF Core, independent model objects, no embedded printer or G-code."""
    objects, items = [], []
    for i, (name, mesh) in enumerate(parts.items(), 1):
        points, facets = mesh.Topology
        vertices = "".join(
            f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in points
        )
        triangles = "".join(
            f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in facets
        )
        objects.append(
            f'<object id="{i}" type="model" name="{name}"><mesh><vertices>{vertices}</vertices>'
            f"<triangles>{triangles}</triangles></mesh></object>"
        )
        items.append(f'<item objectid="{i}"/>')
    with ZipFile(path, "w") as archive:

        def add(name, xml):
            archive.writestr(
                ZipInfo(name),
                '<?xml version="1.0" encoding="UTF-8"?>' + xml,
                ZIP_DEFLATED,
            )

        add(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        )
        add(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="r1" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        )
        add(
            "3D/3dmodel.model",
            '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f"<resources>{''.join(objects)}</resources><build>{''.join(items)}</build></model>",
        )


def fit_gauge():
    """Optional test of the actual rear pockets, transverse seat and rail bore."""
    strip = box(32, 38, -22, 22, -6, 6)
    for y, bore, pocket in [(-17, M2, M2_POCKET), (-7, M3, M3_POCKET)]:
        strip = strip.cut(rear_pocket(y, 0, bore, pocket))
        strip = strip.cut(cylinder(bore, (31, y, 0), X, 8))
    strip = strip.cut(cylinder(M4, (31, 4, 0), X, 8))
    strip = strip.fuse(box(38, 48, 14, 22, -6, 6))
    strip = strip.cut(cross_hole(V(42, 22, 0), -Y, X))
    return on_bed(strip.removeSplitter(), R(Z, X, Y, "XYZ"), 125, 105)


def export(folder):
    folder.mkdir(exist_ok=True, parents=True)
    shapes = prints()
    for plate, layout in LAYOUT.items():
        parts = {}
        for name, rotation, x, y in layout:
            mesh = on_bed(shapes[name], rotation, x, y)
            mesh.write(str(folder / (name + ".stl")))
            parts[name] = mesh
        write_plate(folder / (plate + ".3mf"), parts)


if __name__ == "__main__":
    export(HERE / "print")
    fit_gauge().write(str(HERE / "Fit-Gauge.stl"))
