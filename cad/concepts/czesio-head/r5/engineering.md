# R5 engineering checks

[Prototype](README.md) · [Loads](comparison.csv) · [Geometry](geometry.py) · [Structural results](structure.csv) · [Cost](cost.md)

## Why this geometry

X points forward, Y left and Z up from the top of the torso rails. Use
millimetres for coordinates. The pivot rises 2 mm to $O=(10,0,111.5)$.
The shaft faces stay at $(-53,\pm43,43.5)$ on fixed saddles. For yaw,
pitch and roll $(\psi,p,r)$ the optical frame is $R_y(p)R_x(r)R_z(\psi)$.
The orange Z case carries the camera. Its inverted output reacts against
the tilt frame. The teal drives work together on both tilt axes.

With the upper sign on the left, the link closure in the pivot frame is

$$
A_i=R_y(p)R_x(r)(-39,\pm48,-23)^T,\quad
D_i=(-63,\pm46,-68)^T+40(\cos a_i,0,\sin a_i)^T,\quad
\|A_i-D_i\|=53.
$$

Use the forward branch and [R4 Jacobian](../r4/engineering.md#crank-geometry)
with the new dimensions. Common crank motion primarily controls pitch.
Differential motion rolls the head. Angles are −8.064° at neutral, ranging
from −44.33° to 55.92° over the 0.25° tilt grid. [geometry.py](geometry.py)
compares the analytic derivative to central differences and inverts both
encoder angles at 26,741 poses. With independent ±0.125 mm rod errors,
maximum condition number is 2.865, crank drift 0.372° and upper pin
inclination 21.86° at the assumed clocking. Calibrate each encoder zero
and direction on the measured assembly.

[search.py](search.py) samples 320,000 discrete combinations with replacement
using seed 5481. It varies crank radius, rod length, shaft position, drop,
lug position and camera height. Closure, leverage, speed, articulation
and clearance screens retain 7,143 samples. Keeping the stock M3×30 studs,
53 mm links and saddle centres reduces tooling changes. A local grid of
4,320 choices yields 586 feasible candidates, then 53 after tighter pin,
force and leverage filters. [candidates.csv](candidates.csv) marks the
built choice on the Pareto frontier for two crank loads, two rod forces,
speed and height. Ranking reuses rigid-group inertias and shifts the
camera centre approximately. It omits velocity terms. Only the selected
variant has a full solid, fit and dynamics evaluation. The stop study
below explains the move from a 41 mm to a 39 mm lug setback.

## Mechanical changes and assembly

Follow the [R4 sequence](../r4/engineering.md#interfaces-and-proposed-assembly-order)
with the following changes. Use the [new solids](design.py) and match
the two handed cranks, posts and saddles to the FreeCAD groups.

1. Fit the posts and saddles on the open 6 mm bridge. Mount to the four
   rail holes at $(\pm62.5,\pm20)$ before fitting the motor cases. Install
   the two M3×8 pitch stop screws from inside the posts **before** the ring.
   Their centres in the pivot frame are $(-2.45,\pm51,-11.47)$ at the
   seating faces. Keep the rearward offset on both hands. Fit the lower
   motors and 40 mm cranks with their locating pins.
2. Build the yaw cartridge with the R4 journal, keeper and two 6710s.
   Gauge the 0.20 mm reverse gap and verify axial retention. Install
   the yaw stop before the camera. Its M3×20 screw bears on a 17 mm
   pillar at $(-37.25,0)$ and has 3 mm nominal reach in the rear ear.
   Inspect blind thread runout and remaining wall above the M5 pivot.
   At either yaw limit the stop meets a camera screw head. This interface
   has no verified impact capacity.
3. The 5 mm camera bar sits at local $z=27.9$ to $32.9$, 6 mm lower.
   Four M3×10 screws pass through 1.75 mm of bar and 2 mm spacers
   for 6.25 mm reach. Verify the actual back cover, connector and
   usable threads. Attach the OAK with M4×8 before inserting the
   cartridge through the ring. Fit the roll pivots, then the open
   reaction plate with its two integral roll stops, bushes and legs.
4. Support the ring between the posts. Fit the pitch pivots and gauge
   float. Each Ø6 shoulder has a 1.95 mm sleeve either side of the
   4 mm inner race with 0.05 mm nominal end gaps. Finish the proposed
   6 × 7.5 × 2 blanks to 6.1 × 7.4 × 1.95 mm and inspect after coating.
   The [L-1260ZZ sheet][nmb] gives 7.70 and 10.48 mm inner and outer
   reference diameters. Check shoulder fillets, shield clearance and
   race contact on actual parts.
5. Gauge the two rods, lock both ends, mark clocking and check the
   entire arc by hand under restraint. Four M3×8 screws secure the
   41.63 g ventilated PA12 hood to the bar. It replaces 115.80 g
   of crown, temples and chin before fasteners. The open underside
   gives up chin protection. Verify print warpage, camera field,
   ingress protection, heat flow and fastener retention.

[document.py](document.py) reopens the saved assembly and compares
27 poses and a clamped command with the independent Python solution.
[verify.py](verify.py) checks neutral solid intersections with controller
mounts, seats, 67 staged driver and screw extraction paths and vertical
cartridge insertion. Driver probes extend 45 mm and omit handles.
Nominal cylinders represent threads. Finalise pilot sizes, tool access,
fits, edge relief, coating and fastener preload before cutting.

## Drive loads and bearings

[performance.py](performance.py) uses the [same virtual work model](../r4/engineering.md#motor-demand)
for both revisions. The input masses include a 674 g camera and three
150 g motor cases. Aluminium, steel and PA12 use 2.70, 7.80 and 1.15 g/cm³.
Each yaw bearing is estimated at 34 g, split equally between the rotating
and fixed sides of its interface. The neutral assembly centre is
$(-4.243,-0.001,108.291)$ mm. The rotating group's centre moves from
$(-0.48,0,49.44)$ to $(2.25,0,42.42)$ relative to the pivot.
This explains the **higher nominal Z demand** despite less inertia.
The rear test mass partly counterbalances that offset.

Hold includes gravity. Motion adds independent accelerations of
$(6,6,5)$ rad/s² and joint drag of $(0.12,0.08,0.05)$ Nm in yaw, pitch,
roll order. The combined case adds 0.5 g up and 0.5 g in any horizontal
direction. A grid of 347,633 poses covers these zero-speed cases.
A separate grid of 3,887 poses adds absolute Christoffel terms for
$(90,60,45)$ °/s. Peaks are per output and can occur at different
poses. The rod estimate assigns the full crank effort to the linkage.
It is a sizing proxy. The [R3 reference](../mechanics.md#fault-loads-and-joint-sizing)
uses 20 N as a working criterion.

| R5 scenario | Left, Nm | Right, Nm | Z, Nm | Higher rod, N |
| --- | ---: | ---: | ---: | ---: |
| Hold | 0.1370 | 0.1370 | 0.0143 | — |
| Motion | 0.2452 | 0.2452 | 0.1490 | — |
| Combined | 0.4789 | 0.4789 | 0.1644 | 13.49 |
| Combined with rates | 0.4811 | 0.4811 | 0.1662 | 13.66 |
| Rates and 50 g | 0.4978 | 0.4978 | 0.1405 | 14.54 |
| Rates and 100 g | 0.5358 | 0.5358 | 0.1741 | 15.94 |
| Rates, 50 g and 0.5 N pull | 0.5228 | 0.5235 | 0.1577 | 15.26 |
| Same with centre 5 mm aft | 0.5421 | 0.5432 | 0.2229 | 16.60 |
| Same with centre 5 mm forward | 0.5571 | 0.5618 | 0.2179 | 15.11 |

The point load is at $(-50,0,60)$ in camera coordinates. Balance errors
translate the whole rotating group's centre at fixed centroidal inertia
before adding the point. Pull acts in any direction at the camera
connector in addition to the drag budget. For 50 g and nominal balance,
the minimum remaining effort divided by the norm of the connector's
motor-space lever arm gives **0.043 N** additional pull at the 0.5 Nm
goal and **1.007 N** at the 16 N goal. These goals leave little margin
for harness uncertainty. Neither value sets a controller limit.

| Nominal speed case | R4 | R5 |
| --- | ---: | ---: |
| Yaw stack axial / radial, N | 18.38 / 16.25 | 16.73 / 14.76 |
| Overturning moment, Nm | 0.890 | 0.722 |
| Radial reaction per 6710, N | 78.55 | 74.47 |
| One Ø4 yaw pin, N | 21.06 | 23.75 |
| Projected bush pressure, MPa | 1.32 | 1.48 |
| Rod contribution to lower output radial / axial, N | 18.21 / 2.09 | 13.66 / 1.63 |
| Rod contribution to lower output bending, Nm | 0.134 | 0.106 |
| Upper M3 nominal bending, MPa | 74.7 | 56.1 |

These estimates use the [R4 support assumptions](../r4/engineering.md#supports-pins-and-fault-loads),
including one torque pin carrying the full effort. Confirm case loads,
internal bearing limits and coupling misalignment with the drive supplier.
Two [6710s][smb] at 22.8 mm spacing keep the overturning load off the
coupling in this model. Their radial ratings alone cannot establish
combined-load life, fit, oscillatory wear, preload or axial stiffness.

A single [THK RA5008][thk] has a 50 × 66 × 8 mm envelope, a split outer
ring and 80 g listed mass. This adds 12 g before clamping hardware.
The Ø68 housing would leave a 1 mm radial wall at the seat versus 3 mm
today. The motor still sets the stack height. Retain the pair pending
a clamped housing design, verified moment stiffness and a favourable
quote for the single ring.

## Motion, cable and heat

The independent time-domain calculation in [performance.py](performance.py)
uses 6,284 samples over a periodic $10\pi$ s cycle with the 50 g payload.
In degrees, $(\psi,p,r)=(50\sin(1.6t),12+24\sin(2t),12\sin(2.6t+0.4))$.
The effective base reaction in units of $g$ is
$(0.5\sin(2t),0.5\cos(2t),1+0.5\cos(4t))$. The simulation includes
signed drag and excludes additional tether pull. It differentiates
world centre velocities and body angular momentum by periodic central
differences. The Newton–Euler force and moment for each group are
projected through its Jacobians. Resolving both ends of each rod removes
the crank inertia contribution and includes transverse rod reactions.
The ideal balls transmit no prescribed clocking torque about the stud.

| Output | R4 peak / RMS, Nm | R5 peak / RMS, Nm | R5 equivalent seconds in 30 min |
| --- | ---: | ---: | ---: |
| Z | 0.146 / 0.121 | 0.127 / 0.120 | 40.54 |
| Lower left | 0.287 / 0.089 | 0.237 / 0.077 | 16.57 |
| Lower right | 0.324 / 0.132 | 0.291 / 0.121 | 41.25 |

Peak ball resultant falls from 8.78 to 7.52 N on this trajectory.
The worst unwired static hold gives 52.81 equivalent seconds on a
lower drive, down from 63.97. This copper loss proxy uses
$t_{\mathrm{eq}}=1800(T_{\mathrm{rms}}/0.8)^2$ s, assuming linear
current to output torque and constant resistance relative to the
[rated output][motor]. Actual temperature depends on losses in the
drive and gearbox, control current, air flow, camera heat and thermal
impedance. The calculation supplies no temperature limit or duty approval.

[harness.py](harness.py) starts at the proposed camera socket
$(-28.89,18.38,46.81)$ with a Ø16 × 35 mm plug. Each pose has a
constant-length cubic Bézier loop to a tentative guide at $(-100,0,0)$
on the torso datum. The plug points aft and the guide tangent points
forward. The final tangent length is 85% of the initial one.

| Free length | Minimum sampled bend radius |
| ---: | ---: |
| 260 mm | 7.14 mm |
| 300 mm | 15.48 mm |
| 340 mm | 21.36 mm |

At 1,092 poses the 340 mm option clears the nominal head and two rear
torso bounds using Ø7 mm capsules and a 1 mm mating exclusion at the
socket. Its centreline reaches $x=-226.6$ mm, $y=-118.6$ to $127.4$ mm.
It needs substantial rear space. A free cable can take a different
shape. Check the actual plug, bend and twist rating, slack, pull at
both ends, clothing, arms, full torso and the motor leads. The latter
are outside this route model. Weigh the moving fraction and measure
drag with the real support and strain relief.

## Clearances and tolerance study

[verify.py](verify.py) sweeps 1,890 configurations. The mesh checks
cover the 1,092 working poses plus samples including yaw ±65.8°,
pitch −16.9° and +41°, and roll ±16°. Intended interfaces are
excluded as listed in [fit.py](../r4/fit.py). The minimum post to
hood distance was 23.68 mm. The upright to rotating hardware gap
was 3.54 mm. Near the travel limits, sampled roll and yaw stop gaps
shrink to 0.080 and 0.090 mm. These checks cover discrete poses of
rigid parts. They cannot exclude between-sample contact.

A second sweep adds ±0.125 mm rod length errors and rotates the ends
about the rod. [stops.py](stops.py) extends this sweep to the last
clear angle at each calculated stop.

| Socket gap, mm | Upper to pin stack | Lower to pin stack | Upper to fixed obstacles | Lower to fixed obstacles |
| --- | ---: | ---: | ---: | ---: |
| Working, nominal clocking | 0.449 | 0.646 | 3.426 | 2.524 |
| Working, ±5° | 0.353 | 0.531 | 3.432 | 2.236 |
| Including stops, ±5° | 0.278 | 0.520 | 3.040 | 1.479 |
| Including stops, ±10° | 0.067 | 0.267 | 3.089 | 1.461 |

The spin rows sample the two signs at the stated angle. OpenCascade
reports 0.354 mm at the right upper spacer at $(p,r)=(40,-15)$
and 0.532 mm to the left lower M3×12 head at $(5,15)$, both at
−5° spin and −0.125 mm length error. **The 1 mm local gap goal fails.**
Changing only the bridge cannot clear this interface. Gauge the pin
stack on the actual KBRM-03 and check clocking retention. Increasing
the stand-off also increases pin bending. Recheck leverage, thread
engagement and contact stress before adopting any new spacer.

| Contact pair | Nominal first contact | Gap at commanded endpoint |
| --- | --- | ---: |
| Camera screw to yaw pillar assembly | ±65.94° | 3.842 mm |
| Pitch ring to post screw, up | −17.03° | 0.195 mm |
| Pitch ring to post screw, down | +41.14° | 0.111 mm |
| Roll tabs to pitch ring | ±16.10° | 0.883 mm |

[tolerances.py](tolerances.py) uses 50,000 virtual assemblies with
seed 5500. Independent uniform errors in mm are ±0.10 on motor and
lug coordinates, ±0.05 on crank radius and ±0.125 on each rod.
The coarse stop case uses ±0.10 on pin and tab positions and ±0.05
on cap radius and ring bottom. The tighter case changes only those
last two bounds to ±0.025 and ±0.0125. The same draws are reused.
The pitch limit is the first of the two screw contacts. The test
pairs each side with its adverse roll corner.

| Sampled event out of 50,000 | Coarse stops | Tighter stops |
| --- | ---: | ---: |
| Upward travel short of 15° | 15 | 0 |
| Downward travel short of 40° | 5,801 | 0 |
| Roll short of 15° | 0 | 0 |
| Toggle before combined down stop, 41 mm setback | 4,037 | 102 |
| Same, 40 mm setback | 373 | 0 |
| Same, **39 mm built** | 9 | 0 |

At 39 mm with tighter stops the lowest opposite-corner eye clearance
bound to the base plane was 1.13 mm. At 40 mm it was 0.74 mm. The
largest crank calibration shift at the commanded corner was 1.195°.
These results justify the 39 mm setback and measured selection of
stop stacks. They give no manufacturing yield or guaranteed tolerance.
Measure each cap profile, both stop angles, rod lengths and free play.
The sampling omits yaw stop variation, correlated datums, wear, socket
spin and elastic deformation.

## Faults and physical release

At neutral, 1° of isolated crank motion changes pitch by 0.411° and
roll by ±0.389°. Treat loss of feedback, a jam or a tracking fault on
either side as a paired fault. In the command box nominal leverage
reaches 51.51 N/Nm. A blocked drive at 0.5, 0.8 or the catalogue peak
3 Nm could put 25.8, 41.2 or 154.5 N into one rod. At the stops with
a short rod leverage reaches 82.45 N/Nm. Compare with the
[rod-end data](../../../components/README.md#head-bearings-and-rod-ends)
and the R3 20 N working criterion. A 3 Nm fault exceeds the 100 N
short-term radial value even inside commanded travel. At Z, a single
7 mm radius drive pin could see 429 N.

A frictionless release from rest at +5° pitch with roll and yaw held
reaches the down stop in 0.225 s at about 8.27 rad/s. The potential
energy loss is 0.102 J. Absorbing it in 0.5 mm would require about
204 N **mean** force. Peak impact load remains unknown. Starting at
the speed limits with 10 ms latency and the assumed decelerations
requires 12.68°, 5.84° and 3.98° of travel for Z, pitch and roll.
All exceed the nominal travel left beyond the commands.

**Keep the prototype unpowered.** The stops define geometry. Provide
an independent catch and qualified energy absorption. Verify paired
fault handling, a position-dependent force limit and braking profiles
that reduce speed before reaching the endpoints. Measure output
torque, crank loads, backlash and stopping distances under restraint.
Follow the [48 V review](../mechanics.md#48-v-supply) and the
[bench sequence](../README.md#bench-sequence). After protection and
clearance checks, instrument the proposed 30 minute hot hold and
1,000 slow mixed cycles with the camera running. Log both encoders,
currents, temperatures, bus voltage, tracking and cable pull. Inspect
fasteners, bearing play and socket marks before whole-body trials.

## Stiffness and loaded component modes

[structure.py](structure.py) imports the generated B-reps into Gmsh.
Each case uses quadratic tetrahedral displacement elements on linear
geometry, isotropic aluminium with $E=69$ GPa, $\nu=0.33$ and density
2,700 kg/m³. Maximum element sizes are 2.6 and 1.9 mm. Loads are
distributed over selected faces. Added modal masses use those faces,
with free deformation between the nodes. Static load cases compare
the parts under identical assumed loads. They are separate from the
motion solver and exclude impact and bolt preload.

| Part | Clamped | Applied loads in N and attached modal mass |
| --- | --- | --- |
| Bridge | Four M4 bores | Post holes (0, 12, −40), 1.30 kg and saddle holes (0, 0, −12), 0.40 kg |
| Left post | Foot | Bearing seat (5, 5, −40), 0.65 kg |
| Pitch ring | Y taps | X bearing seats (12, 0, −60), 1.20 kg |
| Housing | X taps | Upper and lower seats (80, 0, −19) and (−80, 0, 0), 0.52 kg each |
| Camera bar | Four rear M3 holes | M4 holes (0, 0, −18), 0.75 kg |
| Reaction plate | Four leg bores | Pin bores (0, 0, −32) |
| Left crank | Flange face | Tip bore (0, 2, −16) |

| Fine mesh | R4 displacement, µm | R5 displacement, µm | R5 stress P99.9 / peak, MPa | First mode R4 / R5, Hz |
| --- | ---: | ---: | ---: | ---: |
| Bridge | 32.75 | 50.51 | 11.37 / 19.76 | 155.28 / 139.32 |
| Left post | 93.55 | 99.05 | 5.07 / 8.32 | 50.19 / 48.69 |
| Pitch ring | 9.23 | 9.23 | 3.87 / 6.10 | 352.20 / 352.20 |
| Housing | 0.95 | 0.95 | 1.19 / 1.41 | 940.03 / 935.65 |
| Camera bar | 13.27 | 13.27 | 6.55 / 11.29 | 362.53 / 362.14 |
| Reaction plate | 6.40 | 9.45 | 9.95 / 12.89 | 5,621 / 1,666 |
| Left crank | 7.24 | 8.83 | 5.24 / 12.48 | 3,758 / 3,294 |

[Both meshes](structure.csv) include three modes per part and von
Mises stresses at integration points. The lighter bridge deflects
54% more and its first mode falls 10%. R5 maximum bridge deflection
changes from 50.20 to 50.51 µm on refinement, while the peak stress
rises from 16.64 to 19.76 MPa near local constraints. Use the stress
peaks as locations for further investigation. The loaded post has the
lowest first frequency in this component study. Contact, assembly
compliance, gearbox dynamics, fasteners, the plastic hood and fatigue
are outside this model. Measure assembled modes, image vibration and
dynamic clearance before further lightening.

## Walking sensitivity

The [RPO experiment](../gait.md) uses the same scene, policy, speeds
and timing for both revisions. [export.py](export.py) maps the calculated
CAD inertia tensors into the Y, X, Z joint tree and freezes the light
cranks and rods on the base in their neutral poses. [simulate.py](../simulate.py)
addresses neck joints by name. The model checks the locked and moving
initial mass, centre and ankle inertia against each other. Each standing
trial lasts 10 s. Each walking trial includes 2 s standing and 8 s at
a 0.30 m/s forward command. The scan starts after 2 s with 10°, 5°
and 3° yaw, pitch and roll requests.

| RPO load | Standing peak base tilt | Walking peak base tilt | Walking final X / Y, m | Walking peak neck yaw / pitch / roll |
| --- | ---: | ---: | ---: | ---: |
| Stock | 2.24° | 6.92° | 2.268 / −0.061 | — |
| R4 locked | 2.19° | 6.71° | 2.266 / −0.041 | — |
| R5 locked | 2.20° | 7.43° | 2.274 / −0.054 | — |
| R4 scanning | 2.10° | 6.90° | 2.269 / −0.056 | 9.99° / 7.21° / 8.51° |
| R5 scanning | 2.14° | 6.74° | 2.271 / −0.072 | 10.03° / 6.77° / 7.42° |

Whole-model centre height drops from 676.63 to 674.86 mm and ankle
$I_{yy}$ from 17.184 to 17.023 kg m². Peak roll still reaches 7.42°
on a 3° request. Peak base tilt increases with the head locked. These
short deterministic trials use ideal joint PD with bias compensation
and ±0.4 Nm clipping, without crank saturation, an actual harness or
head collisions. They establish neither balance margins nor readiness
to walk. Investigate tracking with the real coupled controller and
recorded torso acceleration before any supported walking trial.

[smb]: https://www.smbbearings.com/firebrick/ckeditor/plugins/upload/Uploads/Documents/bearingpdfs/6710-thin-section-bearing-50x62x6mm.pdf
[nmb]: https://product.minebeamitsumi.com/en/product/category/bearing/miniature_small/parts/L1260ZZ.html
[thk]: https://tech.thk.com/en/products/pdf/en_a18_022.pdf#page=12
[motor]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=7
