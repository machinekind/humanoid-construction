# R4 mechanism and load checks

[Prototype and comparison](README.md) · [Kinematics](motion.py) ·
[Solids and mass properties](model.py) · [Loads](effort.py) · [Fit](fit.py)

## Arrangement

X points forward, Y left and Z up. Dimensions are in mm. The origin lies
on the top plane of the torso rails. The two tilt axes cross at
$O=(10,0,109.5)$. Positive yaw looks left in neutral, positive pitch looks
down and positive roll lowers the right ear. Use joint order
$q=(\psi,p,r)$ for yaw, pitch and roll. The camera attitudes are

$$
R_3=R_z(\psi)R_y(p)R_x(r),\qquad R_4=R_y(p)R_x(r)R_z(\psi).
$$

The pitch ring turns on the posts. The housing rolls inside the ring.
A hollow journal carries the motor case, camera bar, camera and shell.
The inverted output reacts against the housing through the hub, two pins
and two compliant bushes. A positive camera rotation moves the case
relative to the restrained output. Recalibrate encoder zero and signs
on all three drives. The motors face different directions.

For example, the R3 command $(60,40,0)$ gives a 40° downward view.
The same three settings give only 18.75° down on R4. Matching the full
attitude would require $(53.00,22.76,-33.83)$ degrees, outside roll
travel. To generate [the gaze table](gaze.csv), first decompose the
target matrix on the small-roll branch. For a ray without a level
solution, vary R4 roll at 0.25° intervals, solve yaw and pitch for that
ray and keep the feasible setting with least absolute optical roll.
The optical axis is the local +X axis. A matching ray does not compensate
for parallax or movement of the optical centre.

## Crank geometry

The flange centres relative to $O$ are $(-63,\pm43,-66)$. The lower
balls travel in planes 3 mm farther out. Use the upper sign on the left.
The ball positions in the pivot frame satisfy

$$
\begin{aligned}
A_i &= R_y(p)R_x(r)(-40,\pm47.5,-23)^T,\\
D_i &= C_i + 38(\cos a_i,0,\sin a_i)^T,\quad C_i=(-63,\pm46,-66)^T,\\
\|A_i-D_i\| &= L_i=53.
\end{aligned}
$$

With $(x,y,z)=A_i-C_i$, take the branch

$$
a_i=\operatorname{atan2}(z,x)-
\arccos\left(\frac{x^2+y^2+z^2+38^2-L_i^2}{76\sqrt{x^2+z^2}}\right).
$$

The neutral crank angles are both −12.243°. Over 26,741 pairs on the
0.25° tilt grid the extremes are −50.93° and 56.45°. The solver checks
the return from encoder angles to tilt and compares the differentiated
constraint to central differences. With $u_i=A_i-D_i$, define

$$
d_i=u_i^T\frac{\partial D_i}{\partial a_i},\qquad
J_{ij}=\frac{u_i^T\partial A_i/\partial q_j}{d_i},\quad q_j\in\{p,r\}.
$$

The maximum two-norm condition number of $J$ is 2.93. With independent
±0.125 mm length errors at both ends of the tolerance interval, the
maximum rises to 2.99. The required crank angle changes by up to 0.407°
and upper ball misalignment reaches 21.59° at the assumed socket clocking.
Check that clocking under load. A free link can rotate around its stud.

## Motor demand

The [R3 reference](../loads.py) is recalculated from the R3 head solids.
The R4 calculation follows eight rigid groups. For reproducibility the
neutral mass split is given below. Centres use the group frames in
[motion.py](motion.py). Each 6710 contributes half its mass to each side
of the yaw interface. CAD order weights count each bearing once.

| Group | Mass, g | Centre, mm | Frame origin |
| --- | ---: | --- | --- |
| Fixed hardware and drive cases | 567.87 | (−32.33, 0, 33.76) | Torso top |
| Pitch ring and pins | 81.16 | (0, 0, 0) | Pivot |
| Roll housing, reaction plate and output | 197.68 | (−4.61, −0.01, −8.71) | Pivot |
| Camera and turning case | 1,074.30 | (−0.48, 0, 49.44) | Pivot |
| Each crank with its hardware | 35.14 | (3.93, ±6.52, ∓0.05) | Flange centre |
| Each link with its sockets | 4.47 | (0, 0, 26.50) | Lower ball |

The 674 g camera and 150 g motor envelopes follow the R3 mass model.
New aluminium, steel and PA12 parts use 2.70, 7.80 and 1.15 g/cm³.
Each 6710 bearing has an estimated mass of 34 g. The model
allocates motor mass to the case. Rotor and transmission dynamics need
measurement. The installed neutral centre is (−4.96, 0, 111.13) mm.

In SI units let $S=\sum_i m_i x_i$ be the first moment of mass.
Use the centre velocity Jacobian $V_i$ in world coordinates and the
angular velocity Jacobian $W_i$ in local axes. With central differences
of 0.0001° converted to radians, compute

$$
M=\sum_i(m_i V_i^T V_i+W_i^T I_i W_i),\quad
B=\operatorname{diag}(1,J^{-T}),\quad
E=g B(\partial S/\partial q)^T.
$$

$B$ maps generalized torque to the Z, left and right outputs by virtual
work. This keeps the coupling between the two tilt drives. The checks
include positive definite inertia, a parallel-axis check on yaw, the
potential gradient and equality of joint and motor power.

Take $g=9.81$ m/s², absolute angular acceleration limits
$\alpha=(6,6,5)^T$ rad/s² and joint drag allowances
$D=(0.12,0.08,0.05)^T$ Nm as in [R3](../mechanics.md).
The maxima in [comparison.csv](comparison.csv) bound each motor separately
over each design's own joint box. At a given configuration the bounds are

$$
\begin{aligned}
T_{hold}&=|E_z|,\\
T_{move}&=T_{hold}+|BM|\alpha+|B|D,\\
T_{both}&=T_{move}+0.5(T_{hold}+\sqrt{E_x^2+E_y^2}).
\end{aligned}
$$

Absolute values and the horizontal norm apply entry by entry for each
output. The last term allows 0.5 g up and 0.5 g in any horizontal
direction at once. These are design cases at zero speed. R3 symmetry
eliminates the yaw loop. R4 uses 13 yaw settings at 10° intervals for
347,633 configurations. Peaks can occur at different poses. For paired
directions, use the angular settings and per-drive values in the gaze table.

### Speed and mass sensitivity

Separately, [effort.py](effort.py) bounds speed-dependent terms over
13 × 23 × 13 configurations at 10°, 2.5° and 2.5° intervals. It uses
the Christoffel coefficients of $M$ with a central difference of 0.005°
and adds $\sum_{jk}|(B\Gamma)_{ijk}|v_jv_k$ per motor to $T_{both}$,
where $v=(90,60,45)^T$ °/s converted to rad/s. These are sampled upper
estimates for independent input signs. They exclude impact, drivetrain
friction beyond the budget and angular motion of the torso.

| R4 case, one change at a time | Peak crank, Nm | Peak Z, Nm | Rod estimate, N |
| --- | ---: | ---: | ---: |
| Nominal, with velocity terms | 0.539 | 0.147 | 18.21 |
| Add 50 g at (−50, 0, 60) mm | 0.575 | 0.181 | 19.72 |
| Add 100 g there | 0.613 | 0.215 | 21.43 |
| Shift rotating centre 5 mm aft | 0.567 | 0.218 | 19.80 |
| Shift rotating centre 5 mm forward | 0.573 | 0.206 | 18.04 |

The added point mass is a test load in the camera frame, independent of
cable drag. The balance cases translate the group centre at constant
centroidal inertia. A 100 g rear load exceeds the R3 working criterion
for the rods even though all motor torque estimates fit the catalogue.
Weigh the assembled harness and measure resisting torque through the sweep.

## Supports, pins and fault loads

The two [6710 bearings][smb] sit 22.8 mm apart. Their centres are at
$z=-10.8$ and $+12$ relative to $O$. The upper journal shoulder takes
weight. The lower keeper limits lift after a nominal 0.20 mm of movement.
The radial pair carries overturning moment so the yaw coupling primarily
transmits torque. The motor still sees coupling imbalance and transfers
camera load between its two case faces. Confirm allowable loads at both
interfaces with the manufacturer.

| Load estimate in the speed case | Value | Basis |
| --- | ---: | --- |
| Yaw stack axial | 18.38 N | Upward and lateral base loads plus motion of the centre |
| Yaw stack radial | 16.25 N | Worst tilt in the joint box plus angular acceleration and speed |
| Moment at bearing midpoint | 0.890 Nm | Centre offset and rotational inertia |
| One Ø4 drive pin | 21.06 N | One pin takes full Z torque at 7 mm radius |
| Projected bush pressure | 1.32 MPa | 4 mm engaged length |
| Radial reaction per 6710 | 78.55 N | Direct load, overturning and worst single-pin imbalance |
| Lower output from its rod | 18.21 N radial, 2.09 N axial, 0.134 Nm bending | Ball offset of 3 mm and axial component at 38 mm |
| Upper M3 cantilever | 74.7 MPa | Ideal root diameter 2.39 mm, lever arm 5.5 mm |

For the yaw payload [the calculation](effort.py) bounds angular velocity
by the sum of joint speeds and angular acceleration by the sum of
acceleration limits plus pairwise speed products. Apply
$(\alpha_{max}+\omega_{max}^2)\|x_{cm}\|$ to the centre and the same
angular factor to the largest centroidal principal inertia. With
$F_t$ the single-pin load, the larger radial reaction is bounded in this
two-support model by

$$
R \le (F_r+F_t)/2+(M_{bend}+0.0226F_t)/0.0228.
$$

The [SMB 6710 sheet][smb] gives 264 kgf static and 267 kgf dynamic
radial ratings. [MinebeaMitsumi L-1260ZZ][nmb] lists 363 N static and
831 N dynamic for the four pivots. For comparison with the R3 cross
estimate, two 18.21 N rods plus 1.353 kg at $\sqrt{1.5^2+0.5^2}g$
give about 57.4 N resultant before tilt inertia or moment sharing.
Catalogue radial ratings cannot establish preload, combined load life,
axial retention, stiffness or wear under small reversals.

The approximate rod force $F_i=1000|T_i|L_i/|d_i|$ attributes the
whole crank torque in Nm to the link. It includes the drive arm's own
demand and omits local contact dynamics. Use it for comparison with
the [R3 working check](../mechanics.md#fault-loads-and-joint-sizing).
The largest nominal leverage is 56.16 N/Nm, or 57.41 N/Nm with rod
length errors. The R3 working criterion is 20 N. The quoted KBRM-03
radial values are 50 N long term and 100 N short term.

A [3 Nm peak][motor] at adverse nominal geometry would produce about
168 N in one rod or 429 N at a single yaw pin. The nominal 20 N
constraint at the weakest crank geometry corresponds to just 0.356 Nm.
A fixed cutoff at that torque would also block some required poses.
Qualify a position-dependent limit with stopping margin and a common
fault response for both cranks. Verify actual output torque, joint
forces, thread strength, bushing creep and angular play before setting
limits. The expression clamps in FreeCAD provide no physical protection.

## Interfaces and proposed assembly order

The [CAD prototype](Czesio-Head-R4.FCStd) uses nominal thread envelopes.
Before machining, determine fits after coating, tolerances, tap pilots,
corner relief, engagement, fatigue margins and retention. Use the actual
[Damiao drawing][drawing] and inspect the supplied 48 V unit. Dimensions
in this section are checks on the concept.

1. Fit the two keyed posts and two saddles to the 6 mm bridge from
   below. Attach the bridge at $(\pm62.5,\pm20)$ with four M4×10 before
   installing the lower motors, which obstruct rear access. Leave the
   controller tabs at $y=\pm30$ clear. Fit the lower motor cases, crank
   dowels, cranks and screws as in [R3](../assembly.md).
2. Seat the two 50 × 62 × 6 bearings from opposite ends of the housing.
   Insert the Ø50 journal from the top, taking care to support the
   loaded ring. The Ø52.8 shoulder contacts the upper inner ring. The
   1 mm keeper below shares four front M3×8 screws with the 3 mm journal
   floor. The inverted case output datum is at $z=-12$. Check runout,
   shoulder contact, free rotation, axial float and resistance to pull-out.
   The 0.20 mm nominal gap is sensitive to the bearing width tolerance.
3. Fit the output hub and both Ø4×12 pins before closing the bottom.
   Use the Ø41 pattern on the back of the case for the camera bar.
   Four M3×16 pass through 1.75 mm of bar and 8 mm standoffs. Nominal
   reach is 6.25 mm into a 3.2 mm entry and 4 mm tapped region. Verify
   usable threads, rear cover capacity, standoff lands and connector
   clearance. The bar spans $z=33.9$ to $38.9$.
4. Fit the camera on its pads at $x=-10$, $y=\pm37.5$ using M4×8 with
   3 mm nominal reach. These drivers need access before the pitch ring
   goes on. Lower the supported cartridge through the ring. Fit the
   opposed roll pivots at $x=\pm44$ bearing centres.
5. The 6 mm reaction plate closes the bottom. Engage both blind bushes
   with 4 mm pin overlap and 1 mm tip clearance. Secure the four legs.
   Place the assembly between the posts, then install the pitch pivots
   with bearing centres at $y=\pm54$. All four pivots have Ø6 × 8
   shoulders, M5 threads and 6 × 12 × 4 bearings seated against 1 mm
   shoulders. Place a 1.95 mm sleeve on either side of each inner race.
   The nominal gap is 0.05 mm per side. Select a locating side, gauge
   end float and confirm that no shoulder, relief or sleeve rubs a seal.
6. Gauge 53 mm between rod ball centres, check both threads and locknuts,
   fit the links and mark the socket clocking. Support the payload during
   assembly. Fit the shell and check the actual rear connector and strain
   relief before moving the mechanism by hand.

## What was checked

[Assembly verification](assembly.py) reopens the delivered document and
compares its placements at 27 poses plus an out-of-range input against
the analytic model. It also checks the part codes, group membership,
estimated weights, volumes and centres. [Fit verification](fit.py) tests
neutral intersections with OpenCascade, includes the controller mounting
features, measures the pivot seats, checks 70 staged screw and driver
paths and checks vertical insertion into the ring. Driver probes extend
45 mm and omit handles.

The mesh sweep tests the moving groups against each other and the R3
torso bounds at 1,092 combinations of joint angles. It excludes intended
bearing, shaft and ball contacts. Closest sampled gaps include the
following pairs.

| Pair | Gap, mm |
| --- | ---: |
| Post to shell | 6.554 |
| Roll structure to pitch ring | 0.771 |
| Roll structure to camera group, apart from bearing interfaces | 0.595 |
| Upper link to reaction hardware | 0.465 |
| Lower link to base hardware | 0.618 |
| Upper socket to its mounting hardware with ±5° spin and length errors | 0.366 |
| Lower socket to its mounting hardware with ±5° spin and length errors | 0.547 |

This is a sampled rigid-body calculation. Tolerances, deflection, thermal
growth, uncontrolled socket spin, overtravel, moving cables and collision
between samples can consume the small gaps. The new posts, bridge and
housing need their own stiffness and fatigue checks. The R3 stiffness
results apply only to R3.

**Release boundary.** R4 is a digital comparison prototype. Provide
positive stops, a mechanical catch, qualified cable routing and retention,
then measure stopping distance and prove fault handling under restraint.
Revisit the [48 V electrical limits](../mechanics.md#48-v-supply) and
the [R3 bench sequence](../README.md#bench-sequence), including the hot
hold and mixed-cycle test. Revalidate walking for the higher centre of
mass and the new load path before any whole-body trial.

[smb]: https://www.smbbearings.com/firebrick/ckeditor/plugins/upload/Uploads/Documents/bearingpdfs/6710-thin-section-bearing-50x62x6mm.pdf
[nmb]: https://product.minebeamitsumi.com/en/product/category/bearing/miniature_small/parts/L1260ZZ.html
[drawing]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/drawings/2d/DM-3507-2EC-2D-20261130.PDF
[motor]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=7
