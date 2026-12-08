# FreeCAD assemblies

These documents come from RoboParty's
[V2.0 SolidWorks project](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/01_SW_Project/roboto_origin_2.0).

| Open in FreeCAD | Original SolidWorks file |
| --- | --- |
| [Full robot](Roboto.FCStd) · [solver status](#full-robot) | `ATOM01总装配体重装.SLDASM` |
| [Chest](Chest.FCStd) | `ATOM01胸椎装配体.SLDASM` |
| [Right arm](Right-Arm.FCStd) | `ATOM01手臂装配体（右）装配体.SLDASM` |
| [Mirrored arm](Mirrored-Arm.FCStd) | `镜向ATOM01手臂装配体（右）装配体.SLDASM` |
| [Populated RBE board](RBE-Board-Assembly.FCStd) | `三合一(1).SLDASM` |
| [Positioning layout](Positioning-Layout.FCStd) | `定位尺寸.SLDASM` |

To compare the documents with the originals or to rebuild them, see
[Reproducing the assemblies](../migration.md#reproducing-the-assemblies).

## Full robot

Open `Roboto.FCStd` to inspect the robot in its saved SolidWorks position.
It links to the chest, both arms, the populated RBE board and the component
library. The tree contains 656 direct component occurrences and 1,228
including the contents of the subassemblies.

The full-assembly solve is still under review. To reproduce the failure in
FreeCAD 1.1.4, open the robot and run this in the Python console:

```python
App.ActiveDocument.Assembly.solve()
```

OndselSolver fails while processing redundant constraints and returns
`-1`. The two grounded occurrences and all 545 source mate definitions
are present. Three mates locate spherical screw heads on rod axes. Each
uses two planes through the bore to preserve axial travel and rotation.

Two saved mate references, `同心1` and `重合1`, name the missing right-arm
occurrence `RB000152_02_手臂1-2`. Their connectors use the recorded frames
relative to the arm assembly. The original paths are in **Source Reference**.
Two screws in `局部圆周阵列14` have individual offsets in the saved source
configuration. Their **Instance Offset** properties preserve those positions.

## Chest and arms

Each part in the model tree is a link to a library model. Select it and open
the **Data** tab. **Linked Object** gives the model. **Source Occurrence** and
**Source Configuration** give the same instance in SolidWorks. The
[cross-reference](../solidworks-index.csv) maps SolidWorks files to library
models.

The **Joints** group holds the SolidWorks mates. The label of a joint keeps
the mate number, and its description keeps the SolidWorks component names.
After you edit a joint, recompute the document and use **Solve Assembly** in
the Assembly workbench. Then run the
[model check](../migration.md#checking-the-models), because FreeCAD reports a
successful solve even when it skips a joint with a broken reference.

Some parts are not held by joints. They stay in their saved positions until
you drag them. If you drag parts to try something, close the file without
saving.

In the right arm:

- **Circular patterns** holds five patterns of screws. Move the first screw
  of a pattern or edit the pattern, and its copies follow.
- **Lock 1** fixes a motor to arm link 3. **Coincident 143** and
  **Concentric 211** are suppressed, because they constrain the same two
  parts as the lock.
- Eleven screws are mated only to other screws, and one screw has no mate.

In the mirrored arm:

- There is one link 2 (`RB000153_02-mirror`) and no link 5 (`RB000179_01`),
  as in the SolidWorks file.
- Most parts are not held by joints. A group of nine parts, including a motor
  and links 2–4, has no connection to a grounded part.

## Board and positioning layout

The populated board shows the RBE board with its electronic packages. The
bare board is a link to the library model
[RBE-Board-design](../components/electronics/RBE-Board-design.FCStd). The
packages keep their original positions and grouping, and identical packages
share one model in the **Package models** group. These models come from third
parties: see the [hardware notice](../NOTICE.md).

The positioning layout holds four sketches and a datum axis from the
original design. Use it to measure distances between circle centres and
offsets between the sketch planes. The SolidWorks dimensions and constraints
could not be recovered, so moving one sketch element does not move the
others.
