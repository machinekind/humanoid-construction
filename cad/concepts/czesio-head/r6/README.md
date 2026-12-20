# Czesio R6 | Recessed tilt drives and a vented chin

**Both tilt motors fit 11.5 mm below the top of the torso rails.** The
removable [controller tray](../../../assemblies/Controllers.FCStd) fits
with its RBE board, Raspberry Pi and fasteners. The new head carries the
local yaw drive and the OAK 4 D Wide. The two fixed drives share pitch
and roll. All three motors are DM-J3507-2EC 48 V.

**Use R6 for digital fit checks and an unpowered mock-up.** The peak
tilt torque and link force exceed the R5 design targets. Confirm the
harness, joint gaps, fault protection and support stiffness before
considering powered trials.

Open [Czesio with R6](Czesio-with-R6.FCStd) in FreeCAD 1.1.4 with the
repository CAD files in place. Select **Fit all** for the standing robot.
Edit **Joint angles (degrees)** in the linked [R6 head](Czesio-Head-R6.FCStd)
and return to the installed view. The head also runs on its own. Set
**Yaw Deg** to ±60°, **Pitch Deg** from −15° to +40° and **Roll Deg** to
±15°. Zero all three for neutral. The controls clamp outside commands.

| Original R3 | R5 | R6 |
| --- | --- | --- |
| [![R3](../r5/installed/R3.png)](../r5/installed/R3.png) | [![R5](../r5/installed/R5.png)](../r5/installed/R5.png) | [![R6](installed/R6.png)](installed/R6.png) |

[Standing robot](installed/Standing.png) · [Front](installed/Front.png) ·
[Profile](installed/Profile.png) · [Turned](installed/Gaze.png) ·
[Section](installed/Section.svg) · [Load cases](comparison.csv) ·
[Part costs](cost-r6.csv) · [Deflections](structure.csv)

## Why the motors move forward

Coordinates in mm use X forward, Y left and Z up. The top of the rails is
at $z=0$, 1,060 mm above the floor. A vertical drop of an isolated R5
case first reaches the rear tray screw after 13.39 mm, leaving the bottom
of the motor **7.11 mm above** the rails. A 32 mm drop at the old X
position would overlap the tray by 1,060 mm³, the screw by 258 mm³ and
the rear wall by 1,759 mm³ on the left alone.

[The new mount](mount.py) moves the shaft faces from
$(-53,\pm43,43.5)$ to $(-28,\pm43,11.5)$ and the gimbal centre from
$(10,0,111.5)$ to $(35,0,79.5)$. Two hanging 6 mm saddles attach to the
rear of an open perimeter plate. The four M4 rail holes stay at
$(\pm62.5,\pm20)$. The 40 mm cranks, 53 mm links and lug coordinates
retain the [R5 transmission](../r5/engineering.md#why-this-geometry).
The saddles reach 13 mm below the rails. The two motor backs leave
10.2 mm between their nominal envelopes. The local supplier case solids
confirm the back spacing and the tray and board gaps below.

![Left drive through the tray attachment at Y = 30 mm](installed/Section.svg)

The section takes the rail, plate, case, tray and fastener profiles
from FreeCAD at $y=30$. The dashed circle locates the R5 motor. The
green boxes enclose the complete boards. They deliberately include
empty space between components. The swept crank ends sit outside
this plane.

| Closest pair in the installed geometry | Gap, mm |
| --- | ---: |
| Plate to tray tab | 1.10 |
| Each stationary case to tray / its nearest screw | 2.62 / 8.24 |
| Each case to RBE / Pi envelope | 10.87 / 49.16 |
| Lower saddle to RBE envelope, tighter side | 9.73 |
| Moving drives and links to tray / tray hardware | 11.18 / 17.80 |
| Moving drives and links to RBE / Pi envelope | **3.29** / 34.85 |
| Moving drives and links to chest, including shoulder motors | 9.79 |

[Packaging checks](packaging_check.py) use the Czesio chest links and
controller module at their assembly transforms. Fixed intersections use
OpenCascade, allowing the four threaded M4 rail engagements. The lower
groups depend only on pitch and roll. A 1° grid covers 1,736 tilts.
FCL locates the nearest pairs, then OpenCascade measures the candidates
on solids. At −15° pitch and +15° roll the right lower M3 screw comes
closest to the RBE. Its socket descends to −23.15 mm alongside the
board. A +0.125 mm link error reduces that screw gap to **3.18 mm**.
At the approximate R5 stop corner (−17.03°, +16.10°), the corresponding
value is **2.02 mm**. This last result checks a single corner and screw.
It excludes stop variation, joint play, deflection, plugs and wire loops.
Preserve the space beside the RBE when routing leads. The separate
PoE injector still needs a measured envelope.

## Face, travel and service access

[The face](face.py) uses the original R3 crown, openwork temples and
their fasteners. The new PA12 jaw has five graduated openings, an
open back and two screw pads. It measures 34.15 mm high against 42 mm
on R3. The lower edge projects 12.05 mm ahead of the optical housing.
The printed shell is 162 mm wide and 108.15 mm high. Moving the OAK
16 mm forward on the new bar accommodates the wraparound cheeks. Two
short M4 stop screws occupy the former camera screw positions. Confirm
their engagement, retention and impact capacity. The relieved posts
let the jaw swing over the shoulder pivots.

The assembly reaches **1,243.65 mm** in neutral, 15.75 mm below R5.
The three neutral portraits share the same camera and light placement.
The turned view uses yaw 22°, pitch 5° and roll 4°. The Blender renders
use supplier detail at the CAD mounting datums. The indicator and
reflections are illustrative. With the [glass mask](../camera-and-wiring.md)
as the assumed pupil and a rectilinear 79.5° vertical stereo field,
the lowest ray clears the jaw bounding box by at least 13.18 mm
vertically. Check the real wide-angle images, connector access and
heat rejection with the cover installed.

[Mechanical checks](check.py) include 27 bearing and pin poses, neutral
intersections and 1,890 configurations including samples just inside
the R5 stops. A separate jaw sweep samples yaw and roll every 3° and
pitch every 5°, then checks the closest pairs on solids. Its minimum
working gaps to the post and pitch pin are **2.88 and 3.11 mm**.
At extended travel they fall to 1.04 and 1.66 mm. Socket sampling with
±5° clocking and ±0.125 mm link error finds just **0.28 mm** at the
upper end near the roll stop. The R5 1 mm socket target remains open.
These are discrete checks. Measure as-built gaps throughout travel.

The proposed mock-up sequence accounts for 75 staged axial driver and
screw withdrawal checks with a 45 mm tool probe.

1. Fit each stationary motor and crank to its saddle off the frame.
   The two low crank fasteners on each side need the open tool path.
   Bolt the saddles and posts to the plate from underneath. Install the
   two pitch stops before adding the gimbal.
2. Fit and connect the controller module first. Lower the assembled
   drive frame in neutral and secure the four M4 rail screws while the
   upper head is off. Gauge the 1.10 mm plate clearance at the tray ears.
3. Build the yaw cartridge, fit the two short stop screws and insert the
   cartridge through the pitch ring. Fit the roll pins, reaction plate
   and legs on the bench. Mount the ring between the posts and attach
   the links. Fit the chin last, sliding it in from the front.
4. For controller service, remove the upper head and lift the unbolted
   drive frame first. A vertical prism check clears the submerged parts
   in neutral. Then follow the [tray removal sequence](../README.md#torso-electronics).
   Confirm access for tools, cable release and the complete removal motion
   on the physical assembly.

## What changes the motor loads

[The comparison](evaluation.py) evaluates the same motion first with
R5, then with only the new lower installation and finally with the
complete R6. The middle case isolates the effect of moving the whole
linkage. The camera and covers dominate the additional effort.

| Neutral geometry and peak load with rates | R5 | Recess only, R5 face | R6 |
| --- | ---: | ---: | ---: |
| Complete unwired assembly, g | 1,881 | 1,863 | 1,958 |
| Centre X from rail origin, mm | −4.24 | 19.13 | 25.44 |
| Centre Z above rails, mm | 108.29 | 79.49 | 82.61 |
| Gravity moment on torso about rail Y, Nm | −0.078 | 0.350 | 0.489 |
| Higher crank, Nm | 0.481 | 0.481 | 0.655 |
| Local Z, Nm | 0.166 | 0.166 | 0.321 |

R6 lowers the centre of mass by 25.68 mm and moves it forward 29.68 mm.
The installed head and neck gain 77 g against R5 and lose about 198 g
against [R3](../README.md). Moving mass rises from 1,336 to 1,431 g
against R5. The yaw payload is 1,086 g. Overlapping roll and pitch
payloads are 1,270 and 1,351 g. Recheck torso balance before gait tests.

The [R5 load assumptions](../r5/engineering.md#drive-loads-and-bearings)
include the 674 g OAK and three 150 g motor cases. Motion adds
accelerations of $(6,6,5)$ rad/s² and drag of $(0.12,0.08,0.05)$ Nm in
yaw, pitch, roll order. The combined case adds 0.5 g upward and 0.5 g
in any horizontal direction. The rate case adds velocity terms at
$(90,60,45)$ °/s on 3,887 poses. Peaks can occur at different poses.

| R6 case | Left, Nm | Right, Nm | Z, Nm | Higher link estimate, N |
| --- | ---: | ---: | ---: | ---: |
| Hold | 0.237 | 0.237 | 0.084 | — |
| Motion | 0.354 | 0.354 | 0.229 | — |
| Combined, zero speed | 0.651 | 0.651 | 0.319 | 16.38 |
| Combined with rates | 0.655 | 0.655 | 0.321 | 16.47 |
| Rates, 50 g aft, 0.5 N cable pull | 0.677 | 0.681 | 0.299 | 17.14 |
| Same with turning centre 5 mm forward | 0.736 | 0.740 | 0.375 | 18.61 |

The last case leaves just 0.06 Nm against the [catalogue rating of
0.8 Nm][motor]. The R5 design targets of 0.50 Nm and 16 N
are already exceeded in nominal motion. Peak crank speed is 36.04 rpm.
The [full results](comparison.csv) include RMS torque and sensitivity.
With a single reacting pin, the R5 bearing model estimates 18.5 N axial,
16.3 N radial, 1.02 Nm bending and up to 121 N radial per 6710 bearing.
Keep the paired bearings for the mock-up. Verify actual case loads,
alignment, impact, thermal duty and bearing life separately. Retain the
[R5 fault precautions](../r5/engineering.md#faults-and-physical-release),
especially independent restraint for loss of power and blocked links.

## Frame stiffness and cables

[Two meshes](structure.csv) compare the revised parts with [R5](../r5/structure.csv)
using the same [aluminium model and loads](../r5/engineering.md#stiffness-and-loaded-component-modes).
The additional left saddle case clamps the foot, applies 6 N down
and a 0.69 Nm couple distributed over four motor holes and adds 0.20 kg
at the holes for the modal calculation.

| Fine mesh, 1.9 mm | R5 / R6 peak displacement, µm | R6 von Mises P99.9 / peak, MPa | R6 first mode, Hz |
| --- | ---: | ---: | ---: |
| Open bridge | 50.51 / 74.20 | 10.73 / 16.69 | 122.83 |
| Left post | 99.05 / 55.08 | 8.76 / 12.27 | 68.77 |
| Left saddle | — / 11.31 | 5.72 / 9.77 | 336.50 |
| Camera bar | 13.27 / 14.37 | 6.17 / 11.54 | 345.17 |

The open plate deflects 47% more. The shorter posts deflect 44% less.
These are isolated component comparisons. The joint stiffness, preload,
contact loads and assembled modes need measurement.

[Camera cable screening](cable.py) uses a Ø16 × 35 mm plug and Ø7 mm
capsules running to the proposed rear guide at $(-100,0,0)$. At 1,092
poses the two prescribed curves clear the CAD head, chest, tray and board
envelopes. The R5 340 mm loop with tangent ratio 0.85 reaches a tight
9.39 mm bend. A 300 mm loop with ratio 0.70 improves this to 12.05 mm
and still needs space back to $x=-194.35$ mm. Verify the cable's minimum
dynamic bend radius and actual path. Motor leads, cable twist, the guide
hardware and the rest of the harness remain open.

## One-head budget

| Gross PLN | R3 | R5 cut blanks | R6 cut blanks | R6 fully machined |
| --- | ---: | ---: | ---: | ---: |
| Shop hours | 29.45 | 18.45 | 18.65 | 23.15 |
| Finished metal | 8,620.47 | 5,933.91 | 6,006.84 | 6,912.02 |
| Parts total | 17,947.35 | 13,799.16 | 14,457.69 | 15,362.87 |

[The R6 estimate](cost-r6.csv) uses the [R5 lot and process assumptions](../r5/cost.md).
Allow 78 and 40 PLN net for the frame and saddle stock respectively
and 0.10 h extra each for the saddle and camera bar batches. Use the
R3 jaw print and M4×8 pack as price proxies for the new jaw and M4×5
stops. The OAK and the three drives retain the same prices. R6 adds
658.53 PLN over R5, including 72.93 PLN in finished metal. The four
printed parts cost an estimated 952.60 PLN against 375 PLN for the
R5 hood. R6 saves 3,489.66 PLN against R3. Adding the same 650 PLN
transport allowance gives 15,107.69 PLN. Exclude assembly, wiring,
controllers, the catch and testing. Obtain supplier quotes before ordering.

## Reproduce

Use the [R5 environments](../r5/README.md#reproduction) and materialise
the repository LFS objects first. Run from this directory. The scripts
operate offline. Use [build.FCMacro](build.FCMacro) in a fresh FreeCAD
session to regenerate the standalone head after moving the previous
file aside. Recreate the installed links if replacing the source document.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python layout.py
python document.py
python packaging_check.py
python check.py
python evaluation.py
python bom.py /tmp/Czesio-Head-R6-BOM.csv
python cable.py
python components.py /tmp/czesio-r6-models --export
```

Use the separate Gmsh and scikit-fem environment for the component runs.

```sh
unset PYTHONPATH
python components.py /tmp/czesio-r6-models
```

The solver writes the CSV in the selected temporary directory.
Use `python evaluation.py --write` to refresh the load and cost tables.

The [BOM export](bom.py) checks the quantities and masses in the saved
head against the purchase schedule. Its 38 component rows count 140
installed pieces. The last three rows charge sleeve blanks, laser cutting
and anodising once each. Keep those rows in cost totals and exclude them
from part counts. Gross PLN, stock, hours and installed mass are line
totals. Dimensions and volume describe one finished part, with envelope
sides sorted by length. Keep left and right versions of handed parts.

[motor]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=7
