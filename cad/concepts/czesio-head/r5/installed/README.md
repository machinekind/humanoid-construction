# Czesio with the R5 head

Open [Czesio-with-R5.FCStd](../Czesio-with-R5.FCStd) in FreeCAD 1.1.4.
It opens at shoulder height. Use **Fit all** to see the standing robot.
The scene links the [chassis](../../../../assemblies/Czesio.FCStd),
[controller tray](../../../../assemblies/Controllers.FCStd) and eight
rigid groups of the [movable R5 head](../Czesio-Head-R5.FCStd).
Keep the repository paths intact. To change the pose, edit **Joint angles
(degrees)** in the linked head document and switch back to the installed view.

The bridge sits 1,060 mm above the floor. The neutral hood reaches
1,259.4 mm. The turned view uses **Yaw Deg** 22°, **Pitch Deg** 5°
and **Roll Deg** 4°. The standing robot and tray stay fixed.

| Full height | Front | Turned |
| --- | --- | --- |
| [![Standing Czesio with R5](Standing.png)](Standing.png) | [![R5 over both shoulders](Front.png)](Front.png) | [![R5 looking to the robot's left](Gaze.png)](Gaze.png) |

| Profile | Rear three-quarter view |
| --- | --- |
| [![R5 hood and exposed crank in profile](Profile.png)](Profile.png) | [![Rear camera heat sink, tilt motors and links](Back.png)](Back.png) |

## What changed below the camera

The neutral portraits use one camera position, lens, lighting setup and
torso placement. The dimensions below give the width and height of the
printed shell, excluding the OAK and fasteners.

| [R3](../../README.md) | [R4](../../r4/README.md) | [R5](../README.md) |
| --- | --- | --- |
| [![R3 vented jaw and cheeks](R3.png)](R3.png) | [![R4 shallow chin](R4.png)](R4.png) | [![R5 open underside](R5.png)](R5.png) |
| 162 × 116 mm | 162 × 82 mm | 160 × 61 mm |
| A 42 mm tall vented jaw tapers towards the neck. | A shallow U-shaped rim sits under the lens bar. | A single hood leaves the yaw carrier visible. |

The [R4 printed parts](../../r4/cost-r4.csv) weigh an estimated 115.80 g,
including 8.96 g for the shallow chin. The [R5 hood](../cost-r5.csv) weighs
41.63 g. Most of the 74.17 g difference comes from the crown and sides.
Both versions use PA12 for these parts.

To check a direct transfer, place the [R3 jaw](../../../../parts/head/Neck-Jaw.FCStd)
at its original offset from the OAK mounting holes on R5. At neutral,
the jaw intersects the yaw housing by about 1,494 mm³ and the pitch
ring by 972 mm³ in FreeCAD. A lower face would need a new inner contour
and a clearance check through the full range of motion.

## Rendering assumptions

The Blender Cycles views use FreeCAD geometry at the saved mounting datums,
local supplier detail for the camera and three neck drives, and the
[installed finishes](../../README.md#working-geometry-and-local-detail)
of the standing robot. The CAD document uses inspection colours on the
drive cases. The optical reflections and cyan indicator are illustrative.
The head harness is omitted. See the [hardware and artwork notice](../../../../NOTICE.md).
