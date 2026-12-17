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

## Czesio

Open [Czesio.FCStd](Czesio.FCStd) for the 13 December 2026 build with
both feet on the floor and the arms lowered. The [torso](czesio/Chest.FCStd)
has four lifting eyes, rear controls and a clear battery top. The model
omits the head, Raspberry Pi and RBE board. The [artwork](../NOTICE.md#czesio-markings)
is embedded in the models. The eye profiles, fine print and concealed
cable runs are approximate.

For the [OAK 4 D Wide head concept](../concepts/czesio-head/README.md),
open [Czesio-Head.FCStd](../concepts/czesio-head/Czesio-Head.FCStd).
It links the standing robot, the [RBE and Raspberry Pi 5 tray](Controllers.FCStd)
and [Head.FCStd](Head.FCStd). Open the latter
to set yaw, pitch and roll or inspect the two crank linkages.

Each eye uses a linked ISO 7093-1 M4 washer and ISO 4032 M4 nut.
**Substitute** marks parts selected by fit where the exact model is
unknown. The arm guides use ISO 7089 M4 washers. The cable ties link
to fitted loops of the same [2.5 × 100 mm tie](../components/fasteners/Cable-Tie-2.5x100.FCStd).
The perforated strap at the battery follows the footage.

The cables keep their shape when the joints move. Before
[changing the pose](#move-a-joint), select the affected wiring groups
and press the space bar to hide them.

| Document | Wiring groups |
| --- | --- |
| [Czesio](Czesio.FCStd) | **Waist and hip wiring** |
| [Right arm](czesio/Right-Arm.FCStd) · [Left arm](czesio/Left-Arm.FCStd) | **Arm wiring** |
| [Right leg](czesio/Right-Leg.FCStd) · [Left leg](czesio/Left-Leg.FCStd) | **Leg wiring** |

Both arms open with **Use Angles** enabled. Turn it off to drag an elbow.

### Local supplier detail

Open `cad/supplier/Czesio-detail.FCStd` for the detailed version. It links
23 Damiao housings and 13 output flanges. The ten remaining outputs use
the [kit flange](../components/README.md#actuators) for the 6 mm locating bosses.
The five subassemblies are in `cad/supplier/czesio`. Keep all six
documents local.

To build it, [import both Damiao models](../components/README.md#local-supplier-models)
and run the [Czesio macro](../../tools/build_czesio_detail.FCMacro) in FreeCAD.
Set `SLDPRT_EXPORT` to a checkout of
[sldprt-export](https://github.com/XRTC5/sldprt-export/tree/31d3b5a9b115d9cbfc19bbf10906fcc29e8e3c57)
to include the [panel meshes](../NOTICE.md#local-supplier-references).

```sh
SLDPRT_EXPORT=/path/to/sldprt-export freecad tools/build_czesio_detail.FCMacro
```

The meshes follow the hidden mounting solids. Show the solids for fit
checks. Without `SLDPRT_EXPORT` the macro keeps the portable controls.
Move the existing `Czesio-detail.FCStd` and `czesio` folder out of
`cad/supplier` before rebuilding.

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

### Positive angles

Zero is the upright pose with the elbows bent at right angles. Angles
follow the right-hand rule about the directions below, expressed in the
robot frame at zero. Each axis moves with its parent. The tooltips on
**Joint angles** give the same directions.

| Control | Left | Right |
| --- | --- | --- |
| Shoulder pitch, elbow pitch | −Y | −Y |
| Shoulder roll, forearm roll | +X | −X |
| Upper arm yaw | −Z | +Z |
| First hip axis | (0.5, 0, 0.866) | (−0.5, 0, −0.866) |
| Hip swivel | (0.866, 0, −0.5) | (−0.866, 0, 0.5) |
| Hip flexion, ankle pitch | −Y | −Y |
| Knee | +Y | +Y |
| Ankle roll | −X | +X |

Positive waist rotation turns the torso left about +Z. Positive ankle
pitch lifts the toes. Positive ankle roll lifts the inside of each foot.

## Fit a new part

For an [RDK X5 mount](../components/README.md#designing-an-rdk-x5-mount),
use the torso's **Electronics tray** and frame as clearance references.
Toggle the hidden `MountFrame` in the grounded part of a subassembly to
see its origin. In the complete robot, `FloorFrame` marks the ground datum.

1. Open the relevant [part](../README.md) and add features after the
   imported solid. For a separate design, [make a copy](../migration.md#adapting-a-part)
   and change the **Linked Object** of the intended occurrence.
2. Put a fixed attachment in the **Part** group that carries it. Use the
   link’s **Seat** offset where present, or **Placement** for an independent
   link. Each screw follows its host through `LinkPlacement = Component.Placement * Seat`.
   Use the actual host's internal name in the expression. Adjust **Seat**
   in the host's local axes when a hole moves within the part. A motor
   case and its output flange belong to different groups.
3. For a moving attachment, create a separate group and connect it with
   a joint. The joint offsets locate the axis in each group’s frame.
   On a joint driven by **Joint angles**, edit **Neutral Frame** to change
   the moving side’s zero position. Recompute and check the motion.

Use the [mounting references](../components/README.md) when designing
around a purchased part. The solver enforces joint geometry. Inspect
clearances separately, including the space for cables and tools.

On the hip plates, `PositiveYFrame` and `NegativeYFrame` refer to the
plate's own axes. Use `LeftHip` and `RightHip` in the robot to identify
the installed sides. The ankle rods have `MountFrame` and `OppositeFrame`
at the two bearing centres. Use the leg's upper and lower ball joints
to identify the lever and foot ends. The short rod is reversed on the left.
