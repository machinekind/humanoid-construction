# Revision 2 assembly and inspection

Use the [inspection scene](Czesio-Head.FCStd) for space planning and the
[head](../../assemblies/Head.FCStd) for assembly work. The
[quantity list](bom.csv) counts each motor once and includes the ball
with each rod end. It excludes consumables, wiring, tools, the trial
camera substitute, the PoE injector and any additional power protection.
The controller rows have no mass estimate. The [drawing packet](drawings/Head-and-tray.pdf)
shows three linked projections per part, envelope dimensions and interface
notes. The nominal model uses cylindrical thread envelopes. A tapping
diameter, tap runout and surface treatment allowance must be specified
separately. Do not drill the nominal thread diameter as a tap pilot.

## Bench sequence

1. **Prepare the fixed stack.** Check the two 6 mm torso rails against
   the actual M4 pattern. Measure the cross-drilled end holes. Set the
   centred yaw motor on the underside of the motor plate and install
   its four M3×6 front case screws from above. Install the two output
   dowels and hub with six M3×8 screws before fitting the deck.
2. **Capture the ring.** Locate the inner ring on the seat, put the
   bearing in the lower outer cup, then join bridge, seat and motor
   plate with six M3×20 screws from below. Install both sleeved stop
   posts. Keep the outer cup supported until the deck clamps it. Check
   face runout and starting torque on the actual ring. A matched
   shoulder and shims are required before tightening the complete stack.
3. **Assemble the cross on the bench.** Press each bearing through the
   ring being fitted. Seat the two roll bearings in the cross and insert
   the two spacers inside the carrier ears. Pass the roll shaft through
   the complete stack and fit both retaining washers and end screws.
   The rear screw must precede the lug beam. Fit the cross journals in
   the pitch bearings, bring the two uprights on from opposite sides
   and fit the pitch keepers. Add the brace, adhesive faces and roll
   facing. Check free movement with the rods absent.
4. **Build the deck from both sides.** Fit the keyed feet of the fork
   and the two identical saddles. Tighten the eight recessed screws
   from below before mating the deck to the turntable. Install the
   transverse tie and the underside stop dog. Fit the two compliant
   bushes and upper outer clamp. Lower the deck along the two drive
   dogs. Fit the six M3×20 screws from above on the 82 mm pitch circle.
   Check the 1 mm nominal axial clearance at the dog tips and the
   rotating rim gap. Confirm the jaws of the coupling transmit torque
   without binding the two rotation axes together.
5. **Add the rear drives.** Seat each motor from inside with the case
   facing the centre. Use four 0.5 mm washers and four M3×10 screws
   per case. Install the two pins, then six M3×16 screws per crank.
   A case-to-case gap of 10.2 mm limits inward movement. To change one
   motor, support the head, disconnect that rod and crank and remove the
   front screws. Use the gap to disengage the register and withdraw
   the motor upwards with the crown and any obstructing shell removed.
   Trial-fit the real drive connector before relying on this path.
6. **Attach the face and rods.** Bolt the lug beam to the spine after
   both roll keepers. Attach the rail to the spine from above before
   seating the camera. Set each M3 RH/LH stud to 53 mm between ball
   centres. Clock the socket faces, check the thread depth and lock
   both nuts against their sockets. Fit each lower M3×12 from inside,
   the upper M3×12 from outside with its narrow spacer. A short key
   fits between the opposing pins. Hold the face in a fixture while
   removing either rod. Check free swivel after tightening.
7. **Install the dummy first.** Attach the [674 g substitute](../../parts/head/Neck-OAK-Dummy.FCStd)
   with two M4×8 screws into its bottom holes. For inspection in a copy
   of Head, change the `Oak` link to the dummy Body and preserve the
   placement. The block approximates static mass and centre only.
   Fit the cheeks, jaw and crown. For the actual OAK, remove the
   crown first, disconnect the rear plug, support the camera and release
   the two M4 screws from below. Remove the cheeks if necessary to
   lift the enclosure without scraping the fins. Verify both mating
   pads and repeat the [optical checks](camera-and-wiring.md).
8. **Install on a supported torso.** Suspend the populated controller
   tray first. Lower the complete head onto the inner eight positions.
   Use an alignment fixture referenced to the front rail and centre
   plane before tightening. The clearance holes alone do not ensure
   repeatable camera alignment. Check the extrinsics after refitting.

## Service access

[clearance.py](clearance.py) checks axial space for all 88 head screws
at their intended assembly stage. The extraction test uses the maximum
head radius plus 0.04 mm and the nominal screw length plus 1 mm.
A 35 mm straight driver envelope is Ø3 for M3 and Ø4 for M4. For the
eight bridge screws the Ø4 reach is 118 mm. This covers the shaft of
the tool. Verify finger clearance, elbows and handles with the actual
tools. The low-head fastener model omits its drive recess.

| Operation | Necessary access |
| --- | --- |
| Lift the entire head | Support the module and isolate its supply. Disconnect the leads. Reach the rear right pair at yaw −60°, rear left pair at +60°, and the front four in neutral. If yaw cannot move, the rear cases leave about 44 mm of overhead space in neutral. Verify a short driver. Remove the eight screws and lift vertically. |
| Remove electronics | Remove the head, disconnect both boards and remove the four outer M4 screws. Keep the tabs on the rail tops, slide 6 mm towards −Y and lift. Reverse the sequence to fit the module. |
| Change the battery | Support the torso independently of its side plate. Clear the arm, strap and leads. Remove the left RB000157_01 and its fasteners. The nominal pack can translate 180 mm along +Y through the plate opening. The check covers the rigid chest and new components. The front rail is flush to the pack, so establish real sliding clearance first. |
| Access lifting points and controls | The moving platform clears the lifting-eye bounds by at least 17.44 mm in the sampled range. The tray clears the carry handle by 7.32 mm and the emergency stop body by 5.88 mm. Verify access with fingers, actual shackles, slings and rear plugs before use. |

The Pi plug allowances are 20 × 12 × 7 mm at USB-C and 15 × 35 × 13 mm
at Ethernet. Trial-fit them through the frame openings with the shoulder
fitted. Remove the plugs before sliding the tray. Check cooling, card
access, insulation and retention of both boards. Protect the Pi with an
appropriate low-voltage supply.

## Fabrication holds

| Item | Nominal choice | Release check |
| --- | --- | --- |
| Turntable | Turn both annuli and their registers from common datums. Machine bolt circles in a second operation. | Check THK clamp, runout and housing requirements. The model shows nominal contact on a common plane. Machine a controlled clamp gap for actual ring width so the shoulders cannot bottom before clamping. Check axial float, radial error and load sharing after anodising. |
| Uprights and saddles | Repeated 6 mm webs with wider feet, stepped seats and keys. Side operations for foot threads and ties. | Machine both upright bearing seats in a common fixture. Allow for finish buildup. Check thin walls at the saddle foot and cutter access at internal corners. |
| Cross and shaft | Two pitch journals and two roll bearing seats. Machined shoulders, collars, M3 retainers and keeper washers. | Establish a locating side and a floating side. Dimension the fits and outer-ring retention after selecting bearing tolerances. The CAD stack has nominal contact. Avoid trapping both rings with uncontrolled preload. |
| Rail, spine and beam | Three machined pieces replace a deep monolithic yoke. | Verify the thin rail floor under the recessed heads and both thread margins. Confirm milling tool access at the integral followers and pin roots. |
| Pins and bushes | Two dowels per motor output and two integral yaw dogs. | Check flange clocking, hole depths, actual dowel fit and backlash. Specify retention of bushes, posts and elastomer facings. |
| Printed shell and tray | PA12 with integral bosses. | Allow for shrinkage and actual inserts. Proof the bosses in pull-out and creep at temperature. Avoid a threaded insert breaking through to a PCB. The cosmetic shell has no fall rating. |

### Fastener depth budget

Dimensions below use the under-head grip in the model. Effective threads
can be shorter due to chamfers, blind ends, thread relief and screw length
tolerance. Check each sample before selecting tightening torque and locking
method.

| Joint | Fastener | Grip, mm | Nominal entry, mm |
| --- | --- | ---: | ---: |
| Head bridge to torso | Low M4×10 | 4.4 | 5.6 |
| Tray ear to torso | M4×10 | 4 | 6 |
| RBE with insulating washer | M3×8 | 3.13 | 4.87 |
| Pi 5 | M2.5×8 | 1.6 | 6.4 |
| Yaw case | M3×6 | 2 | 4 |
| Inner clamp | M3×20 | 16.2 | 3.8 |
| Outer clamp | M3×20 | 11.8 | 8.2 |
| Yaw output hub | M3×8 | 4 | 4 |
| Rear case with washer | M3×10 | 5.5 | 4.5 |
| Crank to flange | M3×16 | 12 | 4 |
| Lower / upper ball | M3×12 | 6 / 7 | 6 / 5 |
| Camera | M4×8 | 5 | 3 |

The lower pin and tray screws have no nominal reserve through the mating
thickness. Check tip clearance and available full threads, particularly
at cross-drilled rail ends. The camera, all motor holes, both rod-end
sockets and the 3.8 mm inner-clamp engagement need explicit approval
before the first powered test.
