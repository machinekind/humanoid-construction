# Revision 3 assembly and inspection

Use the [inspection scene](Czesio-Head.FCStd) for space planning and the
[head](../../assemblies/Head.FCStd) for assembly work. The
[quantity list](bom.csv) counts each motor once and includes the ball
with each rod end. It excludes consumables, wiring, tools, the PoE
injector and any additional power protection.
The controller rows have no mass estimate. The [drawing packet](drawings/Head-and-tray.pdf)
shows three linked projections per part, envelope dimensions and interface
notes. The nominal model uses cylindrical thread envelopes. A tapping
diameter, tap runout and surface treatment allowance must be specified
separately. Do not drill the nominal thread diameter as a tap pilot.

## Bench sequence

1. **Prepare the fixed stack.** Check the two 6 mm torso rails against
   the actual M4 pattern. Measure the cross-drilled end holes. Set the
   centred yaw motor on the underside of the motor plate and install
   its four M3×6 front case screws from above. Support the separate
   4 mm hub and fit two Ø4×12 drive pins flush on the flange side.
   Check flushness and retention before fitting the two Ø3×7 locating
   dowels and six M3×8 flange screws. Keep press loads off the gearbox.
2. **Capture the ring.** Rest the seat and lower cup on separate supports.
   Locate the inner ring on the seat and the outer ring in the cup.
   Lower the motor through the centre. Engage the Ø49 pilot and join
   bridge, seat and motor plate with eight M3×25 screws from below.
   Tighten in three or four opposed passes. Gauge the inner clamp and check drag.
   Keep the cup supported. Slide a sleeve over each of two ISO 7379
   5×16 M4 shoulders and seat the screws in the bridge from above.
3. **Assemble the cross on the bench.** Press each bearing through the
   ring being fitted. Seat the two roll bearings in the cross and insert
   the two collars inside the carrier ears. Pass the roll shaft through
   the complete stack. Fit a plain M3 washer and M3×6 screw at each end.
   The rear screw must precede the lug beam. Fit the pitch bearings in
   the uprights, bring the uprights onto the journals from opposite
   sides and fit the same washer and screw at each end. Seat the brace
   with four M3×14 screws. Fit the pitch pads and roll facing. Check
   end float and free movement with the rods absent.
4. **Build the deck from both sides.** Seat the keyed feet of the fork
   and the two identical saddles. Keep the motor screw recesses outboard.
   Tighten eight recessed M3×10 screws from below. Fit the third sleeve
   and shoulder screw from below at Y +51. Install both flanged bushes
   from above. Hold the upper clamp in the Ø76 cup and lower the deck,
   aligning its circular groove and both drive pins without force. Fit
   eight M3×20 screws from above on the 82 mm pitch circle. Check the
   outer clamp gap, running torque, 1 mm clearance at both pin tips
   and 1.5 mm between cup and bridge. Check both stops by hand.
5. **Add the rear drives.** Seat each motor from inside with the case
   facing the centre. Use four M3×8 screws per case, directly in the
   spotfaces. Install the two pins, then six M3×16 screws per crank.
   A case-to-case gap of 10.2 mm limits inward movement. To change one
   motor, support the head, disconnect that rod and crank and remove the
   front screws. Use the gap to disengage the register and withdraw
   the motor upwards with the crown and any obstructing shell removed.
   Trial-fit the real drive connector before relying on this path.
6. **Attach the face and rods.** Bolt the lug beam to the spine after
   both roll retainers. Attach the rail to the spine from above before
   seating the camera. Use two right-hand KBRM-03 ends and two nuts on
   each M3×30 stud. In a two-pin gauge set 53 mm between ball centres
   and parallel socket faces. Start with 7 mm engagement per end, leaving
   1 mm nominal depth in each socket. Hold the stud while locking the
   nuts, then remeasure. Adjust off the head. Turning the installed stud
   moves engagement from one end to the other. Fit each lower M3×12 from
   inside. From outside, slide an M3×16 through a 2.5 mm steel spacer,
   the upper ball and a second identical spacer into the flat end of
   the lug beam. A short key fits between the opposing pins. Check
   that each Ø3.7 spacer sits fully on the ball and clears the socket.
   Chamfer both bore edges 0.10 × 45° to clear the screw fillet in
   either orientation. Check the actual under-head radius and the
   remaining flat contact on the insert. Hold the face in a fixture
   while removing either rod. Check free swivel after tightening.
7. **Mount the OAK 4 D Wide.** Support the housing on both pads of the
   rail. Verify the available thread depth before installing the two
   M4×8 screws from below. Fit the cheeks, jaw and crown. For service,
   remove the crown first, disconnect the rear plug, support the camera
   and release both screws. Remove the cheeks if necessary to lift the
   enclosure without scraping the fins. Verify both mating pads and
   repeat the [optical checks](camera-and-wiring.md).
8. **Install on a supported torso.** Suspend the populated controller
   tray first. Lower the complete head onto the four M4 positions at
   X ±62.5 and Y ±20. Use an alignment fixture referenced to the front
   rail and centre plane before tightening. The clearance holes alone
   do not ensure repeatable camera alignment. Check the extrinsics
   after refitting.

## Measure before applying power

- **Yaw bearing.** Measure ring width, shoulder heights, pilot diameters
  and runout after finishing. Start with Ø60 g6 and Ø76 H7 subject to
  [THK fit selection][fits]. The Ø49 step enters 2 mm. The upper Ø76
  pilot enters the cup 1 mm. The inner and outer flange faces each have
  a 0.50 mm nominal gap while their shoulders contact the ring. Probe
  around both circles. Reject a bottomed flange, loose race or tilted
  seat. Compare starting torque and runout before and after each
  [opposed tightening pass][fitment]. Orient the RAU filler plug away
  from the peak load zone. [THK recommends steel presser flanges][clamp]
  and calls for consultation on RAU bolt sizes and counts. Confirm the
  stiffness of these aluminium flanges, eight M3 positions per race
  and preload with THK before specifying bolt torque. Do not copy the
  steel housing torque table.
- **Deck and stops.** Gauge the four 16 × 6 × 1.5 tongues in their
  16.2 × 6.06 × 1.65 pockets. Require full seating on the flat feet,
  clear of pocket floors and corner radii. Confirm shoulder seating and
  thread relief against the [ISO 7379 dimensions][shoulder]. Each
  15.5 mm sleeve has 0.5 mm axial freedom. Check that the elastomer
  touches first in both directions and stays captured under reversal.
- **Pitch and roll.** Match journals to the measured bearing stack and
  shaft length to the ear span. Target 0.05 mm under each Ø7 × 0.5
  washer with the mechanism centred. Verify the screws clamp the
  journal ends. Gauge total travel and confirm that no washer rubs a
  shield or locks a bearing when the screws are tight.
- **Matched rods.** With a symmetric socket a half turn changes length
  by 0.25 mm. Select pairs within 53 ±0.125 mm after locking. Measure
  both, check engagement and calibrate the actual neutral. Reject a
  short thread, bottomed stud, forced ball angle or nut creep. Sweep
  both directions with the real screws and a supported load. Mark each
  socket relative to the crank pin. Check that the marks stay within
  ±5° about the rod axis through repeated reversals. The model allows
  0.56 mm in service and 0.36 mm in overtravel at that offset. Require
  measured positive clearance throughout braking, including flex and
  measurement uncertainty. If the cups drift further, bind or mark a
  spacer, stop and resolve rotation or reduce travel before powering.
  Verify spacer bearing pressure and clamp loss on the polymer insert.

## Service access

[clearance.py](clearance.py) checks axial space for all 89 head screws
at their intended assembly stage. The extraction test uses the maximum
head radius plus 0.04 mm and the nominal screw length plus 1 mm.
A 35 mm straight driver envelope is Ø3 for M3 and Ø4 for M4. For the
four bridge screws the Ø4 reach is 118 mm. This covers the shaft of
the tool. Verify finger clearance, elbows and handles with the actual
tools.

| Operation | Necessary access |
| --- | --- |
| Lift the entire head | Support the module and isolate its supply. Disconnect the leads. Reach the rear right at yaw −60°, rear left at +60°, and the front pair in neutral. If yaw cannot move, the rear cases leave about 44 mm of overhead space in neutral. Verify a short driver. Remove the four screws and lift vertically. |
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
| Turntable | Turn both annuli and their registers from common datums. Machine bolt circles in a second operation. | Check THK clamp, runout and housing requirements. Match both 0.50 mm gaps to actual ring width. Check axial float, radial error and load sharing after anodising. |
| Uprights and saddles | Paired 6 mm plates, keyed and edge tapped. Machine the motor spotfaces from the outside. | Machine both upright bearing seats in a common fixture. Allow for finish buildup. Check thin walls at the saddle foot and cutter access at internal corners. |
| Cross and shaft | Two pitch journals and two roll bearing seats. Machined shoulders, collars, M3 screws and plain washers. | Establish a locating side and a floating side. Dimension the fits and outer-ring retention after selecting bearing tolerances. Avoid trapping both rings with uncontrolled preload. |
| Rail, spine and beam | Three machined pieces replace a deep monolithic yoke. | Verify the thin rail floor under the recessed heads and both thread margins. Confirm milling tool access at the integral followers and lug taps. |
| Pins and bushes | Two dowels per motor output and two fitted Ø4 yaw pins in the hub. | Check flange clocking, hole depths, actual dowel fit and backlash. Specify retention of bushes, posts and elastomer facings. |
| Printed shell and tray | PA12 with integral bosses. | Allow for shrinkage and actual inserts. Proof the bosses in pull-out and creep at temperature. Avoid a threaded insert breaking through to a PCB. The cosmetic shell has no fall rating. |

### Fastener depth budget

Dimensions below use the under-head grip in the model. Effective threads
can be shorter due to chamfers, blind ends, thread relief and screw length
tolerance. Check each sample before selecting tightening torque and locking
method.

| Joint | Fastener | Grip, mm | Nominal entry, mm |
| --- | --- | ---: | ---: |
| Head bridge to torso | M4×10 | 4.8 | 5.2 |
| Tray ear to torso | M4×10 | 4 | 6 |
| RBE with insulating washer | M3×8 | 3.13 | 4.87 |
| Pi 5 | M2.5×8 | 1.6 | 6.4 |
| Yaw case | M3×6 | 2 | 4 |
| Inner clamp | M3×25 | 19.5 | 5.5 through 5 |
| Outer clamp | M3×20 | 10.8 | 9.2 |
| Yaw output hub | M3×8 | 4 | 4 |
| Yaw stops | Ø5×16 shoulder, M4 | 16 | 8 through 6 |
| Fork and saddle feet | M3×10 | 2.8 | 7.2 |
| Fork brace | M3×14 | 6 | 8 |
| Roll and pitch retainers | M3×6 | 0.5 | 5.5 |
| Rear case | M3×8 | 4 | 4 |
| Crank to flange | M3×16 | 12 | 4 |
| Lower ball | M3×12 | 6 | 6 |
| Upper ball, two 2.5 mm spacers | M3×16 | 11 | 5 |
| Camera | M4×8 | 5 | 3 |

The lower pin and tray screws have no nominal reserve through the mating
thickness. Check tip clearance and available full threads, particularly
at cross-drilled rail ends. The camera, all motor holes, both rod-end
sockets and both clamp patterns need explicit approval before
the first powered test. Check the 0.5 mm inner screw projections above the
plate and 2 mm projections beyond the shoulder screw taps.

[clamp]: https://www.thk.com/eu/en/products/cross_roller_ring/cross_roller_ring/design/0002/
[fits]: https://www.thk.com/in/en/products/cross_roller_ring/cross_roller_ring/design/0001/
[fitment]: https://www.thk.com/jp/en/products/cross_roller_ring/cross_roller_ring/maintenance/0001/
[shoulder]: https://www.elesa-ganter.pl/siteassets/PDF/PL/ISO%207379.pdf
