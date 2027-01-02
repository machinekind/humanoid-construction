# Hardware source and modifications

RoboParty ROBOTO_ORIGIN hardware design © 2025–2026 RoboParty.
The SolidCraft versions of RoboParty designs in this library are licensed under
[CERN-OHL-W-2.0](LICENSES/CERN-OHL-W-2.0.txt).

- Original source location: <https://github.com/Roboparty/rpo_hardware>
- Mechanical design of [RoboParty ROBOTO_ORIGIN V2.0](https://github.com/Roboparty/roboto_origin/tree/main/modules/rpo_hardware/V2.0).
- Modified source location: <https://github.com/machinekind/humanoid-construction>
- On 2026-12-07 and 2026-12-08 the original parts, robot assemblies and
  drawings were converted from the SolidWorks and manufacturing sources.
  Purchased components were simplified for assembly work.
- On 2026-12-12 the robot gained articulated subassemblies, drive outputs,
  bearing interfaces, calibration fixtures and revised mounting details.
  The RBE board uses the [production files](https://github.com/Roboparty/roboto_origin/tree/main/modules/rpo_hardware/V2.0/roboto_origin_pcb)
  for drill and component positions.
- On 2026-12-16 the [Czesio assembly](robots/Czesio.scasm) added the
  torso fittings, drive details, wiring and markings of the physical build.
- The SolidCraft conversion started on 2026-12-22. On 2027-01-02 the robot
  assemblies were separated from the head designs. The calibration pin was
  rebuilt from a turned section and mounting patterns were reconstructed
  from the machining solids. The [source index](solidworks-index.csv) maps
  the original filenames to part numbers.

RoboParty's [licence map](https://github.com/Roboparty/roboto_origin/blob/main/modules/rpo_hardware/LICENSES.md)
and [third-party notices](https://github.com/Roboparty/roboto_origin/blob/main/modules/rpo_hardware/THIRD_PARTY_NOTICES.md)
separate its own designs from supplier models. The simplified component
models in this library use independently built geometry, and each names the
reference for its dimensions. CERN-OHL-W-2.0 also covers these simplified
models. The populated board combines package models imported from the original
assembly with simplified envelopes. Suppliers keep the rights to their own drawings
and models. Product names identify the component that a model represents.

## Czesio markings

The [chest](assemblies/torso/Czesio-Torso.scasm) and
[right arm](assemblies/arms/Czesio-Right-Arm.scasm) embed the markings as
meshes. The marks belong to their respective owners.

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

The [fastener bodies](components/fasteners/) were generated on
2026-12-12 with [FreeCAD Fasteners 0.6.04](https://github.com/shaise/FreeCAD_FastenersWB/tree/V0.6.04-beta).
The workbench is [LGPL-2.1-or-later](https://github.com/shaise/FreeCAD_FastenersWB/blob/V0.6.04-beta/package.xml).
The M3 board nuts use its ISO 4032 profile with a removable nominal bore.
The library distributes the resulting standard hardware geometry under [CERN-OHL-W-2.0](LICENSES/CERN-OHL-W-2.0.txt).
The documents contain no workbench code.

On 2026-12-16 the same workbench supplied Czesio's ISO 7089 M4
washers, ISO 7093-1 M4 washers and ISO 4032 M4 nuts.

The [cable tie](components/fasteners/Cable-Tie-2.5x100.scprt) uses Chris Palmer's
[NopSCADlib small_ziptie](https://github.com/nophead/NopSCADlib/blob/master/vitamins/zipties.scad).
OpenSCAD 2021.01 generated seven loop diameters with the library's
[ziptie module](https://github.com/nophead/NopSCADlib/blob/master/vitamins/ziptie.scad)
(GPL-3.0-or-later). All seven represent the same 2.5 × 100 mm stock.

The [AXK6085](components/bearings/AXK6085.scprt) solid is **AXK6085** by
CADENAS, supplied by [HVH Industrial for Koyo](https://hvhindustrial.com/product/35148).
The [STEP file](https://hvhindustrial.com/cad_files/AXK6085.stp) dated
2026-06-25 specifies [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/).
The CAD file preserves the supplied solid and places it on the library
axis. Keep this attribution with redistributed copies. The licence does
not permit distributing an adapted bearing. The source SHA-256 is stored
in the part metadata.

The [waist bearing](components/bearings/Bearing-130x165x18.scprt) uses
the [BOLTSFC single-row radial bearing generator](https://github.com/boltsparts/BOLTSFC/blob/main/BOLTS/freecad/bearings/bearings.py)
with the kit's 130 × 165 × 18 mm dimensions and an open
[6826 profile](https://www.nsk.com/engineering/6826-apn.html). The generator
is LGPL-2.1-or-later. The generated geometry, with the raceway
shoulders cleared 0.01 mm beyond the ball sweep, is distributed under
CERN-OHL-W-2.0. The rolling elements and internal clearance are schematic.

## Supplier references

The motor envelopes use the mounting dimensions of the following Damiao
models. The vendor STEP files are excluded from redistribution.

| Component | Source and revision |
| --- | --- |
| DM-J4340P-2EC | [Damiao](https://github.com/dmBots/DM-J4340P-2EC) `DM-J4340P-2EC-V1.1_3d_20260228_1.stp`, dated 2026-02-28 |
| DM-J10010L-2EC | [Damiao](https://github.com/dmBots/DM-J10010L-2EC) `dm-j10010l-0730_1.STEP`, exported 2024-07-30 |
