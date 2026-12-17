# Czesio head design calculations

This assessment covers gravity, commanded motion and base acceleration cases. Dimensions are in millimetres. Angles
in tables are degrees. The reference is variant B in the supplied
`Roboto-Neck-Analysis-Machinekind.pdf`, pp. 20–28. Its bare linkage and the
assembled head have different limits.

## Why these three axes

Yaw moves the base of a two-rod parallel mechanism (2-RSS + U). A fork
supports the pitch cross from both sides. A shaft through that cross supports
roll in two bearings. Nodding moves the two crank tips together. Tilting
moves them in opposite directions. The original drawing's rear lug layout
leaves room for the chin. In this revision the housings sit behind the
lugs and both 38 mm cranks point **forward** at neutral.

| Layout | Consequence for this build |
| --- | --- |
| Serial yaw, pitch, roll | Simplest position control. The pitch stage must carry the roll drive and route its moving harness around the OAK. Keep as a fallback if the small ball ends cannot articulate under load. |
| Two rear cranks and rods | Selected. Both drives contribute to pitch. Their cases ride on yaw only. The jaw can occupy the space in front of the rods. Joint motion needs an inverse kinematic map. |
| Differential capstan | Could reduce mass above the shoulders. Adds cable pretension, matching drum radii, slip tests and output sensing before the camera harness can be evaluated. |
| Front attachment points | Compete with the chin. The reference's stiffness estimates are specific to its linkage dimensions. |

## Mounting geometry

The bridge origin is halfway between the rows on top of the torso. It is
237.176 above the origin of [Chest.FCStd](../../assemblies/czesio/Chest.FCStd)
and 1060 above the floor in [Czesio.FCStd](../../assemblies/Czesio.FCStd).
X is forward, Y is the robot's left, Z is up. Positive pitch looks down.
Let $O=(8,0,115)$ be the common centre in the bridge frame. The head
orientation is $R_z(\psi)R_y(\theta)R_x(\phi)$. Rolling about the optical
direction preserves the gaze vector. The offset lens centres still translate.

| Interface | Concept dimensions and construction |
| --- | --- |
| Torso | Front RB000171_01 and rear RB000170_02. The installed models have 6 mm thick rails and Ø3.3 pilot geometry. The reference identifies M4 taps at $x=\pm62.5$, $y=-30,-20,\ldots,30$. Check actual thread depth and perpendicularity. |
| Bridge | 138 × 72 × 6, Ø47 aperture and four recessed M4×10 screws at $x=\pm62.5$, $y=\pm20$. The controller tabs use $y=\pm30$. |
| Yaw | Four M3×6 screws on Ø41 fasten the front of the fixed motor case. Output at $z=20.5$. The bearing supports the deck at $z=28.5$ through the outer clamp. |
| Side drives | Flanges face out at $(-55,\pm43,72)$. Four M3×8 case screws per saddle in 2 mm deep spotfaces. The 12 mm hub has six M3×16 screws and two Ø3 locating pins. |
| Cross | The two keyed posts are 34 mm apart. A transverse brace ties them together. Ø6 journals and a removable Ø6 roll shaft use four NMB L-1260ZZ bearings in stepped seats. Roll bearing centres are 20 mm apart. |
| Camera and face | The spine, rear beam and transverse rail carry the linkage and optical loads. The lip sits 54 mm forward and 44 mm above the cross. The two bottom M4 holes match the [Luxonis STEP](camera-and-wiring.md#camera-mount). |

The [J3507 drawing][drawing] and the imported central recess differ.
The hub and cranks use two available pin positions and the six output
holes. Inspect the actual dowel provisions and thread depths. The
[assembly notes](assembly.md) list grips, locating surfaces, retention
requirements and the service order.

### Outboard cranks

Both drive backs face inwards across a 10.2 mm gap. The outside faces
of the crank webs are at $|y|=55$ mm. The screw heads reach 58 mm.
The nominal ball centres are at $|y|=46$ mm, on the inside of the webs.
The rear case centres sit at $|y|=24.05$ mm. The Czesio ankle's
[Bearing-G8](../../components/bearings/Bearing-G8.FCStd) has a 19 mm
outside diameter before its holder. Substituting it for the 13 mm
socket would use another 3 mm radially. The lower socket has only
2.43 mm to the saddle in the working sweep.

The [selected K-series ends](../../components/README.md#head-bearings-and-rod-ends)
take a 3 mm pin. Four identical right-hand ends on two M3×30 studs
replace the two thread hands and custom rods. Adjust each link in a
[53 mm gauge](assembly.md#measure-before-applying-power) off the head.
Treat the specified 30° articulation as a catalogue input. Check actual
travel in the installed stack. The model represents the ball and socket separately to expose
interference with the lug, spacer and crank. Check minimum engagement at
both ends and inspect the jam nuts after cycling.

## Balancing the yaw output

The motor supplies torque about Z. Gravity creates an overturning
moment about horizontal axes even at zero yaw effort. Define
$\mathbf S=\sum_i m_i\mathbf r_i$ in kg m relative to the bearing
midplane at $z=15.5$ mm, excluding the fixed bridge and motor.

$$
\mathbf M_g=(-g S_y,\ g S_x,\ 0),\qquad M_\perp=g\sqrt{S_x^2+S_y^2}.
$$

[loads.py](loads.py) integrates the volume, centre and inertia of each
linked solid. Nominal densities in g/cm³ are 2.70 for aluminium, 7.80
for steel and fasteners, 1.10–1.15 for the shell, 1.20 for compliant
parts and 1.40 for the rod-end envelopes. Each complete 150 g motor
is counted once as a uniform cylinder. The [674 g camera][weight] is
approximated by a uniform box. Half of the 90 g turntable is allocated
to the rotating group. The true mass distributions, sensor accessories,
cables and retained hardware must be measured.

| Group | Estimated mass | Neutral centre in mm |
| --- | ---: | --- |
| Face, rail, beam, shaft and attachments | 0.911 kg | $(13.64,0,41.99)$ relative to the cross |
| Rotating stage including face | 1.770 kg | $(-2.38,0.25,92.30)$ relative to the ring centre |
| Complete head including bridge and fixed drive | 2.156 kg | $(-1.95,0.30,89.77)$ relative to the torso top |

The head exceeds the 2 kg target by 156 g before wiring. R3 removes 18
machined items, adds two ball spacers and uses a third stop sleeve. The
89 screws include three shoulder screws. The bridge, deck, four ring
supports and bearing together account for approximately 468 g. Preserve
the keyed feet and inspect ring distortion before reducing clamp sections.

### Position study

Run `loads.py --sensitivity` for the full 0.25° grid. Translate only
the assumed camera mass relative to this linkage. Setback is measured
from the previous lens-lip distance of 64 mm. Each row gives the worst
static result across all poses.

| Setback | Additional drop | Maximum bending | Maximum holding effort per crank |
| ---: | ---: | ---: | ---: |
| 5 mm | 0 | 0.214 Nm | 0.261 Nm |
| 10 mm | 0 | 0.192 Nm | 0.241 Nm |
| 15 mm | 0 | 0.200 Nm | 0.222 Nm |
| 20 mm | 0 | 0.228 Nm | 0.203 Nm |
| 10 mm | 5 mm | 0.170 Nm | 0.226 Nm |

The 10 mm setback limits the peak bending moment. The lower option
would consume the entire thickness of the rail at the spine. It needs
a different carrier. Moving only the two rear motor masses to X values
of −65, −58, −55, −50 and −45 mm gives worst bending of 0.197, 0.185,
0.192, 0.205 and 0.218 Nm respectively. The selected −55 mm position
and the 8 mm forward pivot shift keep the 38 mm cranks clear. These
sensitivity cases do not establish the fit of alternate assemblies.

A least-squares fit to the level-base gravity moment gives a possible
pitch spring torque $-(0.115+0.329\theta)$ Nm with pitch in radians.
The ideal spring reduces maximum holding effort to 0.053 Nm per crank.
The unsprung mechanism already meets the 0.4 Nm holding goal. Test it
first and revisit the spring if temperature, power loss or drift warrants
the extra spring, anchor and containment.

### Bearing and transmission decision

The [drive manual][manual] gives motor torque without a verified output
bearing load curve for this application. The selected arrangement retains
the coaxial motor, its internal 7:1 reduction and a 1:1 external coupling.
The annular deck clamp, outer ring, crossed rollers, inner pilot and
bridge transfer weight and bending to the torso. Two fitted Ø4 pins on a 7 mm
radius engage flanged polyurethane bushes. The 4 mm engagement leaves
1 mm to the blind end. At 0.271 Nm each carries 19.4 N tangentially
if the load splits equally. With a single pin carrying torque, projected
pressure $T/(7\cdot4\cdot4)$ for $T$ in N mm is 2.42 MPa at demand
and 26.8 MPa at 3 Nm. The latter is 429 N on one pin. For a 6 mm
cantilever to the middle of the contact the nominal bending stress
$32Fe/(\pi d^3)$ rises from 37 MPa to 409 MPa. Check the dowel fit in
the 4 mm hub, local yielding, bush retention, creep and reversal play.
Misalignment can still load the gearbox radially. The coupling requires
a verified torque limit and cannot be treated as an impact stop.

The [THK RAU6008][bearing] is 60 × 76 × 8 mm. The model uses a Ø63.3
inner shoulder and Ø70.8 outer shoulder. The catalogue dynamic and static
radial ratings are 5.68 and 8.68 kN. These values alone do not qualify
moment stiffness, the housing, clamping or impact life. Check vendor
combined load requirements against the actual installation. Reconsider
the simpler flange-only version if the motor vendor qualifies its output
under equivalent combined loads. An offset belt adds a tension load,
more space and a second transmission without addressing clamp stiffness.

| Bearing load case | Maximum |
| --- | ---: |
| Static axial force | 17.37 N |
| Axial force at additional 0.5 g upward | 26.05 N |
| Radial force at 0.5 g horizontal | 8.68 N |
| Static bending | 0.192 Nm |
| Bending with 0.5 g horizontal | 0.977 Nm |
| Bending with both accelerations | 1.063 Nm |
| Yaw demand with horizontal acceleration, drag and angular acceleration | 0.271 Nm |

For simultaneous acceleration use $1.5M_\perp+0.5g|S_z|$ as a bound.
The maxima may occur at different poses. Fast torso rotation, drops and
elastic impacts require separate tests.

## Inverse kinematics

In the yaw frame, relative to $O$, take $s=+1$ for left and $s=-1$ for right.
The flange origin lies at $y=43s$. Point $C_s$ is on the same axis in the
plane of the lower ball centre.

$$
C_s=(-63,46s,-43),\qquad A_s=R_y(\theta)R_x(\phi)(-32,46s,0)^T
$$

$$
D_s=C_s+38(\cos\alpha_s,0,\sin\alpha_s),\qquad
\lVert A_s-D_s\rVert=53.
$$

With $(x,y,z)=A_s-C_s$ the forward neutral branch is

$$
\alpha_s=\operatorname{atan2}(z,x)-
\arccos\frac{x^2+y^2+z^2+38^2-53^2}{76\sqrt{x^2+z^2}}.
$$

For $q=(\theta,\phi)$ the rows of the dimensionless Jacobian are

$$
J_{si}=\frac{(A_s-D_s)\cdot\partial A_s/\partial q_i}
{(A_s-D_s)\cdot\partial D_s/\partial\alpha_s},
\quad
\dot\alpha=J\dot q,\quad \tau_m=J^{-T}\tau_q.
$$

[neck.py](neck.py) checks link closure, analytic derivatives against central
differences, inversion from both measured crank angles and equality of
mechanical power. With pitch from −15° to 40° and roll from −15° to 15°,
a 0.25° grid gives 26,741 pairs. The maximum condition number of $J$ is
1.914. The cranks span −49.15° to 35.21°. Upper joint misalignment reaches
16.69°. Specify additional travel for tolerances and verify actual ball
cups. At 60°/s pitch and 45°/s roll the maximum crank speed is 23.57 rpm.

For the M3×0.5 ends, an independent ±0.125 mm length error on each
rod represents half the spacing between successive parallel socket
orientations. The four combinations over the same grid close with
maximum crank shift 0.306°, condition number 1.937 and tilt 16.70°.
This checks inverse kinematics. The general sweep and offline feedback
model use nominal lengths. Recheck the measured pair and reset both
encoder offsets before commanding a pose.

The balls also permit rotation about the rod itself. A separate
[clearance test](clearance.py) moves both sockets at lengths 52.875,
53 and 53.125 mm through the 84 working and nine extended tilt poses.
It includes the upper screw, flat beam and both steel spacers, and the
lower crank and pin. The lowest clearances across both ends are below.

| Spin about the rod from the transverse lower pin | Working | Including compressed stops |
| --- | ---: | ---: |
| 0° | 0.740 mm | 0.538 mm |
| ±5° | 0.559 mm | 0.361 mm |
| ±10° | 0.313 mm | 0.105 mm |

There is no positive constraint on that spin. Use ±5° as a proposed
inspection limit and verify the whole loaded sweep. The ±10° case
illustrates the sensitivity to drift. Do not rely on the remaining
0.105 mm as a manufacturing allowance.

| Pitch | Roll | Left crank | Right crank |
| ---: | ---: | ---: | ---: |
| −15° | 0° | −28.73° | −28.73° |
| 0° | 0° | −14.77° | −14.77° |
| 0° | 15° | 3.60° | −35.16° |
| 40° | 0° | 16.21° | 16.21° |
| 40° | 15° | 35.21° | 2.94° |

## Control compared with the ankles

A neck command is a gaze target plus roll. The two tilt motors form one
coupled mechanism like **one** ankle. Neither foot contact nor a balance
policy is needed to hold a bench pose. Near neutral,

$$
J(0,0)\simeq
\begin{bmatrix}0.897 & 1.289\\0.897 & -1.289\end{bmatrix}.
$$

The common motion mostly nods and the differential motion mostly tilts.
The coefficients vary with the pose. Use the full Jacobian. Both angles
are measured from forward horizontal, positive tip up. Calibrate the sign,
neutral and encoder wrap of each mirrored output before using feedback.
The new outputs face away from the centre. With a right-hand positive
rotation about each outward flange normal, the conversion to tip-up
increments is $\Delta\alpha_s=-s\,\Delta\alpha_{\mathrm{flange},s}$.
Check the actual encoder directions and reset both zero offsets.

| Function | Existing Czesio | Proposed head |
| --- | --- | --- |
| Target generation | A 50 Hz policy provides 23 joint targets | Keep the 23 outputs and add a separate rate-limited yaw, pitch and roll reference. Initially hold neutral. |
| Single-axis joint | Local MIT position and velocity gains | Yaw uses a 1:1 coupling. Measure its deflection and backlash after calibration. |
| Parallel linkage | A pair of rods converts each ankle's two coordinates to two motor coordinates | One new pair with equal rod lengths, different offsets, limits and loads. Both motors must update coherently. |
| Joint feedback | A 250 Hz joint loop uses motor feedback | Reconstruct pitch and roll with the previous pose as a seed. Use synchronized samples, solve for joint rates, compute PD and gravity compensation, then map effort back to the cranks. |
| Robot balance | Foot forces and body motion affect the support polygon | The head shifts whole-body mass and inertia. Revalidate stance and gait with a frozen head, then bounded gaze trajectories. |

The rates and 23 actions describe the Czesio baseline. See the
[original deployment][runtime] for the conversion between loops. On a
level torso the offline controller uses

$$
\dot q=J^{-1}\dot\alpha,\qquad
\tau_q=K_p(q_d-q)-K_d\dot q+g\,\frac{\partial S_z}{\partial q},
\qquad \tau_m=J^{-T}\tau_q .
$$

Use radians in the control law. The offline helper accepts angle inputs
in degrees and measured velocities in rad/s. Gravity compensation must
follow measured torso orientation in use. For stabilized gaze transform
the target into the torso frame using the IMU and time-aligned camera
extrinsics. Rate-limit the trajectory so the robot and camera can follow.

The existing deployment can use torque feed-forward in MIT mode for
the parallel joints. The separate [RoboParty inference implementation][map]
converts coupled effort to equivalent motor targets. Match the deployed
version and avoid applying the same PD term twice. Its [four fixed ankle
entries][slots] cannot take another pair by configuration alone. The
[Damiao limits table][driver] includes the 48 V 4340P and 10010L. Add a
verified J3507 profile with matching MIT scaling in both directions. Use a
protected 48 V motor branch and check CAN timing, IDs, adapter capacity and faults
with the extra traffic. A dedicated processor is only necessary if the
existing hardware cannot meet the timing or interface requirements.

The offline `PairGuard` checks both status flags, sample age and timestamp
skew before calling `joint_pd`. It latches the first fault until explicitly
recreated and rejects both efforts on an invalid pose, torque or inferred
rod load. The limits in the self-test exercise the logic only. A hardware
watchdog, measured thresholds and a verified stop path are still required. Provide a mechanical catch for loss of torque. Start
with the head supported and verify the stop path. Integration into the
robot runtime and training are outside this offline CAD prototype. Test
whole-body tracking, contact stability and actuator limits in simulation
before deciding whether to retune or retrain the walking policy.

## Motor selection

Values are gearhead outputs. Catalogue revisions matter. Use the
[J3507 manual][manual] for the selected drive, the [Damiao selection
table][dm] for the larger alternatives and the [single-encoder AK40-10
KV170 specification][ak] for CubeMars.

| Drive | Rated / peak | Size | Mass | Decision |
| --- | --- | --- | ---: | --- |
| DM-J3507-2EC, 24 V | 0.8 / 3 Nm | Ø46 × 37.9 | 150 g | Alternative for a dedicated low-voltage supply only. |
| DM-J3507-2EC, 48 V version | 0.8 / 3 Nm | Ø46 × 37.9 | 150 g | Selected for all three axes. Dual encoders, 7:1 internal reduction, CAN/CAN FD, rated 150 rpm. |
| CubeMars AK40-10 KV170, 24 V | 1.3 / 4.1 Nm | Ø53 × 37 | 185 g | More continuous margin for the pair. Needs new mounts, a different driver interface and a fresh jaw sweep. The V3 dual-encoder unit has different dimensions. |
| DM-J4310-2EC V1.1 | 3 / 7 Nm | Ø57 × 46 | about 300 g | Substantial reserve. Adds about 300 g to the pair and 5.5 mm to each case radius. Redesign the turret first. |
| DM-J4340P-2EC, catalogue version | 9 / 27 Nm | Ø57 × 56.5 | about 375 g | Relevant to the existing robot. Too large for these cranks and the under-bridge yaw pocket. Its peak torque would overload a small linkage. |

### 48 V supply

Specify **DM-J3507-2EC (48 V)** on all three order lines. Qualify the switched
motor branch of the [RBE board][rbe] with suitable branch protection.
The [J3507 manual, pp. 7–8][manual] lists 0.6 A rated and 2 A peak supply
current per drive at 48 V. The sum for three drives is 1.8 A rated and
6 A peak. Verify the actual branch and simultaneous motor loads.

The driver specifies 24–48 V operation and a 54 V maximum. Check the actual
pack and charger limits, braking transients and drive protection settings
before direct connection. A nominal 48 V label alone cannot establish
compatibility. If the bus can exceed the drive limits, use a qualified
regulated supply with provision for regenerative energy or select a
drive rated for the actual bus. Keep the camera on its PoE+ injector.

## Tilt drive sizing

[loads.py](loads.py) differentiates each moving group's centre and
orientation. The kinetic energy model sums $m J_v^T J_v + J_\omega^T I J_\omega$
over the platform, cross, face, cranks and both rods. The neutral diagonal
in yaw, pitch and roll is $(0.005215,0.002788,0.003853)$ kg m². The
calculation retains off-diagonal terms and uses the matrix at each
pose. It assumes zero initial angular velocity. It omits rotor inertia
reflected through gearing, velocity-dependent terms and impacts.

Use accelerations of (6, 6, 5) rad/s² and dry drag budgets of
(0.12, 0.08, 0.05) Nm in the same order. For the two cranks, map the
joint inertia through $J^{-T}$ before bounding the independent angular
accelerations. Add absolute gravity effort and mapped drag. For lateral
acceleration, maximise over any horizontal direction independently per
crank. The acceleration cases are design inputs awaiting measured logs.

| Maximum over 26,741 pairs | Estimate |
| --- | ---: |
| Gravity at pitch and roll, independent maxima | 0.330 and 0.097 Nm |
| One crank at rest under gravity | 0.241 Nm |
| One crank with the stated allowances | 0.359 Nm |
| With 0.5 g upward torso acceleration | 0.480 Nm |
| With 0.5 g lateral torso acceleration | 0.485 Nm |
| With both accelerations | 0.606 Nm |
| Rod axial load, simultaneous case | 16.25 N |
| Maximum axial force per unit crank torque, working range | 42.53 N/Nm |

The static case consumes about 30% of the 0.8 Nm rating and the
simultaneous case about 76%. Neither result predicts winding temperature.
The geared output must be checked at low speed and while holding a pose.

### Fault loads and joint sizing

- A 3 Nm motor stall could deliver 128 N to a rod within the commanded
  box. Near the mechanical corners the ratio rises to 84.94 N/Nm,
  giving about 255 N before any impact. A torque cutoff derived only
  from rated motor torque can therefore overload small components.
  Limit both crank commands using the weakest verified component,
  current configuration and stopping margin. Reject both on a fault.
- The [igus KBRM-03 table][igus] lists radial loads of 50 N long term
  and 100 N short term, with 5 mm minimum thread depth. The working
  axial force along the rod acts predominantly radially at its ball.
  The combined 16.25 N case is about a third of the lower limit.
  Both calculated fault cases exceed even the short-term value. The
  20 N regression threshold keeps the model within the saddle working
  load case. Select hardware protection using measured force, stopping
  distance and the weakest part. The 0.5 Nm internal thread torque
  limit in the table is a ceiling. Determine jam-nut torque
  separately.
- For a conservative Euler screen take a solid 2.39 mm effective
  steel core, 53 mm unsupported, pinned ends and $E=200$ GPa. Then
  $P_{cr}=\pi^3 E d^4/(64L^2)$ is about 1.13 kN. This checks the
  ideal stud. Verify the polymer socket, thread pull-out, bending
  from offset, jam nuts and fatigue separately.
- A 3 mm pin in a 6 mm ball has projected pressure $F/(3\cdot6)$,
  about 0.90 MPa in the combined case and 14.2 MPa at the extreme
  fault. Model the M3 root as a 2.39 mm cantilever. The bending
  screen $32F e/(\pi d^3)$ gives 36, 287 and 571 MPa at 16.25, 128
  and 255 N for a 3 mm lower arm. The upper arm is 5.5 mm with the
  inboard spacer. Its estimates are 67, 525 and 1,046 MPa.
  The thread root, screw class, preload,
  fatigue and local lug bending govern the release decision. A fitted
  shoulder or double shear deserves preference if the grip test fails.
- The [NMB L-1260ZZ](https://product.minebeamitsumi.com/en/product/category/bearing/miniature_small/parts/L1260ZZ.html)
  catalogue radial ratings are 831 N dynamic and 363 N static.
  A conservative working resultant for the cross is about 47 N
  using two 16.25 N rod reactions and 0.94 kg at $\sqrt{1.5^2+0.5^2}g$.
  Two simultaneous 255 N forces could exceed a single bearing's
  static rating. Real load sharing, axial load, oscillatory wear,
  misalignment and shock require a bearing and joint test.
- For a solid roll shaft simply supported over 20 mm, a 128 N central
  force gives an ideal 30 MPa bending stress and 0.0017 mm deflection
  at Ø6 for $E=200$ GPa. Ø8 gives roughly 13 MPa and 0.00053 mm. The installed loads
  actually enter through outboard ears. This comparison only screens
  diameters. Ø6 preserves the selected bearings and compact cross.
  Measure bearing and fork compliance before increasing it.

## Part stiffness

[stiffness.py](stiffness.py) meshes the native upright, saddle,
bridge and two upper flanges with quadratic tetrahedra. The isotropic
linear model uses $E=69$ GPa and $\nu=0.33$. Restrain the planar foot
of each standing plate and distribute forces over the bearing land or
four case holes. The saddle torque is a tangential force couple.
The probe is the area-weighted displacement of the loaded interface,
taking the worst loaded hole for the saddle and bridge.

| Screen | Probe at 2.2 mm mesh | Probe at 1.65 mm mesh | Fine mesh von Mises, 99.9th percentile / maximum |
| --- | ---: | ---: | ---: |
| One upright, 5 N transverse | 28.84 µm | 28.87 µm | 3.8 / 7.3 MPa |
| One saddle, 5 N transverse | 6.77 µm | 6.80 µm | 2.7 / 4.5 MPa |
| Saddle, 20 N and 0.7 Nm | 3.74 µm | 3.76 µm | 3.9 / 4.7 MPa |
| Saddle, 128 N and 3 Nm | 16.81 µm | 16.90 µm | 18.3 / 21.8 MPa |
| Saddle, 255 N and 3 Nm | 20.14 µm | 20.24 µm | 23.4 / 28.1 MPa |
| Bridge, combined loads | 20.53 µm | 20.60 µm | 9.5 / 17.0 MPa |

The wider lower fork keeps transverse displacement close to the R2
value of 28.80 µm. The flat saddle gives up stiffness in the combined
working case (R2 was 2.88 µm) and removes the separate tie. Check
relative motor alignment under opposing crank loads on the built deck.

For the bridge, restrain the four M4 bores. Distribute 35 N down,
12 N horizontally, 1.5 Nm overturning and ±0.4 Nm yaw across the
eight inner clamp holes. Report maxima over eight directions and both
torque signs. A rigid four-point support with equal stiffness gives
a worst absolute vertical reaction bounded by
$35/4+(1500/4)\sqrt{1/20^2+1/62.5^2}=28.44$ N per corner.
This simplified reaction omits prying. Check thread pull-out, slip
and preload in the actual torso rails.

### Yaw clamp compliance

Fix the eight bolt bores of each upper flange separately. The load
acts on the face that touches the race, at radii 30–31.65 and
35.4–38 mm respectively. The probe is the greatest absolute axial
displacement on that land. Compare a uniform reference pressure
equivalent to 100 N per screw with a separate perturbation of 35 N
and 1.5 Nm. The latter uses a linear pressure increment at 0°, 22.5°
and 45°, assuming preloaded contact across the full annulus.

| Flange and case | 2.2 mm mesh | 1.65 mm mesh | Fine mesh von Mises, 99.9th percentile / maximum |
| --- | ---: | ---: | ---: |
| Motor plate, reference pressure | 1.446 µm | 1.450 µm | 12.9 / 14.4 MPa |
| Outer clamp, reference pressure | 0.793 µm | 0.793 µm | 8.0 / 9.6 MPa |
| Motor plate, overturning increment | 0.235 µm | 0.236 µm | 1.7 / 2.3 MPa |
| Outer clamp, overturning increment | 0.114 µm | 0.114 µm | 0.9 / 1.3 MPa |

The 100 N reference lets the linear response be scaled. It gives no
tightening specification. Rigid bolt bores suppress local motion.
Real threads, deck compliance, contact loss, ring distortion and
settlement can change the result. [THK recommends steel flanges and
specific consultation on RAU screws][clamp]. Keep the aluminium
geometry conditional on measured runout and starting torque, housing
review and the [assembly checks](assembly.md#measure-before-applying-power).
All five part screens omit joint slip, tolerance errors and fatigue.
They cannot qualify the assembled structure or fall protection.

Reproduce with the [FreeCAD environment](README.md#reproduce-the-checks)
and Gmsh 4.15.2, scikit-fem 12.0.2, SciPy and CVXOPT 1.3.3. Run meshing
in a separate process to avoid mixing CAD kernels.

```sh
/tmp/neck-env/bin/python loads.py --solids /tmp/neck-solids
uv pip install --python /tmp/neck-env/bin/python gmsh==4.15.2 scikit-fem==12.0.2 scipy cvxopt==1.3.3
OPENBLAS_NUM_THREADS=1 /tmp/neck-env/bin/python stiffness.py /tmp/neck-solids
```

## Travel and stops

| Axis | Command box | Approximate first facing contact | Metal limit |
| --- | --- | --- | --- |
| Yaw | ±60° | ±65.00° | Depends on sleeve compression |
| Pitch | −15° to +40° | −16.54° to +41.75° | −17.5° to +43° |
| Roll | ±15° | ±17.0° | ±17.84° |

Three Ø10 sleeves sit on Ø5 shoulders at radius 51. The moving
sleeve overlaps the fixed ones by 9 mm axially in the nominal assembly.
Ideal first yaw contact is $76.25^\circ-2\arcsin(10/102)$. The solid
test brackets contact on both sides within 0.05° and checks the moving
platform up to ±64.9°. The pitch follower runs at
radius 28 against two replaceable 0.45 mm faces. The roll facing is
0.20 mm thick. Its contact angles come from the nominal mesh.
Adhesive retention, compression and energy capacity are unverified.

Across the extended pitch and roll grid the gravitational energy swing
is about 0.211 J. At assumed speeds of 90°/s yaw, 60°/s pitch and
45°/s roll the absolute kinetic energy bound from the model is about
0.015 J. Even 0.211 J absorbed in 0.45 mm implies about 470 N average
force if one face takes the whole event. The thin facings protect
contact surfaces. Provide a separate catch or energy absorber and
measure impact loads on a restrained rig before any power-loss trial.
A whole-robot fall requires separate protection for the camera, motors
and shoulders.

Budget $|\omega|t_d+\omega^2/(2a)$ plus calibration error, flex and
tolerances inside the trajectory. Even without delay, 60°/s at
6 rad/s² requires 5.24° to stop. Start braking well inside the
command box. The gap beyond a software limit cannot stop a full-speed
approach. Begin bench commissioning within ±5° under restraint.


[manual]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/manual/DM-J3507-2EC%20Gear%20Motor%20User%20Manual%20V1.2%202026-11-26.pdf
[drawing]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/drawings/2d/DM-3507-2EC-2D-20261130.PDF
[weight]: https://checkout.luxonis.com/products/oak-4-d
[bearing]: https://tech.thk.com/en/products/pdfs/en_a18_032.pdf
[slots]: https://github.com/Roboparty/roboparty_inference/blob/fe9784848f125166f58cafb7cf75e6c064b75296/src/robot_interface.cpp#L95-L106
[map]: https://github.com/Roboparty/roboparty_inference/blob/fe9784848f125166f58cafb7cf75e6c064b75296/src/robot_interface.cpp#L225-L281
[driver]: https://github.com/Roboparty/roboparty_motors/blob/a5c930a06a1648c2bc15c2c83ad0512ee9185258/src/drivers/dm/dm_motor_driver.cpp#L7-L10
[runtime]: https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src
[dm]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=3
[ak]: https://www.cubemars.com/product/ak40-10-robotic-actuator.html
[rbe]: https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb
[igus]: https://igus.partcommunity.com/3d-cad-models/FileService/CatalogFile/igus/igubal_gelenklager/gelenkkopf/kbrm_kblm_english.pdf?doctype=pdf&rev=1750832843400
[clamp]: https://www.thk.com/eu/en/products/cross_roller_ring/cross_roller_ring/design/0002/
