# Czesio head with OAK 4 D Wide

Open [Czesio-Head.FCStd](Czesio-Head.FCStd) in FreeCAD 1.1.4 with the
[repository models](../../../README.md#getting-started) available. The file
links [Czesio](../../assemblies/Czesio.FCStd), the removable
[controller tray](../../assemblies/Controllers.FCStd) and the working
[Head](../../assemblies/Head.FCStd). It opens at the shoulders. Use **Fit all**
for the standing robot. The head follows the upright build at 1060 mm.
This inspection scene fixes the three assembly origins relative to each other.
Reposition both modules if the torso moves at the waist.

| Neutral | 20° right, 5° down, 8° roll |
| --- | --- |
| ![Head on the Czesio shoulder plates](views/Head.png) | ![Head turned on the standing robot](views/Turn.png) |

The two outer stereo lenses form the eyes. A shallow crown, removable
temples and a separate vented jaw wrap around the camera. The open throat
lets the chin swing down in front of the neck. The cheek cutouts follow
the open plates on Czesio's arms. The shell spans 162 × 123 × 116 mm across,
fore and aft, and vertically, excluding screw heads. The chin ends
22 mm below the pivot. The crown reaches 1269 mm above the floor
in neutral. The body views show the standing robot with simplified finishes.

**Revision 3 is a digital prototype.** The [one-head estimate](cost.md)
is **PLN 17,947.35 gross**, down PLN 2,001.30 from R2 on the same
basis. The OAK 4 D Wide, independent THK yaw bearing and three 48 V
drives stay in the design. Machining falls from 41 pieces to 25.
A flat pinned hub, paired 6 mm uprights and saddles, standard studs
and three identical sleeved stops reduce the number of custom parts.

The installed head is an estimated 2.156 kg before wiring, 156 g above
the design goal. It has 157 installed pieces including 89 screws. The
164 CAD links also represent three output flanges and four captive balls
separately. The [mechanical assessment](mechanics.md) covers loads,
deflection and limits. The [walking study](gait.md) covers a simulated
RPO with the head payload. Physical bench tests and robot trials are open.

- [Compare R4 with fixed tilt drives and head-mounted yaw](r4/README.md)
- [Inspect R5 with a lower camera, lighter hood and three travel stops](r5/README.md)
- [Inspect R6 with recessed tilt drives and a vented chin](r6/README.md)
- [Inspect R7 with both tilt drives inside the torso and a continuous face](r7/README.md)
- [Assembly order and inspection requirements](assembly.md)
- [Purchasing and fabrication quantities](bom.csv) and [priced R3 order](cost-r3.csv)
- [26 head sheets and the tray appendix in PDF](drawings/Head-and-tray.pdf)
  and [linked FreeCAD drawings](drawings). These give nominal dimensions,
  hole patterns and notes for review. Release awaits fits, manufacturing
  tolerances, material certificates and physical checks.
- [Camera mass substitute](../../parts/head/Neck-OAK-Dummy.FCStd)
  for a passive bench fixture. It is an alternative to the OAK in this test
  and is excluded from the installed BOM.

## Move the head

1. Open [Head.FCStd](../../assemblies/Head.FCStd). The bridge is grounded.
   The motor cases move with their mounting plates. Their flanges move
   with the yaw platform or the two cranks. Each screw follows its host.
2. Select **Joint angles** and set **Yaw Angle**, **Pitch Angle** and
   **Roll Angle**. Use **Use Angles** and **Solve Assembly** as in
   [the legs](../../assemblies/README.md#move-a-joint). Hide **Head wiring**
   for motion. Turn off **Use Angles** to drag the assembly.
3. For large changes run [position_head.FCMacro](position_head.FCMacro)
   in the active head document after entering the angles. It initializes
   the forward crank solution, hides the neutral cable off centre and
   checks both rod ends after solving. FreeCAD alone can change branches
   or fail on a large jump. The macro needs NumPy and leaves saving to
   the user. Recompute the inspection scene to see the new pose.
4. To inspect the mechanism hide **Camera yoke and face** or toggle
   individual links within that group. Use **MountFrame** and
   **OppositeFrame** on each rod to inspect its two joints.

| Axis | Source goal | Assembled bench target | Positive direction |
| --- | --- | --- | --- |
| Yaw | ±85° | ±60° | Look left about +Z |
| Pitch | 25° up to 60° down | 15° up to 40° down | Look down about +Y |
| Roll | ±20° | ±15° | Lower the right ear about +X |

| Rear drives with the face removed | Side view at 40° down and 15° roll |
| --- | --- |
| ![Recessed yaw and two forward cranks](views/Drives.png) | ![Lower edge of the chin passing the fork](views/Nod.png) |

All three drives use the [48 V J3507 variant](mechanics.md#48-v-supply).
The central motor turns the independently supported platform through
a two-pin coupling. The side housings sit between the saddles, 55 mm
behind the yaw axis. The [outboard cranks](mechanics.md#outboard-cranks)
and 53 mm pushrods bring the neck width to 116 mm including screw heads.
The [camera guide](camera-and-wiring.md) gives the mount, field of view
and connection to the onboard computer.

## Torso electronics

| RBE V2.0 above the tray | Raspberry Pi 5 underneath |
| --- | --- |
| ![Removable tray with RBE](views/Controllers.png) | ![Inverted Pi with connector and cooler allowances](views/Pi.png) |

[Controllers.FCStd](../../assemblies/Controllers.FCStd) hangs from the
outer four M4 positions on the two chest rails. The upper RBE mounting
pattern is centred at (2, 5, −35) mm. The lower Pi mounting pattern is
centred at (21, 12, −60) mm. The Pi model represents the board, mounting
pattern, ports and cooler clearance. Verify the actual peripherals.
The detailed [controller notes](../../components/README.md#raspberry-pi-5-and-rbe-on-czesio)
include the board reference.

The yaw case clears the RBE vertically by 4.97 mm, or 5.27 mm against
the original RBE placement alone. The Pi has 7.68 mm to the battery,
6.32 mm to the stop block and 2.14 mm to the left shoulder. Unplug the
boards, remove the head and slide the unbolted tray 6 mm towards the
robot's right before lifting it. The shoulder obstructs a straight lift.
The separate PoE injector and its fasteners still need a measured envelope.

## Working geometry and local detail

| Head in profile | Manufacturer's enclosure and three drives |
| --- | --- |
| ![Crown, temple and chin in profile](views/Profile.png) | ![Local supplier solids with the tinted front glass](views/Supplier.png) |

The individual parts use the library's grey **Flat Lines** view. In the
assemblies, the PA12 shell and tray take their face colour from Czesio's
front plate (`RB000171_01`). The anodised neck parts match the shoulder
brackets (`RB000160_02`). The renders show a matte finish on the PA12.

| OAK 4 D Wide front glass | Rear heat sink and connectors |
| --- | --- |
| ![Three lens openings and RGB light in the silver frame](views/Camera.png) | ![Cooling fins, M12, M8 and USB-C connectors](views/Camera-Rear.png) |

The portable assembly uses the shared [camera](../../components/electronics/OAK-4-D-Wide.FCStd)
and [actuator](../../components/actuators/DM-J3507-2EC.FCStd) at their mounting
datums. The renders use the Luxonis enclosure. The [camera finishes](../../components/README.md#oak-4-d-wide)
follow the product photographs. The lenses and cyan RGB light are illustrative.
For the original geometry, [import both supplier models](../../components/README.md#local-supplier-models)
and run [build_head_detail.FCMacro](../../../tools/build_head_detail.FCMacro).
Open `cad/supplier/Head-detail.FCStd`. This local assembly links the 43
installed Luxonis solids and three Damiao housings and output flanges.
The alternate glass and adhesive stay outside the installed camera body.
Keep the local files together and move any edited detail copy aside before
regenerating it.

## Fit checks

[clearance.py](clearance.py) checks the rod datums at 27 poses and tests
all 164 linked parts and the [Ethernet lead](camera-and-wiring.md#connection-to-the-torso)
for interference in neutral. Internal pairs use 84 pitch and roll
combinations in 5° steps. The camera, shell and
carrier also turn across 13 yaw samples at every combination. The
platform and rear drives use 121 yaw samples. Lifting-eye bounds include
washers and nuts. These are sampled clearances, with designed contacts,
seated hardware and the neutral lead excluded from moving pairs.

| Closest features | Sampled working gap |
| --- | ---: |
| Roll follower and facing | 0.47 mm |
| Yaw hub and motor plate | 0.595 mm |
| Pitch follower and facing | 0.65 mm |
| Upper socket and lug assembly | 0.74 mm |
| Crank and saddle hardware | 0.995 mm |
| Rod and crank web | 1.04 mm |
| Rotating platform and stationary foundation | 1.50 mm |
| Rod and motor saddle | 2.43 mm |
| Camera carrier and upright | 3.76 mm |
| Rod and platform | 4.51 mm |
| Chin and pitch upright | 4.56 mm |
| Platform and torso bounds | 17.44 mm |
| Side motor and torso bounds | 30.39 mm |

A separate overtravel check extends to −17.5° and +43° pitch and
±17.9° roll, ignoring contact at the stops themselves. The jaw still clears
the fork by 1.13 mm. The upper cup has 0.54 mm nominal clearance.
[Rod rotation](mechanics.md#inverse-kinematics) can consume this gap.
Gauge both sides under load, check the ±5° spin limit and verify stopping
distance before allowing any approach to these limits.
The public model omits thread forms, elastic deformation and wiring motion.
A separate mesh check on the local Luxonis STEP gives 1.65 mm to the
temples, 1.72 mm to the crown and 2.76 mm to the jaw. The rail is an
intended mating surface. Allow for print tolerance and real connector sizes.

## Bench sequence

1. **Fit without power.** Clamp the bridge to a rigid fixture. Check
   the rail taps, yaw carrier, flange runout, plugs and battery removal.
   Fit the rods, supported OAK and chin. Provide a mechanical catch for loss of
   torque. Move slowly through neutral, each limit and every combined
   corner. Check ball cups, crank screws and the uprights with gauges.
2. **Measure balance and drag.** Weigh the assembled moving head and
   measure its centre in two orientations. Recompute the loads with the
   actual values. Pull at a known lever arm with and without cables.
   The sizing allowances of 0.08 and 0.05 Nm for pitch and roll correspond
   to 0.8 and 0.5 N at a 100 mm lever. If exceeded, reroute or resize.
3. **Prove the links.** Install a marked dummy cable, then the candidate
   harness. Check the complete arc through reversals, including the
   overhang near the rear controls. Stop for contact, tension at the M12,
   local kinks or a radius below the cable supplier's limit. Verify
   computer connectivity and edge coverage with the real camera stationary.
4. **Commission behind a barrier.** Resolve retention, hard stops, cable
   ratings, [bus voltage limits](mechanics.md#48-v-supply), electrical
   protection and fall arrest first. Verify emergency
   stop, watchdog and safe restart with the load supported. Start with
   yaw locked and the head restrained. Use low torque and speed over
   ±5°, check mirrored signs and enable both cranks as a pair. With
   qualified leads, add yaw. Approach the target limits only after
   validating stopping margins. Isolate energy before adjustment.
   See [robot test and safeguarding guidance][safety].
5. **Accept or revise.** During a proposed 1,000 slow mixed cycles and a
   30 minute hot hold, log temperatures, position error, current,
   network renegotiations, CRC errors and frame loss. Require no contact,
   rising error trend, link resets, new cable damage or camera throttling.
   Check the screws and backlash again. This screens the prototype.
   Establish duty-cycle life and whole-body dynamics before walking.

## Reproduce the checks

Run from this directory using an interpreter matching FreeCAD's Python
ABI. An Arch Linux example with an environment outside the checkout follows.

```sh
uv venv --python /usr/bin/python --system-site-packages /tmp/neck-env
uv pip install --python /tmp/neck-env/bin/python numpy python-fcl
export PYTHONPATH=/usr/lib/freecad/lib
/tmp/neck-env/bin/python verify.py
/tmp/neck-env/bin/python loads.py --sensitivity
```

[verify.py](verify.py) runs the CI checks for the native assembly, installed face colours,
fixture, drawing links, BOM, prices, frozen and moving inertias, inverse
kinematics, loading, interference, tool paths and controller placement.
After a deliberate design change use `verify.py --write-bom`, `cost.py --write` and
`loads.py --urdf head-locked.urdf --mjcf head-inertia.xml` to update
the derived files. Review the differences and rerun verification.
The [finite-element study](mechanics.md#part-stiffness) and the
[locomotion experiment](gait.md) have separate dependencies.

The [native head parts](../../parts/head) and assembly are the CAD sources.
Edit those documents in FreeCAD. Keep the geometry in [neck.py](neck.py)
and [placement.py](placement.py) aligned with the mounting datums. The
analysis scripts are offline tools. They send no motor commands.

The Czesio reference and markings are documented in the
[hardware notice](../../NOTICE.md).

[safety]: https://www.osha.gov/otm/section-4-safety-hazards/chapter-4
