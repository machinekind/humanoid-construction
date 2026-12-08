# FreeCAD assemblies

These are the five subassembly and layout documents from the RoboParty
[V2.0 SolidWorks project](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/01_SW_Project/roboto_origin_2.0).
RoboParty's top-level robot assembly is still in the SolidWorks project.

| Open in FreeCAD | Original SolidWorks file |
| --- | --- |
| [Chest](Chest.FCStd) | `ATOM01胸椎装配体.SLDASM` |
| [Right arm](Right-Arm.FCStd) | `ATOM01手臂装配体（右）装配体.SLDASM` |
| [Mirrored arm](Mirrored-Arm.FCStd) | `镜向ATOM01手臂装配体（右）装配体.SLDASM` |
| [Populated RBE board](RBE-Board-Assembly.FCStd) | `三合一(1).SLDASM` |
| [Positioning layout](Positioning-Layout.FCStd) | `定位尺寸.SLDASM` |

## Chest and arms

Select a part occurrence in the model tree. **Linked Object** leads to its
library model. **Source Occurrence** and **Source Configuration** identify
the instance in SolidWorks. The [parts cross-reference](../solidworks-index.csv)
records which library model corresponds to each source file.

Expand **Joints** to inspect or edit a mate. For comparison with SolidWorks,
the joint label retains the original mate number and its description retains
the original component names. Recompute the document and use **Solve Assembly**
in the Assembly workbench after editing a joint. Then run the
[model check](../migration.md#checking-the-models). FreeCAD can report a
successful solve after skipping a joint with a broken reference.

In the right arm, **Circular patterns** holds the five patterns that position
the repeated screws. Move the seed or edit the pattern to move its copies.
**Lock 1** fixes a motor to arm link 3. **Coincident 143** and
**Concentric 211** are present but suppressed in FreeCAD because they constrain
the same two occurrences already fixed by the lock. Twelve screws are mated
only to other screws and one has no mate. Solving after dragging one of
these screws can leave it away from its saved position.

The mirrored arm has one occurrence of link 2 (`RB000153_02-mirror`) and
omits link 5 (`RB000179_01`), as in its SolidWorks file. Most of its movable
parts can leave their saved positions. In particular, a group of nine
occurrences, including a motor and links 2–4, has no connection to a
grounded part. After a drag experiment, close the file without saving and
reopen it to recover the stored pose.

## Board and positioning layout

The populated board links to the shared [bare board](../components/electronics/RBE-Board-design.FCStd).
Its electronic packages retain their original placements and subassembly
hierarchy. Repeated packages share geometry in the **Package models** group.
The [hardware notice](../NOTICE.md) covers the embedded third-party models.

Use the positioning layout to measure distances between circle centres and
offsets between sketch planes in the original design. It contains four
editable sketches and a datum axis.
Moving a sketch element in FreeCAD can change its relationship to the others.
The original SolidWorks sketch dimensions and geometric constraints were not
recovered.

To compare these documents with the originals or regenerate them, see
[Reproducing the assemblies](../migration.md#reproducing-the-assemblies).
