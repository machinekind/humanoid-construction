# Czesio head with OAK 4 D Wide

Open [Czesio-Head.FCStd](Czesio-Head.FCStd) in FreeCAD 1.1.4 with the
[repository models](../../../README.md#getting-started) available. The file
links the Czesio torso. Hide **Crown, temples and chin** to inspect the
camera and hide **OAK 4 D Wide and M12** to see the cross. Hide **Czesio ·
torso reference** to see the underside of the bridge.

| Neutral | 20° right, 5° down, 8° roll |
| --- | --- |
| ![Head on the Czesio shoulder plates](views/Head.png) | ![Head turned on the standing robot](views/Turn.png) |

The two outer stereo lenses form the eyes. A shallow crown, removable
temples and a separate vented jaw wrap around the camera. The open throat
lets the chin swing down in front of the neck. The shell is about 178 mm
wide, 165 mm deep and 159 mm high. The chin ends 46 mm below the pivot.
The crown reaches about 1298 mm above the floor in neutral. The body views
show the standing robot with simplified finishes.

**Status — digital proof of concept for a fixed bench.** The solid model
resolves the packaging, motion geometry and routing space. The next physical
test is a passive fixture with a camera mass dummy, real cables and a chin
template. Load-bearing parts, retention, guards, stops and cable life need
physical validation before powered use.

## Operating target

| Axis | Source goal | Assembled bench target | Limiting feature |
| --- | --- | --- | --- |
| Yaw | ±85° | ±60° | External Ethernet loop, drive-lead twist and fixed stops at about ±64.8° |
| Pitch | 25° up to 60° down | 15° up to 40° down | Loop curvature looking up, chin approaching the front shield looking down |
| Roll | ±20° | ±15° | Combined jaw sweep and transverse movement of upper rod ends |

The model uses three 48 V DM-J3507-2EC drives. A 3:1 belt turns the deck
on a cross-roller ring. Two rear cranks and rigid pushrods tilt the camera,
jaw and crown together. The heaviest moving item is the 674 g camera.
The [mechanics and drive calculations](mechanics.md) give the mounting
coordinates, inverse kinematics, alternatives, motor loads and braking
allowance. The [camera and wiring guide](camera-and-wiring.md) gives
the clamp positions, cable selection criteria, PoE+ and CAN connections,
field of view and thermal checks.

| Drives with the face removed | Rear view at 60° left, 15° up, −15° roll |
| --- | --- |
| ![Rear cranks, rods and central fork](views/Drives.png) | ![Ethernet loop and actuator leads with shell removed](views/Harness.png) |

The blue lead is continuous from the rear M12 socket to the torso.
Use a 30 W active PoE+ injector with its data input connected to the
onboard computer. Reserve **370 mm of free lead** and at least **230 mm
behind the yaw axis** for the bench sweep. The external loop needs
protection against snagging. The paired drives use the Ø20 centre bore.

## Parts for a first build

| Qty | Item | First article |
| ---: | --- | --- |
| 1 | Head and load dummy | 144.8 × 42.5 × 67.3 mm camera block, weighted to 674 g. Add the shell, spine and rail masses. Match the measured centre of mass before dynamic tests. |
| 1 | Bridge | 6 mm aluminium, 125 mm row spacing, 10 mm hole pitch. Gauge all mounting faces with a template first. |
| 1 | Yaw set | RU42, two registered shoulders, 24T pinion, hollow 72T wheel, 200 × 6 mm belt at 2 mm pitch. Provide adjustment and a belt guard. |
| 3 | Drives | DM-J3507-2EC (48 V) with matched connectors, encoder feedback and CAN. Use Ø46 × 37.9 dummies for the passive fixture. |
| 1 | Upper assembly | Deck, two saddles, two pitch uprights, cross, Ø6 pins and shaft, four 6 × 12 × 4 bearings, camera cradle and front shield. Use aluminium for the structural plates and steel for the shafts. |
| 2 | Crank and rod sets | 40 mm cranks, 51 mm adjustable rods, four high-misalignment ball ends in total. Check the actual joint housings against the Ø9 envelopes. |
| 1 | Face set | Removable crown, two temples, visor returns and vented chin. Prototype in printed polymer. Start with the 2 mm crown and thin chin profiles in the model. |
| 1 | Vision and network | OAK-4-D-W, two bottom M4 fasteners, short M12 X to RJ45 lead, two split strain reliefs, 802.3at injector and onboard Ethernet link. |
| 1 | Drive installation | Protected [48 V motor branch](mechanics.md#48-v-supply), wiring and CAN interface, independent shutdown, gravity catch, output references and guarded travel stops. |

The file contains envelopes for purchased parts, joint centres, clamp and
plug space, and nominal mating surfaces. Select fastener lengths after
gauging thread depth. Detail tapped mounting feet, axial bearing retention,
shell tabs, removable cable clamps, belt adjustment and physical pitch/roll
stops on the measured hardware. The front shield alone leaves pinch points
exposed. The torso port block is a space claim for a compact jack. The
computer, converter and injector body are to be located in the torso.

## What was checked

[clearance.py](clearance.py) measures installed torso solids in FreeCAD,
then compares selected tessellated surfaces at 0.12 mm deflection. It
samples 84 pitch/roll pairs for the moving linkage and 468 combined poses
for the fixed structure and the Ethernet lead. The latter uses 40 capsules
per pose. The lifting-eye boxes include washers and nuts. The numerical
values below indicate where to put gauges. They do not include tolerance
stacks, moving shoulders, suspended lifting lines, fastener heads missing
from the model, flex under load or cable springback.

| Closest features | Sampled gap |
| --- | ---: |
| Yaw carrier ring to front plate / left shoulder drive | 2.94 / 4.74 mm |
| Fixed Ethernet turn to rear plate | 6.19 mm |
| Jack budget to battery | 4.68 mm |
| Crank boss to case beside the mating register | 1.00 mm |
| Rod end to crank web / upper clevis | 2.50 / 3.50 mm |
| Head shell to rotating mechanism including shield | 3.99 mm |
| Moving jacket to cable stay / shell | 2.79 / 6.33 mm |

At 15° roll, contact first appears at 43° down in a 1° sweep. At zero
roll it appears at 45°. This is why the 60° linkage result cannot be
used as an assembled limit. Removing the chin would defeat the face
design. A later geometry change would require new motion and wiring checks.

## Bench sequence

1. **Fit without power.** Clamp the bridge to a rigid fixture. Check
   the rail taps, yaw carrier, belt plane, plugs and battery removal.
   Fit the dummy, rods and chin. Provide a mechanical catch for loss of
   torque. Move slowly through neutral, each limit and every combined
   corner. Check ball cups, crank screws and the front shield with gauges.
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
   ratings, electrical protection and fall arrest first. Verify emergency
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

## Reproduce the checks or build a pose

Run from this directory. [neck.py](neck.py) needs NumPy.
[harness.py](harness.py) also needs SciPy. The clearance check additionally
needs python-fcl and FreeCAD's Python modules in the same interpreter.
For example, on Arch with FreeCAD 1.1.4 and a matching Python ABI, use
an isolated environment outside the checkout.

```sh
uv venv --python /usr/bin/python --system-site-packages /tmp/neck-env
uv pip install --python /tmp/neck-env/bin/python numpy scipy python-fcl
/tmp/neck-env/bin/python neck.py
/tmp/neck-env/bin/python harness.py
PYTHONPATH=/usr/lib/freecad/lib /tmp/neck-env/bin/python clearance.py
```

[geometry.py](geometry.py) constructs the solids. The saved model is a
snapshot. **Pose at build time** records read-only head and crank angles.
Run [build_head.FCMacro](build_head.FCMacro) to build another neutral
document with stock FreeCAD. To build a different snapshot, specify yaw,
pitch and roll in degrees. The example produces the side view in the
wiring guide.

```sh
/tmp/neck-env/bin/python harness.py --pose 0 40 15 > /tmp/neck-pose.json
CZESIO_HEAD_POSE=/tmp/neck-pose.json \
CZESIO_HEAD_OUTPUT=/tmp/Head-Nod.FCStd \
freecad "$PWD/build_head.FCMacro"
```

The macro writes a new file, defaulting to `Czesio-Head-Preview.FCStd`
beside the macro. Use a fresh output name and keep the link to the torso
resolvable. Run in a new FreeCAD session after editing the Python sources.
The analysis scripts are offline tools. They send no motor commands.

The Czesio reference and markings are documented in the
[hardware notice](../../NOTICE.md). The camera, bearing and drive envelopes
were constructed from the cited interface dimensions.

[safety]: https://www.osha.gov/otm/section-4-safety-hazards/chapter-4
