# CNC drawings

These 27 sheets are the FreeCAD versions of the SolidWorks drawings in
RoboParty's [CNC production package](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/02_Manufacturing/CNC_Machining/A2_cnc_atom01).
Each `…-drawing.FCStd` has the number of its original and keeps its views,
dimensions, notes and title block. The [catalog](../README.md) links every
drawing from the part that it shows.

The editable title block identifies the linked revision. Mass is in kg per
part, calculated from its volume and [nominal density](../migration.md#choosing-a-model).
Where the sheet has a quantity field, it counts parts in one working robot.
The separate sole plate `RB000165_01` has quantity zero. Order spares separately.
Use **Editable Texts** on `Template` to update these fields after design changes.

Open a drawing inside your clone, because it links to the model of the part.
The notes are in Chinese, in the font Noto Serif CJK SC.
The `Model` link restores the original machining axes using the inverse of
the part's `SourceFrame`. Keep that placement when editing a view. Resetting
it to zero can change the projection and detach dimension references.

## What follows the model

The views are projections of the model, and FreeCAD measures the dimensions
on them. Both change when the model changes. The rest of the sheet stays as
it was drawn:

- The limits after a dimension, such as `+0.05` and `0`.
- Thread callouts such as `2 x M3↧10`, and their arrows. The models have
  plain holes, without threads.
- Dimensions that RoboParty placed on centre lines and pitch circles, not
  on the part: `⌀39`, `2x7.50°` and both `135°` on `RB000159_02`, `25.30` on
  `RB000160_02`, the five `⌀3` and `⌀4` hole callouts on `RB000167_03`, and
  the three `15°` on `RB000179_01`.

Four rim diameters measure an arc of the model directly: `37.50` on
`RB000152_02` and `RB000179_01`, `⌀165` on `RB000159_02` and `⌀120` on
`RB000167_03`. They are drawn as the diameter of that arc. RoboParty's
drawings show them between two tangent lines.

## After you change a model

1. Open the drawing of the part and recompute it with **Refresh** (F5).
2. Check the dimensions of the feature that you changed. FreeCAD finds the
   edges that did not change. A dimension of a changed or removed edge can
   move to another edge and show the size of that edge, without an error.
   Select such a dimension and attach it again with
   **Repair Dimension References**.
3. A rim diameter that reads `MISSING PROFILE` has lost its arc, because
   your change cut or removed it. Repair it in the same way, and pick the
   new arc on the model in the 3D view.
4. Move the arrows of the thread callouts whose holes moved, and correct the
   text and limits that no longer apply.
5. Save the drawing and run the
   [model check](../migration.md#checking-the-models) on it.

To compare the drawings with the SolidWorks originals or to rebuild them,
see [Reproducing the drawings](../migration.md#reproducing-the-drawings).
