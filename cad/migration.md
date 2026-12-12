# Migration from RoboParty ROBOTO_ORIGIN V2.0

The models in this library were converted from RoboParty's SolidWorks and
STEP files, at the revision in the [hardware notice](NOTICE.md). This page
explains how to choose a model, change it and check the result.

## Units

Use **Standard (mm, kg, s, °)** for models and assemblies and **Metric
small parts & CNC (mm, mm/min)** for TechDraw sheets. Both use millimetres.
Set the document's **Unit System** when creating a file. The importers
set it independently of the user's FreeCAD preferences.

Enter joint angles in degrees. FreeCAD's rotation API also uses radians
for some operations, including reading `Rotation.Angle`. Convert lengths
and angles once at the interface with software that uses metres and
radians, such as [ROS](https://www.ros.org/reps/rep-0103.html).

## Coordinate systems

The upright robot uses the right-handed [REP-103](https://www.ros.org/reps/rep-0103.html)
body axes. **+X** points forward through the toes, **+Y** to the robot's
left and **+Z** up. The working assembly places `FloorFrame` on the floor
halfway between the ankle axes. Limb origins are at the first hip or
shoulder axis. The torso starts at the waist output.

At the same origin, a point in the complete SolidWorks robot maps from
`(x, y, z)` to `(z, −y, x)`. This rotation applies to the whole robot.
The floor origin of the working assembly is a separate translation.

Directional parts open in their neutral orientation. A part used on both
sides takes one representative pose, usually the right side. Each link
places it on its own seat. Use the hidden `MountFrame` to locate a part
or fixture. Its Z axis can follow a bore even when that bore is horizontal.
For a drive, use `CaseFrame` on the case link. On the moving side, select
`OutputFrame` or `KitOutputFrame` through the installed flange link.

On a reoriented import, `Body.SourceFrame` maps original points into the
working part. To replace the source solid, apply this placement once to
the new geometry in millimetres. To recover the original coordinates,
apply its inverse. The source checks, reference importer and TechDraw
links use this inverse. An absent `SourceFrame` means the identity.

## Choosing a model

Use the [assembly guide](assemblies/README.md) to find the working model.
The robot uses the released CNC parts on both sides. A part number such as
`RB000155_01` matches its manufacturing drawing. Suffixes `-design` and
`-mirror` identify reference geometry from the original SolidWorks project.

The [catalog](README.md#cnc) counts parts fitted to the robot. Use one
`RB000152_02` elbow yoke per arm and two `RB000155_01` flanges per arm.
Each foot uses `RB000161_01` with a rubber pad, as in steps 9–11 of the
assembly manual. The separate `RB000165_01` sole plate is a reference.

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
Its drawing gives threads and tolerances, and its BOM gives material and
finish. Use the linked FreeCAD revision and the [catalog](README.md) for
quantities per robot. In particular, the connector flange is `RB000168_02`.

For mass estimates, CNC bodies with a material specification use FreeCAD's
standard 6061-T6, 7075-T6 and 1C45 cards at 2700, 2810 and 7800 kg/m³,
respectively. These cards supply nominal densities. The purchasing grade
comes from `MaterialSpecification`. The cards do not establish the temper
or heat treatment of a supplied part.

## Adapting a part

Git cannot merge `.FCStd` files. If two people change the same model, one of
them must redo the work, so agree with the team before you start.

1. Open the model and select its `Body`, or the parent `Part` if the model
   has several bodies. In the **Data** tab, `PartNumber` identifies the model,
   and `Source` or `Reference` says where its geometry comes from. Read
   `Frame` and toggle the relevant mounting datum before creating a sketch.
2. A correction keeps the file and the part number. If you need both
   the RoboParty part and your version, use **Save As** to create a new file
   next to the original. Name the file and its `PartNumber` after the
   original, with a short suffix for the change, for example
   `RB000170_02-rdk`. Give it a `Label` that says what it is for, and keep
   `Source` or `Reference` unchanged. In the commit message, give the reason
   for the change.
3. In an imported part, add sketches and Part Design features after
   **Source geometry**. In a parametric model, edit its sketches and
   feature dimensions. For a different size of [library hardware](components/README.md#fasteners),
   change the link's **Linked Object** to the matching body. Before you
   change a carrier for the RBE board, read
   [RBE board fit](components/README.md#rbe-board-fit).
4. Recompute and save. Check the fit and joint axes in the assemblies
   that use the part. For repeatable checks, see [Checking the models](#checking-the-models).
5. If the part has a drawing, update it: see
   [After you change a model](drawings/README.md#after-you-change-a-model).

The [catalog](README.md) is generated. Run `python3 tools/parts_index.py`
from the repository root after you add, remove, move or renumber a model, or
change its label. Update the cross-reference only if a SolidWorks file now
corresponds to a different model.

## Notes on individual imports

- `Cal-Shoulder-1` and `Cal-Shoulder-2` share a datum on their split plane.
  Align their origins to recover the relative position in the joint STEP file.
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
a drawing, it checks the model link, title fields and projected views.
It resolves the vertices, edges and profiles used by the dimensions and
rejects empty sheets or dimensions without a positive measurement.
It cannot tell whether a dimension is on the edge that you intend.
Without arguments, it checks the whole library. The script needs
`freecadcmd` on your `PATH`. The check follows each link to a group
connected to ground. After solving, it measures the joint centres and
axes, including the ball centres at both ends of each ankle rod.
It checks the RBE V2.0 connector against the drill pattern and tests
selected clearances at the drive flanges, cable guides, carry handle
and head covers in the saved pose. Check the full motion of new parts
separately.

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

The comparison restores the original axes of **Source geometry** and
checks the vertices and centre of mass as well as overall dimensions,
area and volume. Later features do not affect it. For the RBE substrates
it also compares the hole centres and diameters with the respective STEP
files. To compare selected models, add their paths to the command.

`RB000155_01-mirror` is converted differently. Its SolidWorks file gave an
invalid face, so the converter uses the unmirrored design part, after
checking that the faces and vertices of both files agree. The checker mirrors
the result, `RB000155_01-mirror-master.step`, across the XY plane.

## Importing a SolidWorks reference

For an exact copy of the first FreeCAD conversion, open the
[original assembly and its library at d612dca](https://github.com/machinekind/humanoid-construction/tree/d612dcad9b2df45243903ef7ccead4c15f9c74d9/cad)
in a separate clone with Git LFS. Keep its library together with its
assemblies. The saved mates refer to faces on the original motor bodies.

For comparison with that import, use these mounting references in the
[working assembly](assemblies/README.md).

| Interface | Working geometry |
| --- | --- |
| Arms | Both arms use the same production links and six sets of six M3×16 screws per arm. The import follows the 14 mm shank in the source file. |
| Knee | Locate the ten screws from the thigh counterbores. The two stops take M4×14 and the other eight seats take M4×8. |
| Ankle | Locate each rod by the centres of its two spherical bearings. The centre distances are 180 mm and 110 mm. Check the [output flange](components/README.md#actuators) separately for boss clearance. |
| Electronics tray | Use the [RBE V2.0 drill and connector pattern](components/README.md#rbe-board-fit) on the [carrier](parts/printed/PCB-Carrier.FCStd) with clearance for the stop button key. |

The working assemblies are maintained directly in FreeCAD. To inspect an
original SolidWorks assembly, use the same source checkout as for the part
comparison. Set `OPENSW` to the OpenSW checkout. The importer builds and
checks a separate reference copy.

```sh
python tools/import_assemblies.py --source "$V2" --opensw "$OPENSW" --assembly Chest --output ../roboto-reference
```

## Reproducing the drawings

`tools/import_drawings.py` reads the SolidWorks drawings of the CNC
production package and either compares them with the
[FreeCAD drawings](drawings/README.md) or rebuilds those. It needs the setup
of the part comparison above and starts the FreeCAD GUI. Run it from the
repository root.

```sh
python tools/import_drawings.py --source "$V2" --opensw "$OPENSW" --check
```

The comparison covers the sheet size and the title block, the name, scale,
direction and position of each view, and the value, limits and text of each
dimension and callout. Both the import and comparison take the part
number, mass and installed quantity from the FreeCAD project. Other
fields come from the original sheet. To compare one drawing, add
`--part` and its number, for
example `--part RB000155_01`.

To rebuild a drawing from its SolidWorks original, for example arm link 4,
run:

```sh
python tools/import_drawings.py --source "$V2" --opensw "$OPENSW" --part RB000155_01 --output cad/drawings
```

The new drawing replaces the file only after it passes the comparison.
