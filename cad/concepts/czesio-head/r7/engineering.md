# R7 engineering assessment

[Model and views](README.md) · [Parts](bom.csv) · [Drive loads](comparison.csv) · [Part deformation](structure.csv)

## Geometry and load path

The datum is at the top of the torso rails, nominally 1,060 mm above the
floor. X points forward, Y left and Z up. Dimensions are in millimetres.
The source is the [installed FreeCAD assembly](Czesio-with-R7.FCStd).
The bridge and controller frames share its rail placement. The neutral
[sections](installed/Sections.svg) cut through both drive axes at
$x=32$ and through one drive and both board envelopes at $y=20$.

| Interface | Location or extent | Reason |
| --- | --- | --- |
| Front and rear bridge taps | $(62.5,\pm20)$ and $(-62.5,\pm30)$ | Leave the rear centre for the RBE carrier |
| RBE carrier taps | $(-62.5,\pm10)$ | Mount the vertical card independently of the head |
| Pi carrier on the rear wall | $(-65.5,-12,-77.286)$ and $(-65.5,57,-77.286)$ | Reuse two M4 holes below the handle |
| Fixed output faces | $(32,\pm46,-26)$ | Both 46 mm cases fit below the rails with a 16.2 mm back gap |
| Tilt intersection | $O=(29,0,64)$ | The two posts straddle the moving motor |
| Pitch and roll bearing centres relative to $O$ | $(0,\pm36.5,0)$ and $(\pm35,0,0)$ | Keep the cheek sweep outside the trunnion heads |
| Yaw output relative to $O$ | $(0,0,26.9)$ | Support the optical bench directly on the upright motor |
| OAK mounting holes relative to $O$ | $(-10,\pm37.5,39)$ | Bring the heavy optical unit close to the yaw axis |

The [lower mechanism](lower.py) carries each drive on a six-millimetre
hanger. Both connector cut-outs face aft. Rear cranks leave the front
rail available to support the [gimbal](cardan.py). Two transverse
arms on the moving yoke take the upper rod ends. The rear beam, roll
seats, stop faces and motor mounting plate form one machined part.
The yaw housing pitches and rolls with the yoke. Only the output flange,
bench, camera and face rotate about local Z. The shell carries no actuator
reaction or optical registration load.

The pivot and both post bearings moved down by 15 mm from the first R7.
Shortening both links by the same amount keeps the fixed shafts low in
the chest. In neutral the chin is 73.7 mm above the rail plane. The front
guard bolts to the bridge at $y=\pm31$, $z=3$. Its open upper edge
admits a short key to each front rail screw. The lower rear relief clears
the crank at overtravel. The guard adds 10.22 g to the fixed base.

The [two board mounts](cassette.py) replace the original flat controller
tray and its hardware. The RBE spans $x=-51.87$ to $-38.87$ and
$z=-41.38$ to $+35.41$. Its carrier supports the guides, with an offset
arm through the 38 mm central opening in the bridge. The Pi faces aft
at $x=-93.50$ to $-73.50$, $y=\pm44.30$, $z=-164.60$ to $-107.00$.
The lid reaches $x=-100$ and its screw heads $x=-103$. The carry handle
reaches $x=-103.5$. Check the exposed RBE, side openings and cooling
with the actual boards fitted.

## Kinematics

The head orientation in the rail frame is
$R_y(p)R_x(r)R_z(\psi)$ for pitch $p$, roll $r$ and local yaw $\psi$.
The two fixed motors share the pitch and roll work. For side
$s=+1$ on the left and $s=-1$ on the right, in the pivot frame,

$$
\begin{aligned}
A_s &= R_y(p)R_x(r)(-40,54s,-21)^T,\\
C_s &= (3,55s,-90)^T,\\
D_s &= C_s+38(\cos a_s,0,\sin a_s)^T,\\
\|A_s-D_s\| &= L_s,\qquad L_s=83.
\end{aligned}
$$

For $(x,y,z)^T=A_s-C_s$ and $d=\sqrt{x^2+z^2}$ the crank points aft
on the selected branch,

$$
a_s=\operatorname{atan2}(z,x)+
\arccos\left(\frac{d^2+y^2+38^2-L_s^2}{76d}\right).
$$

[The solver](kinematics.py) reflects X and pitch to reuse the common
circle closure, then maps the crank derivative back to the physical
frame. The FreeCAD expression evaluates the equation above directly.
Both cranks sit at 201.053° in neutral. Their working range is
130.35° to 244.72° in this convention. The offsets and signs differ
from forward-crank versions. Calibrate both encoders on the actual links.

At 0.25° increments, 26,741 pitch and roll pairs close and invert.
The analytic Jacobian matches central differences. Independent length
errors of ±0.125 mm produce up to 0.366° of crank drift, a maximum
Jacobian condition number of 1.605 and up to 20.73° of upper joint
misalignment. The crank speed bound is 30.84 rpm for simultaneous
pitch and roll speeds of 60 and 45 degrees per second.

## Interference and assembly

[The fit checks](check.py) compare ball, output and bearing centres in
27 poses. OpenCascade checks the actual board solids and all installed
neutral pairs involving new parts. The eight M4 engagements with rail
and rear panel pilot holes are identified by screw and host. The thread
envelopes stand in for actual fit and thread form.

A separate check substituted the local supplier OAK solids at the same
two bottom holes. They span 144.79 mm in width and 42.48 mm vertically.
The shell and bench have zero intersection volume with the enclosure.
The nominal M4 major diameters overlap the pilot solids by 9.67 mm³
per screw. A sampled M3 output screw similarly overlaps the supplier
flange bore by 1.19 mm³. These are nominal thread representations.
Gauge usable thread depth, seating faces, dowels and screw reach before
assembly. Only the portable component models are needed for the regular
checks.

The FCL screen uses the chest, upright arm bounds, full board envelopes,
controller hardware, both Pi plugs and the head. It separates
individual rotating interfaces from their neighbours. Only the matching
ball and socket, trunnion and bearing, or motor and flange are exempted
from the moving-pair check.
The Cartesian grid has 27 yaw, 25 pitch and 15 roll samples, including
points 0.1° inside the six nominal stops. This gives 10,125 configurations.
Repeated relative poses are skipped for pairs sharing an upstream axis.
No unintended mesh contacts were found across 376 moving pairs.
Solid tests at each stop show clearance 0.1° before contact and
interference 0.1° beyond it.

[Local searches](margins.py) use a 1° lower mechanism grid, a 2° yaw
and roll by 5° pitch shell grid, and a 5° socket grid. They include
the stop angles. The closest mesh candidates are remeasured on solids.
The shell is mirrored about the head centreline. The socket screen
includes nominal and ±0.125 mm rod length and nominal and ±5° free
rotation of the rod about its axis.

| Closest surfaces | Working gap, mm | Including stops, mm |
| --- | ---: | ---: |
| Skin to pitch post | 3.552 | 2.366 |
| Skin to pitch trunnion | 4.289 | 2.787 |
| Lower hardware to chest | 2.250 | 2.250 |
| Upper socket to RBE envelope | 14.433 | 13.501 |
| Lower socket to crank | 0.854 | 0.557 |
| Upper socket to collar | 0.406 | 0.267 |

Each fixed drive has 4.50 mm to the nearest chest solid. The Pi has
101.15 mm to the nearest hanger. The minimum working shell-to-post gap
occurs at yaw +60°, pitch +40° and roll −15° or its mirror. The
corresponding stop corner leaves 2.366 mm. The small gaps at intentional
stop faces within the working range also need gauging.

**The 1 mm socket target remains open at both ends.** The tightest
working combination is the left upper socket at pitch +30°, roll
−15°, a 0.125 mm short link and −5° clocking. The 2 mm collars have
a 3.1 mm bore and 3.7 mm outside diameter. Check their wall thickness,
bearing area, the ball cup profile, stud engagement, free rotation and
locknut retention on the real KBRM-03. No passive feature here limits
clocking to ±5°. The sweep is discrete and omits backlash, production
tolerances outside the stated cases, flexure and arm motion.

### Assembly sequence for the passive fixture

1. With the robot isolated and supported, remove the original tray.
   Fit the RBE with four insulating washers and M3×8 screws to the loose
   guide carrier. Attach that carrier on the rear inner pair of holes.
   Attach the separate Pi frame with two M4×8 screws. Fit the board with
   four M2.5×8 screws and the lid with two M3×10 screws. Check engagement
   in the polymer bosses and trial-fit both plugs.
2. On the bench slide the two upward-facing M3×12 screws sideways into
   each hanger window before fitting the motor. The 4 mm bottom keyways
   retain the screw heads. Fit each drive while its opposite is out of
   the way. Clamp it with four rear M3×10 screws and fit its dowelled
   crank. Face both connector exits aft.
3. Attach the upright drive to the yoke with four M3×10 screws. Route
   its pigtail through the relief on the left before closing the gimbal.
   Insert the saddle from below before fitting the two separate roll
   lands, four-millimetre bearings and stepped roll pins. The separate
   lands pass through the open bearing bores. Centre the 4 mm inner
   rings on the 4.1 mm shoulders. Check the nominal 0.05 mm end gaps,
   inner-ring support, outer-ring retention and thread access.
4. Seat the bench on the yaw output with two pins and six M3×12 screws.
   Check stop registration before installing the OAK with its two M4×8
   screws. Install the two posts and pitch trunnions. Fasten the feet
   from beneath the bridge before attaching the two hanger assemblies
   with the captive screws through the bottom keyways.
5. Set both M3×60 stud assemblies to 83 mm between ball centres. Check
   both engagements and the clocking. Fit the lower M3×14 and upper
   M3×16 pins with their spacers. Fit the [motor chain](#motor-chain)
   to all three drives on the bench. Thread an open 2.5 × 100 mm tie
   through the carrier tongue. Lower the supported module onto the
   rails and seat the transverse jumper over the tongue. Secure the
   tie with the head facing forward and fit the four M4×10 bridge screws.
6. Connect the camera and dress its separate PoE loop in the rear saddle.
   Check each loop by hand through the working range. Fit the guard with
   two front M3×8 screws in neutral. Slide the face in from the front
   along the two bench ends. Secure it with four side M3×8 screws.

### Service with a stalled drive

- **Disconnect first.** Support the head, unload the links and isolate
  power. Disconnect the single upstream motor feed. Remove the jumper
  tie and detach the camera cable from its socket and saddle. Leave all
  three motor plugs attached. Keep loose ends clear of both boards.
  Verify that the whole jumper is free before lifting.
- **Remove the head as a unit.** Leave the face and guard installed
  if the chin is down. Use a short L-key from the front through the two
  notches and from the rear for the other pair. Remove the four bridge
  screws. Lift the module and its motor loom vertically by 90 mm. Both
  boards and the bare jumper support stay on the torso.
- **Replace one lower drive.** On the supported bench assembly unplug
  the selected motor and park the loom clear. Remove the two pins and
  link on that side. Retain the spacers. Back the two captive screws
  off 6 mm through the bottom openings. Lower the hanger,
  motor and crank together. The 80 mm drop was checked independently
  on both sides at 27 stalled poses with the opposite drive in place.
  Check link length and recalibrate both cranks after refitting.
- **Reach the optics.** Once both links are released, level pitch and
  roll by hand if the bearings turn freely. Leave a seized yaw drive at
  its current angle. Remove the four cheek screws and slide the skin
  forward 120 mm along the bench. A short key from each side reaches the
  respective camera screw from below. Support the camera as it comes
  free. The guard slides forward 80 mm with the head neutral.
- **Service the Pi separately.** Disconnect the downward USB-C and
  right-facing Ethernet plugs. Withdraw the lid aft, then the board
  from its bosses. Neither operation requires moving the head.

[Assembly probes](service.py) cover 68 fasteners in stages. They check
47 mm of saddle insertion and 25 face withdrawal angles between −60°
and +60° at level tilt. Ten gauges cover the four rail screws, four
link pins and two camera screws in 315 stalled poses. The rail gauge
has a 54 mm arm of radius 2.2 mm, 5 mm above the head, and an 11 mm
axial withdrawal gauge of radius 3.55 mm. The camera arm is 70 mm long,
radius 2.1 mm, 6 mm below the head. Its axial gauge is 8.5 mm long
at the same 3.55 mm radius. The rigid lift and each motor drop were
sampled every millimetre at 27 combinations of limits and zero.
The lift includes both fixed drops, the jumper, its two joint envelopes,
the feed stub, all three motor plugs and the yaw lead held at its computed
shape for that pose. It starts with the jumper tie removed. The camera
saddle release was checked separately in 0.25 mm increments. The drive
drop assumes the loom has been parked clear.

A Ø10 × 270 mm straight gauge reaches within 0.5 mm of the front-facing
jumper tie buckle from either side. Approach between the shoulder and
battery, angled 14° aft from the transverse direction. This check uses
the installed arm solids in the standing pose. It measures the approach
to the buckle. Verify clearance to open the cutter jaws and thread a
replacement strap, with the whole torso wired.

These tests omit handle swing, fingers, connector latches, cutting and
refitting the tie, cable deformation during release and seized bearings.
The cheek seats share a nominal contact plane. Allow for print variation
and finishing. The [parts list](bom.csv) has 111 head members including
54 screws. Three outputs belong to the drives and four balls to the rod ends,
giving 104 separate head pieces by that convention. The additional
controller mounts and fasteners comprise 22 pieces including one fitted
tie, plus the reused boards.

## Load cases and limits

[Evaluation](evaluation.py) uses the [common rigid-body calculation](../r4/effort.py)
and [time-domain load cases](../r5/performance.py) with the actual R7
kinematics and part centres. The model uses catalogue component masses,
2.70 g/cm³ aluminium, 7.8 g/cm³ steel for the custom pins, collars,
lands and studs, 1.03 g/cm³ for the PA12 skin and guard, and 1.15 g/cm³
for the controller supports. The face weighs 89.02 g. The head centre in
neutral is $(28.54,-0.01,67.27)$ at the rails. Its gravity moment about
the transverse rail axis is 0.471 Nm. The 1.682 kg head includes the
bridge, guard and fixed drives. The 100.58 g controller mounts and
fasteners, both boards, PoE supply, leads and connectors sit outside
that figure. The moving mass before wiring is 1.159 kg.

Angular speed bounds in yaw, pitch and roll order are $(90,60,45)$
degrees per second. Accelerations are $(6,6,5)$ rad/s² and drag
allowances are $(0.12,0.08,0.05)$ Nm. The translation case adds 0.5 g
upwards and 0.5 g horizontally in any direction. The rate calculation
bounds velocity terms at 10° yaw and 2.5° tilt spacing. Its maxima
can occur at different poses. The additional mass is a point at
$(-50,0,60)$ in camera coordinates. The pull uses the translational
Jacobian of the M12 socket and can act in any direction.

| Case | Yaw, Nm | Left, Nm | Right, Nm | Rod estimate, N |
| --- | ---: | ---: | ---: | ---: |
| Gravity hold | 0.0168 | 0.1198 | 0.1196 | — |
| Translation, rotation and rates | 0.1726 | 0.3865 | 0.3863 | 14.09 |
| Rates with 50 g aft | 0.1398 | 0.3968 | 0.3966 | 14.60 |
| Rates with 50 g aft and 0.5 N pull | 0.1569 | 0.4148 | 0.4145 | 15.18 |
| Same with yaw mass centre 5 mm aft | 0.2082 | 0.4240 | 0.4246 | 15.48 |
| Same with yaw mass centre 5 mm forward | 0.2140 | 0.4338 | 0.4364 | 15.80 |
| Rates with 100 g aft, no extra pull | 0.1701 | 0.4213 | 0.4212 | 15.46 |

The 50 g point nearly centres the yaw payload. Its X offset drops to
0.13 mm. It also increases the tilt load. There is no counterweight in
the CAD. The separate periodic scan with 50 g gives peak yaw, left and
right demands of 0.126, 0.209 and 0.264 Nm, RMS values of 0.120, 0.075
and 0.116 Nm, and peak ball resultant of 7.53 N. The full
[comparison](comparison.csv) includes inertias and equivalent heating
times. Actual heating depends on cooling, drive losses and duty cycle.

**Two moving leads.** The extra case in [evaluation.py](evaluation.py)
adds a 15 g point on the tilting motor at its cable outlet to the 50 g
camera allowance. Each lead pulls independently by 0.5 N in its worst
direction. The offsets shift the centre of the bare yaw group. The last
column solves for equal pull on each lead at the 16 N rod objective.

| Offset | Yaw, Nm | Left, Nm | Right, Nm | Rod, N | Pull per lead at 16 N, N |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5 mm aft | 0.2082 | 0.4278 | 0.4305 | 15.742 | 0.645 |
| Nominal | 0.1569 | 0.4185 | 0.4205 | 15.442 | 0.819 |
| 5 mm forward | 0.2140 | 0.4375 | 0.4423 | 15.987 | 0.507 |

The largest crank demand is below the 0.50 Nm design objective. The
forward case has only 0.013 N of nominal link margin. The mass and pull
assumptions alone can consume it. Weigh the fitted assembly, locate its
centre and measure both cable reactions throughout travel. Repeat the
calculation with those values before setting limits. These thresholds
are model sensitivities, with no safety factor.

**Direct yaw support is conditional.** With 50 g aft and the additional
pull, the conservative axial, radial and bending screens at the yaw
face are 15.89 N, 14.14 N and 0.541 Nm. They include rotational
acceleration, the offset to the output face and the cable moment arm.
Obtain the combined-load, axial retention, backlash and stiffness limits
for the exact 48 V DM-J3507-2EC before relying on its output bearing.
If it needs an independent bearing, repeat the mass, clearance and drive
calculations with the actual support.

In the single-pull case the lower flange contribution from a rod is up to 1.26 N
axial and 0.161 Nm bending, including the 9 mm stand-off. A 5 mm
cantilever to a 2.39 mm M3 root gives 56.6 MPa nominal bending.
A pinned 83 mm steel core of that diameter at 200 GPa gives an ideal
Euler load of 459 N. Thread fatigue, crookedness and local contact
remain outside both estimates.

The [project fault case](../mechanics.md) of 3 Nm at one crank maps
to about **152 N** at the worst nominal leverage. Even the 20 N
screen corresponds to only 0.394 Nm there. A constant torque limit
derived from the peak operating demand can overload a link elsewhere.
The stops establish geometry only. Determine position-dependent drive
limits, simultaneous fault shutdown, retention, braking distance and
impact capacity on a protected fixture before any powered trials.

## Isolated stiffness checks

[Seven parts](stiffness.py) use the saved B-reps, two tetrahedral meshes,
quadratic displacement elements and the [R5 solver](../r5/structure.py)
with $E=69$ GPa and $\nu=0.33$. The table gives the fine 1.9 mm target
mesh. The [full results](structure.csv) include the 2.6 mm mesh, stresses
and three modes per part. Forces are distributed over the selected faces.
Attached masses are lumped at the loaded nodes.

| Part | Support and load | Peak displacement, µm | P99.9 von Mises, MPa | First mode, Hz |
| --- | --- | ---: | ---: | ---: |
| Bench | Six output bores fixed, 18 N down at OAK seats | 8.50 | 1.97 | 441 |
| Post | Foot fixed, 5 N on X and Y, 40 N down at the bearing | 22.53 | 3.41 | 109 |
| Hanger | Top fixed, 0.69 Nm plus 6 N down at the four drive seats | 13.87 | 6.49 | 272 |
| Yoke | Roll bores fixed, 32 N down at lugs and 18 N down at motor | 42.25 | 9.81 | 604 |
| Gimbal | Pitch bores fixed, 10 N on X and Y, 40 N down at roll seats | 5.30 | 4.27 | 385 |
| Crank | Six output bores fixed, 16 N tangential on the end bore | 5.53 | 5.00 | 1,702 |
| Bridge | Four rail bores fixed, 12 N lateral and 40 N down at posts, 12 N down at hangers | 15.04 | 7.41 | 257 |

These are separate load screens with ideal clamps. The largest displacement
is at the yoke. Its peak stress rises from 16.4 to 20.6 MPa with
refinement while P99.9 changes from 10.05 to 9.81 MPa. Inspect the
local transitions and add production radii before interpreting the peak.
Assembly modes, joint compliance, fastener preload, stop impacts, fatigue
and the printed shell require separate validation.

## Optics, cooling and harness

The [camera interface](../camera-and-wiring.md) supplies the stereo
baseline, lens coordinates and rectilinear fields of view. A rectangular
prism enclosing each full cone up to the forward chin plane leaves
13.82 mm to the PA12 at either stereo eye and 14.87 mm at the RGB eye.
Check the real wide-angle images, reflections, window tolerances and
heat rejection with the shell fitted. The roof and temple vents, mouth
return and open rear provide airflow paths with no verified thermal rating.

### Motor chain

[Czesio's electrical documentation][czesio] and the [RoboParty wiring
guide][routing] show a daisy chain for each limb. The
[leg assembly](../../../assemblies/czesio/Right-Leg.FCStd) uses **Shin feed**
and **Ankle jumper** in **Leg wiring**. R7 follows that convention with a
single head feed and a jumper. The right fixed drive comes first so the
left connection can serve the moving yaw drive on the same side as its
outlet. This order is specific to the proposed head.

```mermaid
flowchart LR
    feed["Torso boundary"] --- right["Right joint"]
    right ---|Jumper| left["Left joint"]
    right --- r["Right fixed drive"]
    left --- l["Left fixed drive"]
    left ---|Service loop| y["Moving yaw drive"]
```

The [J3507 manual, pp. 9–10][motor] shows one SH1.0 eight-pin power
and CAN connection per drive. The three-pin socket is for debugging.
The [dual XT30 arrangement](../../../../docs/damiao-motor-setup/shopping-list.md)
applies to the J4340P. In R7 the harness carries the supply and CAN
pair past each fixed drive with a short local connection to
its SH1.0 socket. All three motors see the common supply voltage.
The two inline joints in the [rear view](installed/Chain.png) are
packaging allowances for a custom harness. The actual splice geometry,
conductor sizes, strain relief and mating clearances need validation.
Damiao lists a 200 mm cable in the box. The spans below describe the
packaging study. Determine cut lengths with the actual plugs, joints
and strain relief in place.

**Torso boundary.** CAN0 and CAN1 serve the legs, with the waist sharing
CAN1. CAN2 and CAN3 serve the arms. The [spare switched XT30][power]
provides power only. The [Pi installation report][pi] records four RBE
channels on the Raspberry Pi 5. R7 assigns no channel, limb tape colour,
motor IDs or extra adapter. The feed stub terminates at $(-11,-11.5,-81)$
inside the torso. The upstream connection and service disconnect remain
open. Resolve switching, branch protection, cable current, CAN timing,
IDs and termination against the installed bus and [48 V branch](../mechanics.md#48-v-supply)
before energising. Keep the camera on its own [PoE+ path](../camera-and-wiring.md#connection-to-the-torso).

### Guide locations and free lengths

The [harness model](loom.py) uses the rail datum for fixed points.
The [side view](installed/Loom.png) shows the free spans. The [rear
installation](installed/Rear.png) shows the plugs relative to the torso.

| Run | Span and exit | Fixed end |
| --- | --- | --- |
| Camera PoE | 7 mm OD, 270 mm free after a straight 35 × Ø16 mm M12 boot | $(-79.5,16,22)$ with tangent along $(0.30,1,-0.4)$ and 30 mm straight beyond |
| Torso feed | 5 mm OD, 7.5 mm shown below the first joint | Right joint at $y=-11.5$ |
| Fixed motor drops | 5 mm OD each from $(5,\pm11.5,-26)$ with a 16 mm radius quarter turn and a 21.5 mm straight tail | Into the respective joint at $(-11,\pm11.5,-63.5)$ |
| Right-to-left jumper | 5 mm OD, 12.5 mm between the joint envelopes | Along Y at $x=-11$, $z=-68.5$ |
| Left joint to yaw | 4.8 mm OD, 140 mm free from $(0,21.5,-14)$ in the tilting frame | $(-21,5.5,-57)$ with tangent along $(0.32,0.48,-0.82)$ and 11 mm straight into the joint |

The [jumper support](installed/Fixed.png) uses the same [2.5 × 100 mm
cable tie](../../../components/fasteners/Cable-Tie-2.5x100.FCStd) as the
limbs, linked at its fitted Ø10.5 mm size. The right joint reserves
10 × 10 × 10 mm and the left 16 × 11 × 10 mm. The assumed fixed tangent
at the end of the moving lead depends on the left joint and restraint.
The vertical RBE carrier also supports the separate camera saddle.
The saddle opens aft, with grooves for a retaining tie. Angling its
axis 16.7° towards the front in plan clears the rear shell at negative
yaw overtravel. An earlier transverse saddle at $(-76,16,22)$ allowed
contact at $(-65.9°,-15°,-15°)$ in yaw, pitch and roll. A 305 mm span
at that saddle then touched the base at $(40°,-15°,16.65°)$. Check
both corners with the production cable before releasing the guides.

The moving motor uses a compact 12 × 4.5 × 9 mm right-angle exit
allowance. Each fixed motor reserves $x=5$ to $12.6$, $\lvert y\rvert=8.6$ to
$14.15$ and $z=-32$ to $-20$ for its rear outlet. A local check of the
detailed DM-J3507-2EC housing found no supplier material in the relief
cut from the portable motor envelope. The boot shapes, conductor
bundle diameters and strain reliefs still need matching to real parts.

### Cable motion and plug access

[The cable check](cable.py) first compares all motor loom solid contacts
at neutral with the nine expected interfaces from the single feed to
the three plugs. This verifies geometric continuity only. Each pose then uses the moving outlets and fixed
restraints. It seeds the camera loop with a cubic Bézier curve, then
relaxes the directions of 48 equal-length segments
with both end tangents fixed. The yaw lead uses a cubic with a fixed arc
length. The neutral CAD uses swept splines for the loops and circular
elbows for the two fixed drops. The motion check uses
capsules along the sampled lines, reserving 1 mm at the M12 mating
face. It checks each boot and lead against the mechanism, torso,
upright arm bounds, controller envelopes and Pi plugs, then checks
each pair of runs and nonlocal spans of the same cable separated by
more than four diameters along the path. It tests the fixed trunk and
both inline joints against the installation. Only the last capsule of
each motor run may touch its assigned joint. The table reports jacket
and plug separations between runs, excluding their intended junctions.

| Minimum, mm | 1,092 working poses | 10,125 poses including overtravel |
| --- | ---: | ---: |
| Camera bend radius | 29.17 | 26.48 |
| Yaw lead bend radius | 20.65 | 18.32 |
| Camera to yaw lead | 50.93 | 50.70 |
| Camera to left fixed lead | 77.30 | 77.30 |
| Camera to right fixed lead | 87.06 | 87.06 |
| Yaw to left fixed lead | 2.09 | 2.09 |
| Yaw to right fixed lead | 12.28 | 12.21 |
| Fixed leads to each other | 17.20 | 17.20 |

The smallest gap between the modelled runs is at the two entries to
the left joint. It includes the rounded capsule ends at the joint.
No unintended contacts appeared in either sample. In working travel
the tightest camera bend occurs at $(20°,-15°,15°)$ and the tightest
motor bend at zero pitch and −15° roll, independent of yaw. The camera
centreline reaches $x=-152.55$ and $y=-122.41$ to $+103.58$. Including
the jacket, the loop can project 52.55 mm behind the carry handle
and about 54.22 mm with overtravel. Keep this volume clear of slings,
fixtures and moving arms. Check the real cable for snagging.

The [project plug allowances](../assembly.md#service-access) are
20 × 12 × 7 mm for USB-C and 15 × 35 × 13 mm for Ethernet.
The downward power plug has 1.63 mm to the frame. The right-facing
Ethernet plug has 5.90 mm to the lid. Their nearest distances to the
emergency stop body are 99.87 and 60.64 mm. Both plugs can travel
30 mm axially with the cover installed. The cover and disconnected
board each have a 60 mm rearward extraction path. A Ø46 × 60 mm
cylindrical gauge fits directly behind the Ø38 mm stop actuator. Check
actual hand access, emergency operation and the fixed cable tails on
the fixture.

**Physical checks still needed.** The curves give possible geometric
routes. They do not predict gravity sag, torsional memory, jacket
stiffness, fatigue or how the cable settles when motion reverses.
Compare the measured bend radii with the selected cable specifications.
Measure both pulls through slow manual cycles. Include the actual ties,
power hardware, PoE injector, Ethernet patch lead, motor connections
and RBE port access. The CAD ends at the common feed stub, the fixed
side of the camera saddle and the two Pi plug volumes.

[czesio]: https://github.com/machinekind/humanoid/blob/e09e3cd8fc3e06f02a37dc3b52fa5de3a4fdd006/docs/electronics.md#motors
[power]: https://github.com/machinekind/humanoid/blob/e09e3cd8fc3e06f02a37dc3b52fa5de3a4fdd006/docs/electronics.md#power
[pi]: https://github.com/machinekind/humanoid/blob/b39db5bd127457444ffc01386e2905b56da917f6/docs/reports/2026-12-10-rpi-replaces-rdk-x5/README.md
[routing]: https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/Roboto_origin%E8%B5%B0%E7%BA%BF%E8%AF%B4%E6%98%8E.pdf
[motor]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/manual/DM-J3507-2EC%20Gear%20Motor%20User%20Manual%20V1.2%202026-11-26.pdf
