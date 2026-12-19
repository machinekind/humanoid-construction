# Czesio R4 | Fixed tilt drives and head-mounted yaw

Open [Czesio-Head-R4.FCStd](Czesio-Head-R4.FCStd) in FreeCAD 1.1.4.
This standalone digital prototype carries its own solids and motion equations.
Select **Joint angles (degrees)** and edit **Yaw Deg**, **Pitch Deg** and
**Roll Deg** in the Data panel. The expressions limit travel to ±60°,
−15° to +40° and ±15° respectively, even if a field accepts a larger value.
Set all three to zero for neutral. The document requires no macro for motion.

| Neutral | Exposed mechanism | Combined motion |
| --- | --- | --- |
| ![R4 with the camera installed](Head.png) | ![Fixed cases, cranks, rods and inverted yaw drive](Drives.png) | ![Yaw 30°, pitch 24°, roll −12°](Tilt.png) |
| The orange case turns with the camera. | Both teal cases stay on the bridge. The rail and camera are hidden. | Pitch and roll tilt the local yaw axis. |

**Decision.** Keep the three DM-J3507-2EC 48 V drives for a restrained
prototype. The calculated torque fits, with less moving mass and lower
estimated machining cost. R4 sacrifices some combined views and raises the
installed centre of mass. It needs a different gaze map, a tested harness,
positive travel stops and a catch before powered use. Use [R3](../README.md)
where the full R3 orientation range is essential.

- [Comparison with R3](comparison.csv) gives masses, inertias, speeds and peak efforts.
- [Gaze table](gaze.csv) pairs camera directions and motor loads, including inaccessible views.
- [Installed quantities, masses and order prices](cost-r4.csv) include pack rounding and fabrication hours.
- [Load and build notes](engineering.md) give the equations, interfaces and remaining tests.
- [R5 prototype](../r5/README.md) compares the lighter mechanism and both fabrication routes.

## Where the mass went

| Quantity before wiring | R3 | R4 | Change |
| --- | ---: | ---: | ---: |
| Complete head and neck | 2,156 g | 2,000 g | −156 g |
| All moving groups, including the cranks and rods | 1,770 g | 1,432 g | −338 g |
| Turning about Z | 1,770 g | 1,074 g | −696 g |
| Tilting about X, including the yaw assembly | 911 g | 1,272 g | +361 g |
| Tilting about Y, including the pitch member | 939 g | 1,353 g | +415 g |
| Neutral centre above the torso rails | 89.8 mm | 111.1 mm | +21.3 mm |

The axis rows overlap. R3 already kept both crank motors off the tilting
face. R4 fixes their cases to the torso, saving 39% of the mass turned by
Z. The tilt stage now carries the third motor, both yaw bearings and the
camera. Moving the optical payload over the pivot and changing the crank
leverage cut the peak effort per crank despite the heavier tilt stage.
The neutral yaw inertia falls 54%, while pitch and roll inertia rise 56%
and 43%. Recheck walking and balance with the higher centre of mass.

The model sums to 2,000.24 g. There is no margin for a 2 kg wired target.
The 674 g OAK and three 150 g drives account for 1,124 g. The R3 cylinder
and box assumptions, material densities and half-rotating bearing convention
are retained. Each new bearing has a provisional mass of 34 g. The 141
modelled items count as 134 installed parts after grouping the three
flanges with their drives and the four balls with their sockets.

## Motor demand

The two lower drives operate together. Common crank motion primarily nods
the head about Y. Differential motion rolls it about X. Each value below
is the maximum absolute **gearhead output torque** over the indicated case.
The left and right maxima generally occur at different poses.

| Nm | R3 left | R3 right | R3 Z | R4 left | R4 right | R4 Z |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gravity hold | 0.2415 | 0.2415 | 0 | 0.1508 | 0.1508 | 0.0033 |
| Hold, angular acceleration and drag | 0.3591 | 0.3591 | 0.1750 | 0.2601 | 0.2601 | 0.1412 |
| Above plus 0.5 g up and 0.5 g horizontally | 0.6060 | 0.6060 | 0.2709 | 0.5326 | 0.5326 | 0.1446 |
| Additional R4 speed-dependent screen | — | — | — | 0.5394 | 0.5394 | 0.1474 |

The last row reaches 67.4% of the [0.8 Nm rating][motor] on the lower pair
and 18.4% on Z. Calculated crank speed rises from 23.57 to 39.85 rpm,
well below the 150 rpm rated speed. Yaw needs 15 rpm. Coupling drag,
holding temperature, rotor inertia and current limits still need measurement.
The estimated rod load rises from 16.25 N to 17.99 N in the matched
combined case. Including speed raises R4 to 18.21 N against the R3
20 N working criterion. [Adding 50 g behind the camera](engineering.md#speed-and-mass-sensitivity)
raises this to 19.72 N. A full 3 Nm fault could produce about 168 N on
a rod. The torque margin does not protect the linkage.

## Camera coverage

Both revisions accept the same individual joint ranges. R4 reaches
**692 of 1,092** sampled R3 orientations with the same optical roll.
For 156 distinct R3 gaze directions at zero optical roll, R4 can match
124 with a level image and another 28 with a banked image. The four
missing directions are 40° down at ±50° and ±60° azimuth. Counts describe
only this grid. Continuous workspace coverage may differ.

For example, to look 30° left and 25° down with a level image, set R4
to 27.62° yaw, 21.99° pitch and −12.20° roll. Looking 60° left and 30°
down requires about 17.86° of image roll at the best sampled pose.
In [gaze.csv](gaze.csv), positive azimuth looks left. Positive depression
looks down. Blank cells mark missing solutions. Each row compares the
same ray direction. The camera centres and the directions of joint
acceleration can differ. Use the table for inspection only.

## One-head estimate

The [R3 order](../cost-r3.csv) from [PR #20](https://github.com/machinekind/humanoid-construction/pull/20) totals
PLN 17,947.35 gross and 29.45 shop hours. [R4 pricing](order.py) uses the
same [rates and gross pack prices](../cost.md), including PLN 5,024.99 for
the OAK 4 D Wide and PLN 1,611.29 for the three drives. Prices below
are one-off estimates, subject to supplier and shop confirmation.

| Gross PLN unless indicated | R3 | R4 | Saving |
| --- | ---: | ---: | ---: |
| Machining hours | 29.45 | 22.60 | 6.85 |
| Shop time alone, before line rounding | 7,606.94 | 5,837.58 | 1,769.36 |
| Finished metal including shop time, stock and anodising | 8,620.47 | 6,745.35 | 1,875.12 |
| Other parts including motors and camera | 9,326.88 | 8,420.85 | 906.03 |
| **Parts total** | **17,947.35** | **15,166.20** | **2,781.15** |
| With the same PLN 650 delivery and import allowance | 18,597.35 | 15,816.20 | 2,781.15 |

The number of metal **designs** falls from 18 to 13. The number of
metal pieces rises from 25 to 26, including eight identical sleeves.
One bridge replaces the rotating deck and its foundation. Two thin
bearings, one housing, a hollow journal and a flat keeper replace the
THK ring and separate clamps. The lower reaction plate also carries
the two link pins. The estimate retains the full R3 jaw print allowance.

| R4 shop batch | Pieces | Hours | Basis for requesting a quote |
| --- | ---: | ---: | --- |
| R3 saddles, cranks, socket spacers and hub | 9 | 5.70 | Carry forward the four original batch allowances |
| Bridge | 1 | 2.35 | Two-sided 6 mm profile, windows, keyed seats, recesses |
| Posts | 2 | 1.80 | Matched profiles, edge taps and stepped bearing seats |
| Pitch ring | 1 | 2.10 | 15 mm profile, two opposed bore setups |
| Housing | 1 | 3.60 | Machine the two seats coaxially, finish four feet and two tapped ears |
| Journal and keeper | 2 | 2.15 | Turn and drill the cup, cut and deburr a 1 mm keeper |
| Reaction plate | 1 | 1.65 | 6 mm outline, two bush seats, edge taps |
| Camera bar | 1 | 2.00 | Flat 5 mm blank, four spotfaces and the R3 camera and shell interfaces |
| Pivot sleeves | 8 | 1.25 | One bar setup, part off, face and gauge as a batch |

Low/base/high matched parts totals are PLN 14,255.26 / 17,947.35 /
26,957.13 for R3 and PLN 12,118.65 / 15,166.20 / 22,697.29 for R4.
New unit allowances are PLN 75 / 150 / 300 per 6710, PLN 15 / 25 / 45
per shoulder screw and PLN 2 / 4 / 8 per standoff. At PLN 258.30 gross
per additional shop hour, 7.26 extra hours consume the metal saving and
10.77 consume the total saving, with other prices fixed.

R3 includes stops. The R4 estimate excludes replacement stops and the
safety catch. As a sensitivity, reserving the R3 stop hardware and pads
(PLN 257.28) plus two further shop hours leaves PLN 2,007.27 of saving.
This reserve is illustrative. Quote the housing, protection and assembly
before procurement. Both estimates exclude wiring, controllers, bench
equipment, design, labour for assembly and testing.

## Reproduction

From this directory use Python matching FreeCAD's ABI, NumPy and
python-fcl as in the [R3 setup](../README.md#reproduce-the-checks).

```sh
export PYTHONPATH=/usr/lib/freecad/lib
python motion.py
python assembly.py
python effort.py
python order.py
python fit.py
```

The tests read R3 source geometry from the repository. Fetch the Git LFS
models before rebuilding. To regenerate after a geometry change, move
the previous FCStd aside, run [build.FCMacro](build.FCMacro) in a fresh
FreeCAD GUI session with NumPy, then run `python effort.py --write` and
`python order.py --write`. Review the tables, views and measured
clearances. All tools operate offline and issue no motor commands.

[motor]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=7
