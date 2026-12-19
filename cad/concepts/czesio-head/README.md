# Czesio head with OAK 4 D Wide

Open [Czesio-Head.FCStd](Czesio-Head.FCStd) in FreeCAD 1.1.4 with the
[repository models](../../../README.md#getting-started) available. The file
links [Czesio](../../assemblies/Czesio.FCStd) and the separate working
[Head](../../assemblies/Head.FCStd). It opens at the shoulders. Use **Fit all**
for the standing robot. The head follows the upright build at 1060 mm.
This inspection scene fixes the two assembly origins relative to each other.
Reposition the head if the torso moves at the waist.

| Neutral | 20° right, 5° down, 8° roll |
| --- | --- |
| ![Head on the Czesio shoulder plates](views/Head.png) | ![Head turned on the standing robot](views/Turn.png) |

The two outer stereo lenses form the eyes. A shallow crown, removable
temples and a separate vented jaw wrap around the camera. The open throat
lets the chin swing down in front of the neck. The cheek cutouts follow
the open plates on Czesio's arms. The shell spans about 166 × 139 × 132 mm
across, fore and aft, and vertically, excluding screw heads. The chin ends
31 mm below the pivot. The crown reaches about 1286 mm above the floor
in neutral. The body views show the standing robot with simplified finishes.

**Status — digital proof of concept for a fixed bench.** The next physical
test is a passive fixture with a camera mass dummy and a chin template.
The yaw output has to carry combined axial, radial and bending loads.
Obtain a load rating or provide separate support before loading the drive.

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
The lower output carries the platform directly. The side housings sit
between the saddles, 58 mm behind the yaw axis. The [outboard cranks](mechanics.md#outboard-cranks)
and 60 mm pushrods bring the neck width to 116 mm including screw heads.
The [mechanics and drive calculations](mechanics.md) compare the
balance, bearing loads, belt option and control of the two pushrods
with the ankles. The [camera guide](camera-and-wiring.md) gives the mount,
field of view and connection to the onboard computer.

## Working geometry and local detail

| Working assembly in profile | FreeCAD with the manufacturer's enclosure and drives |
| --- | --- |
| ![Crown, temple and chin in profile](views/Profile.png) | ![Local supplier solids with the opaque window](views/Supplier.png) |

The portable assembly uses the shared [camera](../../components/electronics/OAK-4-D-Wide.FCStd)
and [actuator](../../components/actuators/DM-J3507-2EC.FCStd) at their mounting
datums. The coloured illustrations use representative lenses and finishes.
For the original geometry, [import both supplier models](../../components/README.md#local-supplier-models)
and run [build_head_detail.FCMacro](../../../tools/build_head_detail.FCMacro).
Open `cad/supplier/Head-detail.FCStd`. This local assembly links the
45-solid Luxonis enclosure and three Damiao housings and output flanges.
The common enclosure has an opaque front window in FreeCAD. It defines
the mounting geometry only. Keep the local files together and move any
edited detail copy aside before regenerating it.

## Fit checks

[clearance.py](clearance.py) checks the rod datums at 27 poses and tests
the 108 linked parts and four wiring solids for intersections in neutral.
It samples selected moving pairs at 84 pitch and roll combinations in
5° steps and 121 yaw positions in 1° steps. The lifting-eye boxes include
washers and nuts. Nominal mesh distances locate places to check with gauges.

| Closest features | Sampled gap |
| --- | ---: |
| Fixed yaw drive and rotating platform | 1.00 mm |
| Crank and motor saddle | 1.00 mm |
| Rod and motor saddle | 2.05 mm |
| Rod and crank web, excluding the intended ball and pin | 3.50 mm |
| Rod and motor housing | 4.00 mm |
| Chin and pitch upright | 3.86 mm |
| Camera yoke group and upright | 5.44 mm |
| Side motor and lifting-eye box | 28.40 mm |
| Platform and lifting-eye box | 14.09 mm |
| Recessed mount and either chest plate | 26.00 mm |
| Fixed Ethernet bend and bridge slot | 2.60 mm |

The sweep uses the working models. Separate mesh checks with the supplier
enclosure give about 1.6 mm to either temple and 1.8 mm to the crown.
The bottom rail is a mating surface. These checks omit tolerances, flex,
moving shoulders, lifting lines, a live harness and impacts. The source
linkage's 60° downward target remains outside the tested assembly range.

## Bench sequence

1. **Fit without power.** Clamp the bridge to a rigid fixture. Check
   the rail taps, yaw carrier, flange runout, plugs and battery removal.
   Fit the dummy, rods and chin. Provide a mechanical catch for loss of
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
   yaw locked and a restrained dummy. Use low torque and speed over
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

Run from this directory. [neck.py](neck.py) needs NumPy. [loads.py](loads.py)
reads the working assembly. [clearance.py](clearance.py) additionally needs
python-fcl. Use an interpreter with FreeCAD's Python ABI. For example, on
Arch with FreeCAD 1.1.4, use an isolated environment outside the checkout.

```sh
uv venv --python /usr/bin/python --system-site-packages /tmp/neck-env
uv pip install --python /tmp/neck-env/bin/python numpy python-fcl
/tmp/neck-env/bin/python neck.py
PYTHONPATH=/usr/lib/freecad/lib /tmp/neck-env/bin/python loads.py
PYTHONPATH=/usr/lib/freecad/lib /tmp/neck-env/bin/python clearance.py
```

The [native head parts](../../parts/head) and assembly are the CAD sources.
Edit those documents in FreeCAD. Keep the geometry in [neck.py](neck.py)
and [placement.py](placement.py) aligned with the mounting datums. The
analysis scripts are offline tools. They send no motor commands.

The Czesio reference and markings are documented in the
[hardware notice](../../NOTICE.md).

[safety]: https://www.osha.gov/otm/section-4-safety-hazards/chapter-4
