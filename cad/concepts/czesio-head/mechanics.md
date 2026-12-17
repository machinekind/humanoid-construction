# Czesio head design calculations

This is a fixed-torso bench load case. Dimensions are in millimetres. Angles
in tables are degrees. The reference is variant B in the supplied
`Roboto-Neck-Analysis-Machinekind.pdf`, pp. 20–28. Its bare linkage and the
assembled head have different limits.

## Why these three axes

Yaw moves the base of a two-rod parallel mechanism (2-RSS + U). A fork
supports the pitch cross from both sides. A shaft through that cross supports
roll in two bearings. The cranks point rearward. Nodding drives them together,
tilting drives them in opposite directions. The drives face inwards from
outside the rods so the original 56 mm crank-plane separation can be kept
with 37.9 mm long motors.

| Layout | Consequence for this build |
| --- | --- |
| Serial yaw, pitch, roll | Simplest position control. The pitch stage must carry the roll drive and route its moving harness around the OAK. Keep as a fallback if the small ball ends cannot articulate under load. |
| Two rear cranks and rods | Selected. Both drives contribute to pitch. Their cases ride on yaw only. The jaw can occupy the space in front of the rods. Joint motion needs an inverse kinematic map. |
| Differential capstan | Could reduce mass above the shoulders. Adds cable pretension, matching drum radii, slip tests and output sensing before the camera harness can be evaluated. |
| Front cranks, variant A | Compete with the chin. The source also predicts just 46% of neutral roll stiffness at 60° pitch versus 79% with the rear pair. |

## Datums and load path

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
| Saddle | 6 mm aluminium web, 140 × 80 with a left front extension to $y=57$. Fourteen Ø4.4 clearance holes. Use eight recessed low heads at $y=\pm20,\pm30$. With 3.8 mm remaining under a head, a 10 mm screw would enter 6.2 mm. Gauge the cross-drilled end holes before choosing lengths. |
| Yaw bearing | [THK RU42 dimensions](https://www.sferatech.com.br/catalogos/thk/rolamento_rolo_cruzado/ru.pdf), 20 × 70 × 12, 290 g. Outer ring fixed, six Ø3.4 on PCD 57. Inner ring rotating, six M3 through on PCD 28. Ø36 shoulders clear the Ø40 saddle hole. Split the available thread depth between top and bottom fasteners and check that they cannot meet. |
| Yaw drive | Motor axis at $(32.56,37.46)$ below the saddle. Use the ring for axial, radial and overturning loads. The belt drives the inner ring. Keep the centre bore for the paired drives' leads. |
| Turret | 58 × 108 × 6 deck at $z=23\ldots29$. Separate 4 mm motor saddles, 6 mm pitch fork plates at $\lvert y\rvert=13\ldots19$ with wider feet. Mount the deck before fitting the uprights. Keep screw heads flush under the feet. |
| Cross | Ø6 pitch pins, Ø6 roll shaft, four 6 × 12 × 4 bearing envelopes. Two bearings per axis. The shaft, cross and fork carry the head weight even with the rods disconnected. Provide shoulders, retention, one axial locating side and means to align the bearing bores. |
| Camera and face | The roll shaft carries a spine, transverse camera rail and the rear clevis. The rail carries the camera and temples. The crown lifts off for service. The vented lower face comes off separately. The shell carries no linkage reaction. |

The inward faces of the drive output registers are at $|y|=44$. The crank
web occupies $35\ldots39$, reached through the saddle bore by a 5 mm boss.
The crank planes in the equations pass through the ball centres.
The 24 mm six-hole output pattern and 41 mm four-hole housing pattern follow
the [Damiao selection guide, p. 6][dm]. Check actual pilots, hole clocking
and the plug exits on the purchased drive before detailing the plates.
The orange solids show route allowances. Connector bodies and screw access
need a hardware mock-up.

## Inverse kinematics

In the yaw frame, relative to $O$, take $s=+1$ for left and $s=-1$ for right.

$$
C_s=(-5,28s,-51),\qquad A_s=R_y(\theta)R_x(\phi)(-35,30s,0)^T
$$

$$
D_s=C_s+40(-\cos\alpha_s,0,\sin\alpha_s),\qquad
\lVert A_s-D_s\rVert=51
$$

With $(x,y,z)=A_s-C_s$ the rearward neutral branch is

$$
\alpha_s=\operatorname{atan2}(z,-x)-
\arccos\frac{x^2+y^2+z^2+40^2-51^2}{80\sqrt{x^2+z^2}}.
$$

For $q=(\theta,\phi)$ the rows of the dimensionless Jacobian are

$$
J_{si}=\frac{(A_s-D_s)\cdot\partial A_s/\partial q_i}
{(A_s-D_s)\cdot\partial D_s/\partial\alpha_s},
\quad
\dot\alpha=J\dot q,\quad \tau_m=J^{-T}\tau_q.
$$

[neck.py](neck.py) checks link closure, compares analytic derivatives with
central differences and evaluates both grids at 0.25° increments. The two
pitch/roll motors share a sign convention in the model. Calibrate the sign
and zero of **each** mirrored motor before applying any command.

| Quantity | Reference linkage | Assembled bench target |
| --- | ---: | ---: |
| Pitch and roll | −25…60, ±20 | −15…40, ±15 |
| Poses | 54,901 | 26,741 |
| Crank angle | −35.16…67.13° | −22.87…47.49° |
| Maximum condition number of $J$ | 1.242 | 1.208 |
| Lowest tip relative to O | −74.04 | −66.55 |
| Upper ball transverse misalignment | 20.21° | 16.10° |
| Lower ball transverse misalignment | 2.25° | 2.25° |
| Largest axial force per unit crank torque | 42.13 N/Nm | 30.89 N/Nm |

| Pitch | Roll | Left crank | Right crank |
| ---: | ---: | ---: | ---: |
| −15° | 0° | −11.46° | −11.46° |
| 0° | 0° | 1.47° | 1.47° |
| 0° | 15° | 12.40° | −9.91° |
| 40° | 0° | 36.20° | 36.20° |
| 40° | 15° | 47.49° | 25.78° |

Use joint coordinates in the controller. Check the joint box, crank limits,
rate, branch continuity and Jacobian before sending commands. Reject an
unreachable pair together. Independent crank saturation can produce a roll
error. Estimate the pose from both measured crank angles with the previous
pose as the initial guess. Verify it against independent pitch and roll
measurements before relying on it for camera extrinsics. Use synchronized
joint timestamps and the measured transform from the rail to the optical frame.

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

### Head mass and gravity

The [OAK 4 D Wide product data][oak] give 674 g. Use the measured unit
weight at build time. The shell group has about 192 cm³ of solids. At an
assumed effective 1.10 g/cm³ it contributes 211 g. The cradle and cross
contribute about 99 g using 2.7 g/cm³ for aluminium, 7.8 for steel and 1.2
for the clamp. That gives about 984 g before fittings, lead, trimming
and modelling uncertainty. The sizing case reserves the remaining 266 g
up to **1.25 kg**. The turret drives, yaw ring and bridge are separate.
Budget roughly 2.4–2.7 kg on the torso for the entire concept, excluding
the computer and power conversion. Weigh it before updating the robot model.

Assume a symmetric centre of mass $(x,0,z)=(0.035,0,0.050)$ m from O.
These are design assumptions. Approximate the camera centre alone at
$(44.3,0,49)$ mm. Its level gravitational moment is about 0.293 Nm.
For the complete moving head the holding torques in SI units are

$$
\tau_g=-mg\begin{bmatrix}
x\cos\theta+z\sin\theta\cos\phi \\
z\cos\theta\sin\phi
\end{bmatrix}.
$$

Use pitch and roll inertias of 0.012 and 0.008 kg·m² about O and accelerations
of 6 and 5 rad/s² as sizing scenarios. Allow 0.08 and 0.05 Nm for harness
drag and friction. Bound the magnitude on each motor by
$|J^{-T}\tau_g|+|J^{-T}|(0.152,0.090)^T$, with entrywise magnitudes.
This ignores speed coupling, drive reflected inertia, shocks and the
acceleration of a walking torso.

| Computed maximum in the bench box | Result |
| --- | ---: |
| Gravity at pitch and roll, independent maxima | 0.723 and 0.159 Nm |
| One crank at rest | 0.461 Nm |
| One crank with the stated allowances | **0.606 Nm** at 40° pitch and 15° absolute roll |
| Ratio of nominal rating to this demand | 1.32 |
| Output speed at simultaneous 60°/s pitch and 45°/s roll | 14.53 rpm |
| Axial force with the same torque allowances | 18.72 N |

At a 0.5 g upward torso acceleration, scaling the gravity term by 1.5
already takes the limiting motor to about **0.84 Nm**. This crosses the
nominal rating. First reduce the forward and vertical moment arms by
moving the camera rail inboard and lowering it where clearance allows.
Recheck the lens line, linkage and harness after shimming. If the measured
duty cycle still demands more, resize the drive pair. Verify continuous
low-speed holding temperature. Peak torque is a fault-load input here.

Specify 51 mm adjustable centre-to-centre rods, Ø5 shank allowance, Ø9
joint envelopes, Ø4 pins and at least 25° upper misalignment **with** the
retainers fitted. A motor delivering 3 Nm could put 93 N into one rod
within the bench box. Use a preliminary bidirectional proof target of
200 N per complete rod assembly in a separate guarded fixture. For a solid
4 mm pin and a 7 mm overhang, $32Fe/(\pi d^3)$ is about 104 MPa at 93 N.
Check the actual thread root, joint pull-out, web bending, fatigue and
clearance under load. The CAD spheres only locate the joint centres.

### Yaw drive and stopping

Use a matched 2 mm pitch, 6 mm wide, 100-tooth belt with 24 and 72 tooth
pulleys. Pitch radii are 7.639 and 22.918. The open-belt equation with
$d=R-r$ gives $C=49.629$ for a 200 mm pitch length.

$$
L=2\sqrt{C^2-d^2}+\pi(R+r)+2d\arcsin(d/C)
$$

Small-pulley wrap is about 144°, or 9.6 teeth. At an assumed yaw inertia
of 0.020 kg·m², acceleration of 6 rad/s² and 0.12 Nm combined drag, yaw
needs 0.24 Nm at the ring. At 85% external efficiency the gearhead needs
0.094 Nm. A 90°/s turn needs 45 rpm at the pinion. Working differential
belt tension is about 12.3 N at the pinion. Commanding rated motor torque
instead gives about 105 N before pretension. Check tooth capacity, flange
retention, shaft radial load and tension adjustment before setting limits.
The model shows pitch envelopes with fixed centres. Detail an adjustable
carrier or eccentric before ordering the belt.

The two Ø7 bumper posts and the Ø7 dog lie on radius 46. Ideal first
contact is $73.5^\circ-2\arcsin(7/92)=64.77^\circ$ to either side.
A 60° turn already rotates the motor output through 180°. Unwrap its angle
and add an independent yaw reference for startup and belt-slip detection.
Provide cushioned pitch and roll stops at the cross before powered testing.
A crank stop alone cannot enforce the coupled workspace. Begin with a
smaller software box. Include reaction delay and stopping distance
$|\omega|t_d+\omega^2/(2a)$ in the approach profile. Even without delay,
60°/s at 6 rad/s² needs 5.24° to stop.

[dm]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=3
[ak]: https://www.cubemars.com/product/ak40-10-robotic-actuator.html
[oak]: https://shop.luxonis.com/products/oak-4-d?variant=46428694479071
[manual]: https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/manual/DM-J3507-2EC%20Gear%20Motor%20User%20Manual%20V1.2%202026-11-26.pdf
[rbe]: https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb
