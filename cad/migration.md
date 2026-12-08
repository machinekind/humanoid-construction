# Migration from RoboParty ROBOTO_ORIGIN V2.0

The models in this library were converted from RoboParty's SolidWorks and
STEP files, at the revision in the [hardware notice](NOTICE.md). This page
explains how to choose a model, change it and check the result.

## Choosing a model

RoboParty's design files and production files do not always agree, so some
parts have more than one model. The suffix of the part number tells them
apart.

| Part number | What the model is | When to use it |
| --- | --- | --- |
| No suffix, as in `RB000155_01` | The part as released for manufacturing. The CNC parts come from the STEP files in `A2_cnc_atom01_送加`. | You work from a RoboParty drawing. The part number is the drawing number. |
| `-design` | The part as drawn in the SolidWorks project. It is kept only where it differs from the released part. `Ankle-Roll-design` is the design variant of `RB000163_01`. | You need a fit or a position from the SolidWorks assembly. |
| `-mirror` | A mirrored arm link from the SolidWorks project. The suffix is ours. RoboParty has no production files for mirrored links: the CNC bill of materials (BOM) has one entry for each arm link, and the drawings of arm links 1–4 each call for four pieces. `RB000155_01-mirror` mirrors the `-design` variant. | As for `-design`. There is no drawing to order these parts from. |

If you start from a filename in the SolidWorks project, the
[cross-reference](solidworks-index.csv) gives the local part number. Its
`relationship` column says how the model relates to the file: for example, a
simplified model replaces a purchased component. This hand-maintained table
covers the folder `01_SW_Project/roboto_origin_2.0`. For purchased
components, see the [mounting references](components/README.md).

The models do not show threads or tolerances. The
[FreeCAD drawings](drawings/README.md) show them for the 27 CNC parts that
RoboParty drew. To order a CNC part, use RoboParty's
[CNC production package](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/02_Manufacturing/CNC_Machining).
Its drawing gives threads and tolerances, and its BOM gives material, finish
and quantity. Two entries need attention:

- `RB000152_02` (arm link 1): the BOM lists two pieces and the drawing four.
  Confirm the quantity before you order.
- `RB000165_01` (sole plate): it has a drawing but no BOM entry.

The arm screws also need attention. Each arm assembly has 30 screws that
SolidWorks names M3×16, but their modelled shank is 14 mm long, so the
assemblies use `SHCS-M3x14`. The kit parts list (V1.1.3, in RoboParty's
[mechanical documentation](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs))
has 80 M3×16 screws and no M3×14. `SHCS-M3x16` is the model of the kit size.
Confirm the length before you order.

## Adapting a part

Git cannot merge `.FCStd` files. If two people change the same model, one of
them must redo the work, so agree with the team before you start.

1. Open the model and select its `Body`, or the parent `Part` if the model
   has several bodies. In the **Data** tab, `PartNumber` identifies the model,
   and `Source` or `Reference` says where its geometry comes from. Imported
   parts keep the coordinate system of the original file, so the origin can
   lie outside the part.
2. A correction keeps the file and the part number. If Czesio needs both
   the RoboParty part and your version, use **Save As** to create a new file
   next to the original. Name the file and its `PartNumber` after the
   original, with a short suffix for the change, for example
   `RB000170_02-rdk`. Give it a `Label` that says what it is for, and keep
   `Source` or `Reference` unchanged. In the commit message, give the reason
   for the change.
3. In an imported part, the **Source geometry** feature holds the imported
   solid: add your sketches and Part Design features after it. A component
   model is parametric: edit its sketches and feature dimensions. Before you
   change a carrier for the RBE board, read
   [RBE board fit](components/README.md#rbe-board-fit).
4. Recompute and save the model, then run the [model check](#checking-the-models)
   on it. The check also opens the assemblies that use the part, because a
   new feature can remove or renumber a face that a joint refers to. If it
   reports a broken reference, open that assembly, edit the named joint and
   select the face or axis again. Then solve, inspect the fit, save and
   repeat the check.
5. If the part has a drawing, update it: see
   [After you change a model](drawings/README.md#after-you-change-a-model).

The [catalog](README.md) is generated. Run `python3 tools/parts_index.py`
from the repository root after you add, remove, move or renumber a model, or
change its label. Update the cross-reference only if a SolidWorks file now
corresponds to a different model.

## Notes on individual imports

- `Cal-Shoulder-1` and `Cal-Shoulder-2` come from one STEP file that
  contained both fixtures. Each keeps its position from that file.
- `Cable-Guide-Cover` has three bodies in one `Part`, as in its SolidWorks
  file.
- `RB000152_02`, `RB000153_02` and `RB000179_01` also contain open surfaces
  from the STEP export. They are in a hidden object, **Auxiliary STEP
  surfaces**, next to the solid.
- `Camera-Bracket` and `Chest-Bracket-V3` were converted from meshes, so
  flat triangles replace their curved faces. Take the dimensions of curved
  faces from the RoboParty files.
- `Battery-48V-15Ah` measures 140 × 140 × 115 mm, as in the kit BOM and the
  geometry of its SolidWorks file. The name of that file, `270x60x70电池`,
  gives an older size.

The appearance panels of the prototype are not in this library. RoboParty
publishes them as STL files in its [appearance archive](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_appearance).

## Checking the models

Run the model check from the repository root on the file that you changed.
This example checks the shoulder bracket, then its drawing, the chest
assembly and the full robot, which use it. The robot takes a few minutes:

```sh
python3 tools/check_parts.py cad/parts/cnc/RB000160_02.FCStd
```

For a part, the check recomputes the model and tests that the result is a
valid solid. For an assembly, it also tests the links and joint references,
solves the joints and confirms that no part leaves its saved position. For
a drawing, it tests the link to the model, the views and that every
dimension is attached to them, and it reports a `MISSING PROFILE` dimension.
It cannot tell whether a dimension is on the edge that you intend.
Without arguments, it checks the whole library. The script needs
`freecadcmd` on your `PATH`. In the [full robot](assemblies/README.md#full-robot),
it also measures every SolidWorks mate, suppressed or not, before and after
the solve.

A second check needs no FreeCAD. `python3 tools/parts_index.py --check`
reports a catalog that is out of date, a part number that is used twice, a
cross-reference row that points to a missing part and an assembly link to a
missing file or object. CI runs both checks, with FreeCAD 1.1.4.

## Comparing a part with its original geometry

This comparison shows that an imported solid still matches its RoboParty
file. Check out [roboto_origin](https://github.com/Roboparty/roboto_origin)
at the revision in the [hardware notice](NOTICE.md) and set `V2` to its
`modules/rpo_hardware/V2.0` folder.

The checker reads STEP and STL files directly. SolidWorks files must be
converted first, using Python 3.13 with `olefile==0.47`,
[OpenSW at 45b4bc6](https://github.com/cehaho/OpenSW/tree/45b4bc675c8c0b0f7f803e159bed7c094b1c7f54)
and [sldprt-export at 31d3b5a](https://github.com/XRTC5/sldprt-export/tree/31d3b5a9b115d9cbfc19bbf10906fcc29e8e3c57).

```sh
python tools/prepare_solidworks.py --source "$V2" --output /tmp/roboto-transfer \
  --opensw /path/to/OpenSW --mesh-reader /path/to/sldprt-export
```

Then compare the models:

```sh
python tools/check_parts.py --source "$V2" --converted /tmp/roboto-transfer
```

The comparison looks only at the **Source geometry** feature of each model,
so features that you added later do not affect it. To compare selected
models, add their paths to the command.

`RB000155_01-mirror` is converted differently. Its SolidWorks file gave an
invalid face, so the converter uses the unmirrored design part, after
checking that the faces and vertices of both files agree. The checker mirrors
the result, `RB000155_01-mirror-master.step`, across the XY plane.

## Reproducing the assemblies

`tools/import_assemblies.py` reads the SolidWorks assemblies and either
compares them with the [FreeCAD assemblies](assemblies/README.md) or rebuilds
those. It needs the setup of the part comparison above: `V2`, Python 3.13
with `olefile==0.47`, and the OpenSW checkout, here in `OPENSW`. Run it from
the repository root.

```sh
python tools/import_assemblies.py --source "$V2" --opensw "$OPENSW" --check
```

The comparison covers the parts and their positions, the mates, the grounded
parts, the component patterns, the layout geometry and the board packages.
For the [full robot](assemblies/README.md#full-robot), it also confirms that
the replacing joints allow the same motion as the mates, and solves the
robot after a change of two mounting dimensions. It needs `freecadcmd`. To
compare one assembly, add `--assembly` and its file name without the
extension, for example `--assembly Chest`.

To rebuild an assembly in another directory, for example the chest, run:

```sh
python tools/import_assemblies.py --source "$V2" --opensw "$OPENSW" --assembly Chest --output ../rebuilt-assemblies
```

The rebuild starts the FreeCAD GUI, because only the GUI saves the display
data of the model tree and the joints. It compares the new documents with
the source before it writes them. Their links point to the parts and
components of this checkout.

## Reproducing the drawings

`tools/import_drawings.py` reads the SolidWorks drawings of the CNC
production package and either compares them with the
[FreeCAD drawings](drawings/README.md) or rebuilds those. It needs the setup
of the assembly comparison above and starts the FreeCAD GUI. Run it from the
repository root.

```sh
python tools/import_drawings.py --source "$V2" --opensw "$OPENSW" --check
```

The comparison covers the sheet size and the title block, the name, scale,
direction and position of each view, and the value, limits and text of each
dimension and callout. A drawing fails it at the dimensions of a model that
you changed. To compare one drawing, add `--part` and its number, for
example `--part RB000155_01`.

To rebuild a drawing from its SolidWorks original, for example arm link 4,
run:

```sh
python tools/import_drawings.py --source "$V2" --opensw "$OPENSW" --part RB000155_01 --output cad/drawings
```

The new drawing replaces the file only after it passes the comparison.
