"""Fit the display meshes from RoboParty's panel parts to the Czesio controls."""

import hashlib
import sys
from pathlib import Path
from urllib.request import urlopen

import FreeCAD as App
import Mesh


SOURCE = "https://github.com/Roboparty/roboto_origin/blob/"
DIGESTS = {
    "GX16-Envelope": "e85a9b4acce6af3fd078c6169afaf02c31939e6baec8dc52c96f22788eaca6b0",
    "LB16A-Envelope": "14082a7e5e7551eba5f70e9ab1d489791fba89cc45aa8583eb499b25fcddcde3",
    "LB22SA2M1-Envelope": "88cbf44d87fda7db53e689e76ab23b2403ac78e22e662649aef9d020a49f6afe",
}
STEEL = (0.73, 0.75, 0.77)
BLACK = (0.09, 0.095, 0.105)
V, P, R = App.Vector, App.Placement, App.Rotation


def read_panel_part(link, load_mesh):
    part = link.LinkedObject
    if not part.Reference.startswith(SOURCE):
        raise ValueError(f"Unknown panel part source for {part.PartNumber}")
    url = part.Reference.replace(SOURCE, "https://raw.githubusercontent.com/Roboparty/roboto_origin/")
    App.Console.PrintMessage(f"Reading {url}\n")
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != DIGESTS[part.PartNumber]:
        raise ValueError(f"Unexpected revision of {url}")
    return load_mesh(url.rsplit("/", 1)[1], data)


def display(link, mesh, name, colour, seat):
    part = link.LinkedObject
    obj = link.getParentGeoFeatureGroup().newObject("Mesh::Feature", "PanelMesh")
    obj.Label = f"{part.PartNumber.removesuffix('-Envelope')} · {name}"
    obj.Mesh = mesh
    obj.addProperty("App::PropertyString", "Reference", "Source").Reference = part.Reference
    obj.addProperty("App::PropertyString", "SourceSHA256", "Source").SourceSHA256 = DIGESTS[part.PartNumber]
    obj.addProperty("App::PropertyPlacement", "Seat", "Mounting").Seat = seat
    obj.setExpression("Placement", f"{link.Name}.Placement * Seat")
    obj.ViewObject.DisplayMode = "Shaded"
    obj.ViewObject.Lighting = "Two side"
    obj.ViewObject.ShapeColor = colour


def fit_socket(link, mesh, seat):
    # The source GX16 has four pins. Reuse an original pin three times on
    # the same 7 mm pitch circle, clocked as on the photographed connector.
    shell, nut, *pins, insert = sorted(mesh.getSeparateComponents(), key=lambda m: -m.CountFacets)
    if len(pins) != 4 or any(abs(p.BoundBox.YLength - 19.5) > 0.01 for p in pins):
        raise ValueError("Cannot identify the GX16 contacts")
    pin = pins[0]
    shell.addMesh(nut)
    display(link, shell, "threaded shell and nut", STEEL, seat)
    display(link, insert, "insulator", BLACK, seat)
    centre = pin.BoundBox.Center
    shift = P(V(3.5 - centre.x, 0, -centre.z), R())
    for i in range(3):
        turn = P(V(), R(V(0, 1, 0), i * 120))
        display(link, pin, f"contact {i + 1}", (0.84, 0.69, 0.41), seat * turn * shift)


def fit_panel(doc, reader):
    sys.path.insert(0, str(Path(reader).resolve() / "src"))
    try:
        from sldprt.readers import load_mesh
    finally:
        sys.path.pop(0)
    links = {link.LinkedObject.PartNumber: link for link in doc.Controls.Group
             if link.TypeId == "App::Link"}
    for number in DIGESTS:
        link = links[number]
        data = read_panel_part(link, load_mesh)
        # The library envelopes use the lower corner of the source mesh as origin.
        corner = V(*(min(axis) for axis in zip(*data.vertices)))
        seat = P(-corner, R())
        if number == "LB22SA2M1-Envelope":
            # The red cap starts at Z = 71.18 mm in the supplier frame.
            body, cap = [], []
            for triangle in data.triangles:
                points = [data.vertices[i] for i in triangle]
                (cap if min(p[2] for p in points) > 71 else body).extend(points)
            display(link, Mesh.Mesh(body), "switch body", BLACK, seat)
            display(link, Mesh.Mesh(cap), "stop button", (0.77, 0.075, 0.085), seat)
        else:
            mesh = Mesh.Mesh([data.vertices[i] for triangle in data.triangles for i in triangle])
            if number == "GX16-Envelope":
                fit_socket(link, mesh, seat)
            else:
                display(link, mesh, "power switch", STEEL, seat)
        link.Visibility = False

    # Preserve the markings on the stop button and the mounting solids.
    for obj in (doc.SocketBezel, doc.SocketInsert, doc.Contacts, doc.KeyRing,
                doc.KeySeal, doc.KeyCap, doc.ButtonRim):
        doc.removeObject(obj.Name)
