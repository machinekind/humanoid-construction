# Czesio R7 | A continuous face on a three-axis neck

Open [Czesio with R7](Czesio-with-R7.FCStd) for the installed model or
[the standalone head](Czesio-Head-R7.FCStd) for the mechanism. Both were
built in FreeCAD 1.1.4. The installed model uses relative links to the
head, the original robot and the two controller boards. Keep the repository
layout and materialise the Git LFS objects first.

![R7 on the Czesio shoulder rails](installed/R7.png)

**R7 is a digital prototype for fit checks and an unpowered mock-up.**
The first fixture needs real connectors and cables. With 0.5 N of pull
on each moving lead and a 5 mm forward shift of the yaw centre of mass,
the most loaded link reaches 15.99 N against a 16 N design objective.
The upper joint gap, yaw output bearing and fault loads also need
qualification. The [engineering assessment](engineering.md)
gives the measured clearances, load cases and limitations.

## Move the head

Select **Joint angles (degrees)** in the head document. Edit the three
properties under **Angles** and return to the installed view. The eight
rigid groups update through native expressions. Use **Fit all** to see
the standing robot. The rail frame follows the torso placement at the waist.

| Property | Working range | Nominal stop contact |
| --- | ---: | ---: |
| Yaw Deg | −60° to +60° | −66° and +66° |
| Pitch Deg | −15° to +40° | −17.25° and +43° |
| Roll Deg | −15° to +15° | −16.75° and +16.75° |

Yaw turns about the tilted neck. Positive yaw looks left. Positive pitch
looks down. Positive roll lifts the left side. Set all three to zero to
return to neutral. Expressions clamp commands even after reopening.

Expand **Head wiring** in the installed document. One motor loom runs
from the torso boundary to the right fixed drive, the left fixed drive
and finally the moving yaw drive. The OAK has its own PoE lead. The two
moving runs and their plugs disappear away from neutral. The [route
model](loom.py) recomputes them for each sampled pose outside FreeCAD.
The turned views below show those computed routes.

| Front | Right profile |
| --- | --- |
| ![Front of the head and chest](installed/Front.png) | ![Profile with the rising lower edge of the jaw](installed/Profile.png) |
| **Gaze at +28°, +8°, +6°** | **Working corner at −60°, +40°, +15°** |
| ![Turned head](installed/Gaze.png) | ![Head at combined working limits](installed/Limit.png) |
| **Rear connector access** | **Exposed mechanism** |
| ![Open occipital area and camera connector](installed/Back.png) | ![Mechanism with the optical unit and skin removed](installed/Mechanism.png) |

| **Cable routing with the side opened** | **Rear installation** |
| --- | --- |
| ![Camera and motor service loops](installed/Loom.png) | ![Board locations and independent rear lid](installed/Rear.png) |

[Standing view](installed/Standing.png) · [Installed sections](installed/Sections.svg) ·
[Parts and masses](bom.csv) · [Load cases](comparison.csv) · [Component stiffness](structure.csv)

## How the layout changed

**The mandible sets the neck width.** The chin, cheeks, temples and crown
share one [open-backed PA12 shell](mask.py). The lower edge rises from the
chin to the ears. The two horizontal mouth slots have a recessed return
and the side and roof openings expose the camera cooling path. There is
one aperture for both stereo eyes, the RGB lens and the indicator. The
jaw is fixed relative to the skull. The face has no additional actuator,
cosmetic glass or separate chin supports.

Moving each pitch support 5.5 mm inboard during development allowed the
front of the chin to retreat 5.4 mm, with the optical unit staying on its
original R7 mounting holes. The finished shell is 159 × 110.6 × 103.3 mm
across, fore and aft, and vertically. The camera lip sits 8.65 mm behind
the most forward part of the chin. In neutral the crown reaches 1,237 mm
above the floor. Remove four side M3 screws to slide the face forward.
The two M4 camera screws remain on the [optical bench](head.py).

**The neck is 15 mm shorter than the first R7 layout.** The tilt axes now
meet 64 mm above the rails. The lowest point of the chin in neutral is
73.7 mm above the rails and 67.7 mm above the bridge. A vented, 10.22 g
PA12 guard covers the front of the throat. Two front screws hold it on
the fixed bridge. The cut-outs leave a path for a short key to release
the module even with the chin down.

**The heavy parts sit close to their axes.** The 674 g camera accounts
for most of the yaw payload. Its mounting pair sits 10 mm behind the yaw
axis. The combined yaw centre is 3.14 mm forward. The drive housing
moves in pitch and roll. Its upright output turns the bench directly.
This arrangement removes the second journal and its coupling, and puts
the combined bearing load on the motor output. Supplier qualification of
that interface is a condition for retaining the direct mount.

**The two fixed motors sit wholly inside the torso.** Their cases extend
from 49 to 3 mm below the top of the rails. Rear-facing cranks work through
two 83 mm links alongside the moving drive. Both linkages cross the rail
plane during motion. On the bench either motor and its hanger can drop
out separately through the bottom after releasing its link.

**One feed serves all three drives.** The [head harness](engineering.md#motor-chain)
follows the daisy-chain layout used on Czesio. Each J3507 has one
power and CAN socket. Two inline joints in the loom keep the bus going
past the fixed motors. The right-to-left order is an R7 routing choice.
The four existing RBE channels serve the limbs and waist. The model
stops at the torso feed pending an electrical integration decision.

| Motor chain from the rear | Jumper support from below |
| --- | --- |
| ![One feed, two fixed motor connections and the moving end of the chain](installed/Chain.png) | ![Transverse jumper held by a fitted cable tie on the RBE carrier](installed/Fixed.png) |

**The boards stay with the torso.** The [controller mounts](cassette.py)
replace the flat tray. The vertical RBE carrier behind the neck supports
the jumper below the two fixed motors and a separate camera saddle.
The Pi has its own vented case below the rear handle. Power exits
downwards and Ethernet to the robot's right. Both plugs can come out
with the cover fitted. The board comes straight out aft. The existing
torso and rail bores provide the mounting interfaces.

![Exploded rear Pi mounting, board and removable lid](installed/Service.png)

The [assembly and service sequence](engineering.md#assembly-sequence-for-the-passive-fixture)
covers removal with a stalled drive. Isolate the system, disconnect the
torso feed and camera, then remove the jumper tie. The motor loom lifts
out with the bridge. Access to the tie, connector latches and actual
tools needs a physical trial.

![Sections through the drive axes and the controller space](installed/Sections.svg)

The cuts show only material in the section planes. The front cut passes
through the post windows. The camera and PCB volumes are conservative
envelopes. The portraits use detailed supplier optics on the same mounting
datums and illustrative finishes and illumination. The PoE injector and
the remaining fixed wiring are outside this model.

## What the changes cost in mass and load

| Quantity | R6 | R7 |
| --- | ---: | ---: |
| Head and neck before wiring | 1.958 kg | 1.682 kg |
| Moving mass | 1.431 kg | 1.159 kg |
| Yaw payload | 1.086 kg | 0.832 kg |
| Neutral roll inertia | 0.004917 kg m² | 0.005005 kg m² |
| Maximum crank demand with 50 g aft and 0.5 N pull | 0.681 Nm | 0.415 Nm |
| Maximum rod estimate in that case | 17.14 N | 15.18 N |

The head boundary includes the fixed drives and bridge. The new controller
mounts and hardware add 100.58 g outside that boundary. The R6 and R7
values exclude controller hardware, both boards, the PoE injector and
wiring. Roll inertia increases slightly. The change in transmission
geometry and the smaller yaw offset reduce the motor demands. The table
uses a single pull at the camera for comparison with R6. The [two-lead
calculation](engineering.md#load-cases-and-limits) adds the moving motor
lead and a separate pull on its housing.

## Rebuild and inspect

The two documents can be used without running a macro. To regenerate them,
move both generated documents aside together and run [build.FCMacro](build.FCMacro)
in a clean FreeCAD GUI session. It refuses to overwrite either file.
The [generator](document.py) uses the project component library and the
common R4 expression builder. It applies the rear crank branch, checks
27 poses and a command outside the working box, then saves the linked
installation. R7 has its own solids, placement parameters and part list.

Run the following from this directory in a Python environment with
FreeCAD, NumPy and python-fcl available. Adjust the FreeCAD library
path to match the installation.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python kinematics.py
python document.py
python check.py
python service.py
python margins.py
python cable.py
python cable.py --stops
python evaluation.py
python sections.py
python stiffness.py /tmp/czesio-r7-models --export
```

[Cable checks](cable.py) cover 1,092 working poses by default. The
`--stops` run uses the 10,125-pose mechanical grid including overtravel.
[Evaluation](evaluation.py) verifies the two CSV files for loads and
parts. Use `python evaluation.py --write` to refresh them. The load
comparison reads the published R6 column. The assembly generator has no
dependency on a previous head document. [Sections](sections.py) rebuilds
the SVG from solid cuts. The Blender portraits are review images.

For the component calculations, switch to a separate environment with
Gmsh, scikit-fem, CVXOPT with CHOLMOD, NumPy and SciPy. The recorded run
used Gmsh 5.0.0, scikit-fem 12.0.2 and CVXOPT 1.3.3.

```sh
unset PYTHONPATH
python stiffness.py /tmp/czesio-r7-models
```

Compare the resulting `/tmp/czesio-r7-models/structure.csv` with
[the recorded results](structure.csv). The stiffness solver and the
camera cable check reuse numerical routines from R5.
