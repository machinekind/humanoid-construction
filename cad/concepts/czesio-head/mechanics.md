# Czesio head design calculations

This is a fixed-torso bench load case. Dimensions are in millimetres. Angles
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
Let $O=(0,0,125)$ be the common centre in the bridge frame. The head
orientation is $R_z(\psi)R_y(\theta)R_x(\phi)$. Rolling about the optical
direction preserves the gaze vector. The offset lens centres still translate.

| Interface | Concept dimensions and construction |
| --- | --- |
| Torso | Front RB000171_01 and rear RB000170_02. The installed models have 6 mm thick rails and Ø3.3 pilot geometry. The reference identifies M4 taps at $x=\pm62.5$, $y=-30,-20,\ldots,30$. Check actual thread depth and perpendicularity. |
| Bridge | 140 × 80 × 6, Ø50 yaw aperture, fourteen Ø4.4 clearance holes. Eight recessed low heads at $y=\pm20,\pm30$. With 4.4 mm under the head an M4×10 enters 5.6 mm. Gauge the cross-drilled end holes first. |
| Yaw | The drop seat carries the rear case at $z=-14.9$ with four M3×12 on PCD 41. The output face at $z=23$ supports the 6 mm deck through six recessed M3×6 on PCD 24. Registration, shear transfer and bearing capacity need verification. |
| Side drives | Flanges face outwards at $(-58,\pm43,72)$. Each 5 mm saddle uses four M3×8 housing screws. A 12 mm crank hub passes through the saddle and uses six M3×16 output screws. The Ø4 × 13.3 pin spans the 4 mm web. Verify the locating holes, plug exits and tool clearance before detailing. |
| Cross | Ø6 pitch pins, Ø6 roll shaft, four 6 × 12 × 4 bearing envelopes. Two bearings per axis. The shaft, cross and fork carry the head weight even with the rods disconnected. Provide shoulders, retention, one axial locating side and means to align the bearing bores. |
| Camera and face | The roll shaft carries a spine, transverse camera rail and the rear clevis. The shell carries no linkage reaction. The lip stays 64 mm forward and 44 mm above the cross. The rail screws enter the bottom Luxonis holes. |

Use the [J3507 drawing][drawing] and the measured drive for final fits.
The manufacturer's centre recess in the imported flange differs from the
drawing. The prototype uses the six output holes and assumes no central
register. The rod ends and bearings represent required envelopes. The
model still needs load-rated ends, pin retention, assembly access and a
tolerance stack for the two bearing pairs.

### Outboard cranks

The two cases now fit between the original saddles. Their backs face each
other across a 10.2 mm gap. The outside faces of the crank webs are at
$|y|=55$ mm. The screw heads reach 58 mm. The rods run on the inside of
the webs at $|y|=45$ mm in neutral. This keeps the joints inside the crank
outline. Confirm connector access between the drives on real hardware.

| Neutral rear view, previous layout | Neutral rear view, current layout |
| --- | --- |
| ![Cases outside the saddles](views/Outboard-Cases.png) | ![Cases inside the saddles](views/Inboard-Cases.png) |

The two views use the same scale. The neck below the camera yoke narrows
from 167.8 to 116.0 mm including screw heads. The drive centres move from
$|y|=64.95$ to $24.05$ mm while $x=-58$ mm stays fixed. The resulting drop
in yaw inertia from translating the two 150 g drives alone is
$2(0.150)(0.06495^2-0.02405^2)=0.00109$ kg m². This excludes the cranks
and wider upper lug. Moving both drives inwards symmetrically retains
their fore-aft counterbalancing moment.

The outboard rods need wider upper attachment points. Moving these 5 mm
forward and using 60 mm rods clears the front edges of the saddles when
looking up with roll. The shorter pitch lever increases the worst upward
acceleration demand per crank from 0.564 to 0.666 Nm. The static peak
bending moment changes from 0.195 to 0.196 Nm. The separate comparison
below isolates the effect of placing the motors behind the yaw axis.

## Balancing the yaw output

Two different loads matter. The yaw motor supplies torque about its own
axis. The bearings resist bending about horizontal axes. With the robot
upright at rest, gravity produces the second load even when yaw torque is
zero. Let $\mathbf S=\sum_i m_i\mathbf r_i$ in kg m, with positions measured
from the output face and the fixed bridge excluded.

$$
\mathbf M_g=(-g S_y,\ g S_x,\ 0),\qquad M_\perp=g\sqrt{S_x^2+S_y^2}.
$$

[loads.py](loads.py) uses the linked FreeCAD solids, their placements and
provisional densities in g/cm³. Aluminium uses 2.70, steel and fasteners
7.80 and the shell 1.10–1.15. Each complete 150 g drive is counted once
at the centre of its envelope. The [674 g camera][weight] is at the
bounding-box centre. The true mass distributions, cables, added guards
and retention hardware are unknown. Measure them before release.

| Group | Estimated mass | Estimated centre in neutral |
| --- | ---: | --- |
| Camera, moving yoke, jaw, crown, shaft and attached hardware | 0.937 kg | Relative to the cross, $(22.84,0,42.93)$ mm |
| Complete rotating stage including the above | 1.568 kg | Relative to the yaw flange, $(-3.91,0.11,103.30)$ mm |
| Complete installation including the fixed drive and bridge | 1.936 kg | Use this additional mass in the standing and walking model |

For a controlled comparison, translate only the centres of the two 150 g
drives from $x=-5$ to $-58$ mm. Keep the new shell, linkage, fasteners and
camera in both calculations. This isolates a **signed** change in $M_y$ of
$-2(0.150)(0.053)g=-0.156$ Nm. The first column represents a mass comparison only. The magnitudes below include roll.

| Position | Centres at −5 mm | Centres at −58 mm |
| --- | ---: | ---: |
| 15° up, level | 0.014 Nm | 0.170 Nm |
| Neutral | 0.096 Nm | 0.060 Nm |
| 40° down, level | 0.301 Nm | 0.145 Nm |
| 40° down, 15° roll | 0.309 Nm | 0.169 Nm |
| Maximum over all 26,741 samples | 0.310 Nm | **0.196 Nm** |

The maximum drops 37% and moves from looking down to looking up with roll.
At neutral the residual moment points backwards. The deck deliberately
carries some rear bias to reduce the forward excursion during a nod.
A 10 mm error in the assumed camera centre alone changes the level
moment by up to 0.066 Nm. Trim the fore-aft location after weighing.
The rear cases stay on the platform during pitch. The tilt drives still
hold the face against gravity. Moving the camera closer to the cross helps
those drives.

### Bearing and transmission decision

| Check | Recessed yaw output in [Head.FCStd](../../assemblies/Head.FCStd) | Earlier RU42 and 3:1 belt option |
| --- | --- | --- |
| Load path | Deck → motor output bearings → case → drop seat → bridge | Deck → separate bearing → bridge. The offset motor supplies belt torque and takes belt tension. |
| Torque and speed for a 90°/s turn | 0.240 Nm at 15 rpm in the base sizing case | 0.094 Nm at 45 rpm with 85% belt efficiency, before extra belt drag |
| Parts and adjustment | Integral 7:1 gearhead, one output joint and no external transmission | Integral gearhead plus two pulleys, tension adjustment, alignment, bearing seats and belt guard |
| Main risk | Unknown combined load rating, runout and stiffness at the camera | Added mass, backlash or belt compliance, tooth loads and pinion side force. The RU42 alone adds about 290 g before redesigning the carrier. |

A 0.020 kg m² yaw inertia, 6 rad/s² acceleration and 0.12 Nm drag allowance
give $T_z=0.240$ Nm. These are sizing assumptions. Gravity imposes 15.39 N
axial load. With a separate horizontal base acceleration of $0.5g$,
radial load reaches 7.69 N. Maximizing over its direction at each pose gives

$$
M_{\perp,\max}=M_\perp+0.5g|S_z|,\qquad
|T_z|_{\max}=0.240+0.5M_\perp.
$$

The individual maxima are **1.004 Nm bending** and **0.338 Nm yaw**.
They occur for different acceleration directions. A separate upward $0.5g$
case gives 23.08 N axial and 0.294 Nm maximum bending. These scenarios omit
impacts, flex, fast upper-body rotations and coupled acceleration terms.

The [drive manual][manual] gives motor torque. It does not establish a
permissible combined bearing load or overturning moment. Obtain the load
curve with the reference plane, moment arm, duty and stiffness. Include
the extra lever arm from flange to bearing. If that cannot be qualified,
support the platform on an independent coaxial bearing and transmit
torque through a coupling that tolerates misalignment. Keep the motor
centred if the bearing bore and height permit it. Return to the
[RU42][bearing] and offset belt layout if packaging requires it.

## Inverse kinematics

In the yaw frame, relative to $O$, take $s=+1$ for left and $s=-1$ for right.
The flange origin lies at $y=43s$. Point $C_s$ is on the same axis in the
plane of the lower ball centre.

$$
C_s=(-58,45s,-53),\qquad A_s=R_y(\theta)R_x(\phi)(-31,45s,0)^T
$$

$$
D_s=C_s+38(\cos\alpha_s,0,\sin\alpha_s),\qquad
\lVert A_s-D_s\rVert=60.
$$

With $(x,y,z)=A_s-C_s$ the forward neutral branch is

$$
\alpha_s=\operatorname{atan2}(z,x)-
\arccos\frac{x^2+y^2+z^2+38^2-60^2}{76\sqrt{x^2+z^2}}.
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
1.771. The cranks span −43.49° to 37.20°. Upper joint misalignment reaches
16.46°. Specify additional travel for tolerances and verify actual ball
cups. At 60°/s pitch and 45°/s roll the maximum crank speed is 20.80 rpm.

| Pitch | Roll | Left crank | Right crank |
| ---: | ---: | ---: | ---: |
| −15° | 0° | −22.61° | −22.61° |
| 0° | 0° | −9.19° | −9.19° |
| 0° | 15° | 8.49° | −28.78° |
| 40° | 0° | 19.92° | 19.92° |
| 40° | 15° | 37.20° | 7.60° |

## Control compared with the ankles

A neck command is a gaze target plus roll. The two tilt motors form one
coupled mechanism like **one** ankle. Neither foot contact nor a balance
policy is needed to hold a bench pose. Near neutral,

$$
J(0,0)\simeq
\begin{bmatrix}0.851 & 1.235\\0.851 & -1.235\end{bmatrix}.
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
| Single-axis joint | Local MIT position and velocity gains | Yaw uses the same approach, output angle equals deck angle after calibration. |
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

Reject both outputs on stale data, inconsistent angles, loss of a partner
or excessive effort. Provide a mechanical catch for loss of torque. Start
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

Specify **DM-J3507-2EC (48 V)** on all three order lines. Use the switched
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

[loads.py](loads.py) differentiates the first moments of the entire moving
assembly including the rods and cranks. It uses pitch and roll inertias
of 0.012 and 0.008 kg m², accelerations of 6 and 5 rad/s² and 0.08 and
0.05 Nm for drag. These provisional allowances total 0.152 and 0.090 Nm.
For each crank take the absolute value of the gravity effort and add the
corresponding row of $|J^{-T}|(0.152,0.090)^T$. For the lateral case add
the maximum effort for any horizontal acceleration direction, independently
per crank. The vertical and lateral cases are separate.

| Maximum over the sampled workspace | Estimate |
| --- | ---: |
| Gravity at pitch and roll, independent maxima | 0.408 and 0.102 Nm |
| One crank at rest under gravity | 0.327 Nm |
| One crank with the stated allowances | 0.502 Nm |
| One crank with allowances and 0.5 g upward torso acceleration | 0.666 Nm |
| One crank with allowances and 0.5 g lateral torso acceleration | 0.630 Nm |
| Pushrod axial load with allowances on a stationary torso | 13.43 N |
| Maximum axial force per unit crank torque | 39.51 N/Nm |

The 0.666 Nm scenario uses about 83% of nominal output torque. This is
a selection estimate. Confirm slow-speed holding temperature and continuous
duty at the measured loads. At the 3 Nm catalogue peak a jam could put
about 119 N into one rod before impact factors. Size pins, seats, buckling
resistance and protection for credible fault loads.

## Travel and stops

The two Ø7 bumper posts and the Ø7 dog lie on radius 46. Ideal first
contact is $73.5^\circ-2\arcsin(7/92)=64.77^\circ$ to either side.
A 60° turn now corresponds to 60° at the output flange. The CAD posts
locate contact only. Specify energy absorption and post retention.
Provide cushioned pitch and roll stops at the cross before powered testing.
A crank stop alone cannot enforce the coupled workspace. Begin with a
smaller software box. Include reaction delay and stopping distance
$|\omega|t_d+\omega^2/(2a)$ in the approach profile. Even without delay,
60°/s at 6 rad/s² needs 5.24° to stop. Slow down before reaching the limit.

[manual]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/manual/DM-J3507-2EC%20Gear%20Motor%20User%20Manual%20V1.2%202026-11-26.pdf
[drawing]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/drawings/2d/DM-3507-2EC-2D-20261130.PDF
[weight]: https://checkout.luxonis.com/products/oak-4-d
[bearing]: https://www.sferatech.com.br/catalogos/thk/rolamento_rolo_cruzado/ru.pdf
[slots]: https://github.com/Roboparty/roboparty_inference/blob/fe9784848f125166f58cafb7cf75e6c064b75296/src/robot_interface.cpp#L95-L106
[map]: https://github.com/Roboparty/roboparty_inference/blob/fe9784848f125166f58cafb7cf75e6c064b75296/src/robot_interface.cpp#L225-L281
[driver]: https://github.com/Roboparty/roboparty_motors/blob/a5c930a06a1648c2bc15c2c83ad0512ee9185258/src/drivers/dm/dm_motor_driver.cpp#L7-L10
[runtime]: https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src
[dm]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=3
[ak]: https://www.cubemars.com/product/ak40-10-robotic-actuator.html
[rbe]: https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb
