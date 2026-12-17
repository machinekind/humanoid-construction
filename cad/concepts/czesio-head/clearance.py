"""Check the native head, selected moving clearances and the recessed yaw installation."""

import sys
from itertools import combinations
from pathlib import Path

CAD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CAD.parent / "tools"))
from check_parts import App, freecad_module

freecad_module("AssemblyApp")
freecad_module("JointObject")
from placement import V, frames


def neutral(doc):
    """Check the linked parts, seated screws and the neutral Ethernet route."""
    solids = {}
    for name in frames(0, 0, 0):
        group = doc.getObject(name)
        for link in group.Group:
            if link.TypeId == "App::Link":
                shape = link.Shape.copy()
                shape.Placement = group.Placement * shape.Placement
                solids[link.Name] = shape
    links = len(solids)
    for item in doc.Wiring.Group:
        shape = item.Shape.copy()
        shape.Placement = doc.Wiring.Placement * shape.Placement
        solids[item.Name] = shape
    entry = solids["TorsoEntry"]
    if entry.distToShape(solids["EthernetLoop"])[0] > 1e-5:
        raise ValueError("The fixed Ethernet bend is detached from the service loop")
    gap = entry.distToShape(solids["BridgePlate"])[0]
    print(f"Ethernet entry to bridge {gap:.2f} mm")
    if gap <= 1e-5:
        raise ValueError("The Ethernet entry touches the bridge")
    for a, b in combinations(solids, 2):
        s, t = solids[a], solids[b]
        if not s.BoundBox.intersect(t.BoundBox):
            continue
        overlap = s.BoundBox.united(t.BoundBox)
        if any(
            getattr(s.BoundBox, k) + getattr(t.BoundBox, k) - getattr(overlap, k) < 1e-5
            for k in ("XLength", "YLength", "ZLength")
        ):
            continue
        volume = sum(abs(k.Volume) for k in s.common(t).Solids)
        if volume > 0.001:
            raise ValueError(f"{a} intersects {b} by {volume:g} mm³")
    print(f"Neutral solid check on {links} links and {len(solids) - links} wiring solids")


def torso(doc):
    chest = App.openDocument(str(CAD / "assemblies/czesio/Chest.FCStd"))
    try:
        # The eight low heads engage the rail threads and are excluded here.
        below = [
            o.Shape
            for o in doc.Bridge.Group
            if o.TypeId == "App::Link"
            and o.Shape.BoundBox.ZMin < -0.01
            and not o.LinkedObject.PartNumber.startswith("LowHead-")
        ]
        for component in (
            chest.Component001,
            chest.Component009,
            chest.Component007,
            chest.Component008,
            chest.Controls,
            chest.Component015,
        ):
            ref = component.Shape.copy()
            ref.translate(V(0, 0, -237.17586101649))
            gap = min(ref.distToShape(s)[0] for s in below)
            print(f"Recess to {component.Label} {gap:.2f} mm")
            assert gap > 2
    finally:
        App.closeDocument(chest.Name)


if __name__ == "__main__":
    head = App.openDocument(str(CAD / "assemblies/Head.FCStd"))
    try:
        neutral(head)
        torso(head)
    finally:
        App.closeDocument(head.Name)
