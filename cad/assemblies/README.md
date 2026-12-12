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
