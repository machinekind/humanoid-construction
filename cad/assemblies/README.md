# Working on ROBOTO_ORIGIN V2.0

Open [Roboto.FCStd](Roboto.FCStd) in FreeCAD 1.1. The origin is on the
floor between the ankle axes. **X** points forward, **Y** left and **Z** up.
Left and right are the robot’s own.

| Open | What to edit |
| --- | --- |
| [Robot](Roboto.FCStd) | Grounded pelvis, waist, shoulder pitch and the first axis of each hip |
| [Torso](Chest.FCStd) | Shoulder drives, head, battery, controls and electronics tray |
| [Right arm](Right-Arm.FCStd) · [Left arm](Left-Arm.FCStd) | Shoulder roll, upper arm rotation, elbow and forearm |
| [Right leg](Right-Leg.FCStd) · [Left leg](Left-Leg.FCStd) | Hip yokes, knee, ankle cross, two drives, rods and foot |
| [RBE V2.0](RBE-Board-Assembly.FCStd) | PCB, connector positions and package envelopes |
| [Positioning layout](Positioning-Layout.FCStd) | Reference sketches from the source project |

## Move a joint

Each limb moves as a unit in the robot. To bend an elbow, open the arm,
switch to the **Assembly** workbench and double-click the assembly in the
tree. Drag a face of **Elbow clevis** in the 3D view.

For an exact pose, select **Joint angles** in the robot or limb document.
In **Data**, enter angles relative to the starting pose, set **Use Angles**
to `true` and choose **Solve Assembly**. This sets every listed angle in
that document. Equal values on the two limbs give symmetric motion.
For example, set **Knee Angle** to 25°, **Ankle Pitch Angle** to 10° and
**Ankle Roll Angle** to 4° in a leg. The solver positions both rods and
their drive levers. Use these fields to position the foot.

Turn **Use Angles** off to drag again. Recompute the robot to see changes
in a limb. Saving the limb stores its pose for every assembly using it.

## Fit a new part

For an [RDK X5 mount](../components/README.md#designing-an-rdk-x5-mount),
use the torso's **Electronics tray** and frame as clearance references.

1. Open the relevant [part](../README.md) and add features after the
   imported solid. For a separate design, [make a copy](../migration.md#adapting-a-part)
   and change the **Linked Object** of the intended occurrence.
2. Put a fixed attachment in the **Part** group that carries it. Use the
   link’s **Seat** offset where present, or **Placement** for an independent
   link. A motor case and its output flange belong to different groups.
3. For a moving attachment, create a separate group and connect it with
   a joint. The joint offsets locate the axis in each group’s frame.
   On a joint driven by **Joint angles**, edit **Neutral Frame** to change
   the moving side’s zero position. Recompute and check the motion.

Use the [mounting references](../components/README.md) when designing
around a purchased part. The solver enforces joint geometry. Inspect
clearances separately, including the space for cables and tools.
