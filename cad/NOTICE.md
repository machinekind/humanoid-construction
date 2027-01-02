# Hardware source and modifications

RoboParty ROBOTO_ORIGIN hardware design © 2025–2026 RoboParty.
The FreeCAD and SolidCraft versions of RoboParty designs in this library are licensed under
[CERN-OHL-W-2.0](LICENSES/CERN-OHL-W-2.0.txt).

- Original source location: <https://github.com/Roboparty/rpo_hardware>
- Mechanical source revision: [roboto_origin at d94afba45ef029c5f77a268751ee638cc64c84d0](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0).
- Modified source location: <https://github.com/machinekind/humanoid-construction>
- Modification, 2026-12-07: individual parts converted to FreeCAD and
  simplified component models created.
- Modification, 2026-12-08: the chest, both arm assemblies, the positioning
  layout and the populated RBE board converted to FreeCAD.
- Modification, 2026-12-08: the full robot assembly converted to FreeCAD, in
  its saved SolidWorks position.
- Modification, 2026-12-08: the drawings of the CNC parts converted to
  FreeCAD.
- On 2026-12-12 the robot was rebuilt as jointed FreeCAD assemblies with
  separate actuator outputs, articulated bearings and a revised arm link
  drawing. The V4 adapter is a separate reference. The RBE model uses the
  [V2.0 production files](https://github.com/Roboparty/roboto_origin/tree/b5a13ed250d2a2da4342c362cc8519c5bb75a97f/V2.0/roboto_origin_pcb)
  for drill and component positions.
- On 2026-12-12 the FreeCAD parts, fixtures and assemblies gained mounting
  datums and upright working axes. The CNC drawing links restore the
  original projection frames.
- On 2026-12-12 the working assembly gained revised screw seats, panel
  fittings, a retaining key recess in the printed carrier, RBE board
  mounts and corrected connector placements. CNC title fields now
  reflect the linked parts and installed quantities.
- On 2026-12-16 the [Czesio assembly](assemblies/Czesio.FCStd) was
  added with its own pose, torso fittings, drive details, wiring and
  markings based on the physical build.
- The SolidCraft conversion started on 2026-12-22.

RoboParty's [licence map](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/LICENSES.md)
and [third-party notices](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/THIRD_PARTY_NOTICES.md)
separate its own designs from supplier models. The simplified component
models in this library use independently built geometry, and each names the
reference for its dimensions. CERN-OHL-W-2.0 also covers these simplified
models. The populated board combines package models imported from the original
assembly with simplified envelopes. Suppliers keep the rights to their own drawings
and models. Product names identify the component that a model represents.

## Czesio markings

The [chest](assemblies/czesio/Chest.FCStd) and
[right arm](assemblies/czesio/Right-Arm.FCStd) store the artwork as curves.
Select a mark to see the source filename and SHA-256. The marks belong to
their respective owners.

- The university badge uses `logoPWr_PL_pion_biale.pdf` from the 22 May 2026
  [Wrocław University of Science and Technology logo pack](https://pwr.edu.pl/kontakt/logotyp).
  The university requires permission to use its mark.
- The department emblem follows the light areas of the
  [Department of Artificial Intelligence icon](https://ai.pwr.edu.pl/images/icon.png).
  The two-line caption is typeset separately.
- The [Machinekind](https://machinekind.ai/) brand kit from August 2026
  supplied `lockup-pionowy-white.svg` for the chest and
  `lockup-pionowy-ink.svg` for the cylindrical arm label.

## Library components

The [fastener bodies](components/README.md#fasteners) were generated on
2026-12-12 with [FreeCAD Fasteners 0.6.04](https://github.com/shaise/FreeCAD_FastenersWB/tree/101c030a2d86cd9481f981e7efb92a7313135356).
The workbench is [LGPL-2.1-or-later](https://github.com/shaise/FreeCAD_FastenersWB/blob/101c030a2d86cd9481f981e7efb92a7313135356/package.xml).
The M3 board nuts use its ISO 4032 profile with a removable nominal bore.
The library distributes the resulting standard hardware geometry and
FreeCAD features under [CERN-OHL-W-2.0](LICENSES/CERN-OHL-W-2.0.txt).
The documents contain no workbench code.

On 2026-12-16 the same workbench supplied Czesio's ISO 7089 M4
washers, ISO 7093-1 M4 washers and ISO 4032 M4 nuts.

The [cable tie](components/fasteners/Cable-Tie-2.5x100.FCStd) uses Chris Palmer's
[NopSCADlib small_ziptie](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/vitamins/zipties.scad).
OpenSCAD 2021.01 generated seven loop diameters with the library's
[ziptie module](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/vitamins/ziptie.scad)
(GPL-3.0-or-later). Each body records the call and the SHA-256 of the
imported mesh. All seven represent the same 2.5 × 100 mm stock.

The [AXK6085](components/bearings/AXK6085.FCStd) solid is **AXK6085** by
CADENAS, supplied by [HVH Industrial for Koyo](https://hvhindustrial.com/product/35148).
The [STEP file](https://hvhindustrial.com/cad_files/AXK6085.stp) dated
2026-06-25 specifies [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/).
The FreeCAD file preserves the supplied solid and places it on the library
axis. Keep this attribution with redistributed copies. The licence does
not permit distributing an adapted bearing. The source SHA-256 is stored
on the body.

The [waist bearing](components/bearings/Bearing-130x165x18.FCStd) uses
the [BOLTSFC single-row radial bearing generator](https://github.com/boltsparts/BOLTSFC/blob/fab82338f1f6eb24813c8db9b4ed8698ff3e21d7/BOLTS/freecad/bearings/bearings.py)
with the kit's 130 × 165 × 18 mm dimensions and an open
[6826 profile](https://www.nsk.com/engineering/6826-apn.html). The generator
is LGPL-2.1-or-later. The generated FreeCAD geometry, with the raceway
shoulders cleared 0.01 mm beyond the ball sweep, is distributed under
CERN-OHL-W-2.0. The rolling elements and internal clearance are schematic.

## Local supplier references

The [import macro](components/README.md#local-supplier-models) reads the
following models directly from the suppliers. No redistribution grant was
identified for these STEP files. Keep the imports local. Each generated
document records the source URL, revision and SHA-256 on its top-level part.

| Component | Source and revision |
| --- | --- |
| DM-J3507-2EC | [Damiao output and housing](https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/models/3d/DM-J3507-2EC-3D-20261212.stp), dated 2026-12-12 |
| OAK 4 D Wide | [Luxonis common OAK 4 D enclosure](https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK4-D/260430_OAK4-D-ALL_CCMS_ENCLOSURE.step), exported 2026-04-30 |
| RDK X5 | [D-Robotics LPDDR4 4266 MHz V1.0 PCB](https://archive.d-robotics.cc/downloads/hardware/rdk_x5/RDK_X5_LPDDR4_4266MHz_V1P0_pcb.stp), exported 2024-09-05 |
| DM-J4340P-2EC | [Damiao V1.1](https://github.com/dmBots/DM-J4340P-2EC/blob/98a29a9df67c83512795f8bb9ca2bdd2423f66dd/models/3d/DM-J4340P-2EC-V1.1_3d_20260228_1.stp), dated 2026-02-28 |
| DM-J10010L-2EC | [Damiao 0730_1](https://github.com/dmBots/DM-J10010L-2EC/blob/8cb9a8878504b0ef120d860c2606ef676dc93e66/models/3d/dm-j10010l-0730_1.STEP), exported 2024-07-30 |

The [local Czesio assembly](assemblies/README.md#local-supplier-detail)
can also use the display meshes from the
[RoboParty SolidWorks project](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/01_SW_Project/roboto_origin_2.0).
The switches come from `LB16A-P11-E+DY(单色).SLDPRT` and `LB22SA2M1-M10.SLDPRT`.
The socket reuses the shell, nut, insulator and a contact from `GX16.SLDPRT`
with three contacts in the observed pattern. The source has four.
Each mesh records its source URL and SHA-256. Keep these supplier meshes
with the local imports.
