# Fixed head · print and load checks

The [assembly guide](README.md) covers the six parts, fit gauge and hardware.
This assessment is for a stationary, upright bench mockup at room temperature.
Only software checks have been performed.

## Printability

PrusaSlicer 2.9.6 sliced the two 3MF layouts, all six individual STLs and
the optional gauge with the [specified PETG settings](README.md#prusaslicer).
The profiles used a 0.20 mm first layer, 0.20 mm subsequent layers, Arachne,
0.20 mm elephant foot compensation and no brim, raft or supports. There
were no support extrusions in the output.

For the two layouts, plane cuts at mid-layer height were compared with
the preceding slice. Every connected region above the first layer
overlapped the preceding layer. Intersecting the perimeter and bridge
extrusion centre lines with the area outside that preceding cross-section
gave the following longest connected spans. This checks exterior geometry,
not bridging over sparse infill or the quality of the deposited strands.

| Layout | Layers | Longest span | Location |
| --- | ---: | ---: | --- |
| 01-Mount | 635 | 4.48 mm | Rear M3 pocket on the carrier, layer 12 |
| 02-Shell | 185 | 1.91 mm | Side nut pocket on the inverted crown |
| Optional gauge | 80 | 4.48 mm | M3 pocket, layer 12 |

The short steps above the bed-facing nuts turn a hexagon into a slot,
then a square, then the round through hole. Keep the 0.20 mm layer height
for these steps. The side bores have a 45° roof. The pedestal window tops
have 1.6 mm flats. No part requires a closed internal support. PETG can sag
on bridges, so inspect the [gauge](Fit-Gauge.stl) for droop before committing
to the carrier. See [Prusa's modelling guide][printing] and [PETG guidance][petg].

The narrowest visible web on either cheek is now 3.08 mm. The camera posts
are 7.6 mm across the main shank, locally relieved for the connectors, and
taper to 4.5 mm for the last 2 mm. The flat beside the jack leaves a local
0.75 mm land next to the M2 bore. The sliced flat has two extrusion tracks.
Each pad has at least 6.7 mm² of contact with the modelled PCB. The through
bolts carry the clamp load. Do not pry against a post or thread the plastic.

[verify.py](verify.py) also checks the manifold print meshes, plate spacing,
screw lengths, washer and nut seating, nut rotation stops, driver approach,
board and optical clearance, USB path and installation on the chest.

### Bambu Lab A1

Bambu Studio 2.9.2.65 reopened the [A1 project](print/Czesio-A1.3mf)
with its [saved PETG settings](README.md#bambu-lab-a1). The six parts and
the gauge match their STL meshes after translation. The bounding rectangles
leave gaps of at least 9 mm on Mount and 8.3 mm on Shell. Each part clears
the bed edges by at least 12 mm and avoids the rear right detection zone.

The profile keeps 0.075 mm elephant foot compensation and zero XY contour
and hole compensation. **Detect floating vertical shells** is off because
the slicer reported clipping errors on Mount with that option enabled.
Overhang speed control remains active. All three jobs sliced without
support paths. The time estimates assume time-lapse is off.

Repeating the exterior span check on the A1 toolpaths, including arcs,
gave 4.49 mm on Mount (635 layers), 1.90 mm on Shell (185 layers) and
4.49 mm on the gauge (80 layers). The gauge reproduces the longest
M3 pocket bridge on layer 12. Two wall tracks cross the 0.75 mm land
beside the lower USB-side M2 bore on each of the nine layers of the flat.
Check the printed gauge for sag and binding before using the same spool
and profile for the carrier.

## Static screening

[static_check.py](static_check.py) meshes the BREP of each part in
[Fixed-Head.FCStd](Fixed-Head.FCStd) with linear tetrahedra. It fixes
small seating patches at the mounting holes and applies forces to separate
patches in proportion to triangle area. Dimensions use the assembled axes
from the [geometry notes](README.md#geometry-and-checks).

The 10 N vertical load is a design check for up to 0.5 kg carried above
the foot at approximately twice normal gravity. **Weigh the assembled
payload** including the camera, screws and supported cable. The 5 N
horizontal force is an assumed handling load. These are separate component
tests. Each case is applied independently and includes the stated forces
in place of separate self-weight. No force should be applied to a lens
or a live camera for testing.

| Part | Fixed at | Test case |
| --- | --- | --- |
| Pedestal | Four rail seats | 10 N down plus 5 N forward, back or left at the stereo midpoint on the PCB back. Resolve force and moment onto the four neck seats. |
| Carrier | Neck seats | Apply 10 N down plus 5 N forward or left across the four post ends. Separately transfer 10 N down and 5 N backward at X −8, Z 190 through the side lugs. |
| Visor | Ends of four spacers | 5 N inward below the centre lens across a patch of radius 8 mm. |
| Crown | Four side seats | 5 N downward on a central patch of radius 15 mm. |
| Each cheek | Two front seats | 2.5 N down across the crown seats plus 2 N inward on the cable pad, without credit for bracing by the crown. |

The table shows the largest value in each column across the cases per
part, using a 2.1 mm maximum element size. Layer tension is the positive
normal stress perpendicular to the actual print layers. It is not the
same direction for every part.

| Part | Tetrahedra | Peak travel (mm) | Peak von Mises (MPa) | Peak layer tension (MPa) |
| --- | ---: | ---: | ---: | ---: |
| Pedestal | 102,690 | 0.656 | 2.992 | 2.088 |
| Carrier | 194,082 | 1.150 | 3.792 | 2.176 |
| Visor | 36,601 | 0.211 | 0.753 | 0.411 |
| Crown | 84,174 | 0.118 | 0.523 | 0.361 |
| Left cheek | 67,525 | 1.394 | 2.501 | 1.451 |
| Right cheek | 76,291 | 0.236 | 0.731 | 0.406 |

The carrier reaches 0.20 mm displacement in the forward board case.
Its larger value above is from the separate shell load. The left cheek
has the longest unbraced run to a cable tie. Avoid pulling the cable tight
or carrying the robot by the mockup.

A second run at 3.2 mm gave overall maxima of 1.193 mm, 4.009 MPa von
Mises and 1.991 MPa across layers. The two meshes show sensitivity to
discretisation, particularly near the idealised clamps. The results are
for comparing geometry and locating weak areas.

**Limits.** The solid model uses a uniform modulus of 750 MPa and Poisson
ratio of 0.35. The modulus is an assumed half of the 1.5 GPa horizontal
value on the [Prusament PETG sheet][tds] to allow for a less stiff print.
The sheet reports 18 ± 4 MPa interlayer adhesion on its specimens. Neither
this figure nor the stiffness reduction establishes an allowable stress
for the actual printer. The peak layer tension is well below the coupon
value, but the model does not resolve infill, layer defects, bolt preload,
board flex, fit, creep, vibration or impact. No safe working load follows
from this calculation.

Before installing electronics, try the assembly on a supported fixture
with a dummy mass matching the actual payload. Look for rocking, cracks,
whitened plastic, poor nut seating and permanent tilt after unloading.
Recheck the foot, post tips, USB cutout and left tie pad after a warm
operating cycle. Stop if the mounting shifts or the image drifts. Dynamic
robot use needs separate validation.

## Repeat the load check

Run in this directory using a separate Python environment. The solver
reads the six saved solids without a FreeCAD installation. The tested
versions were Python 3.13, Gmsh 5.0.0, scikit-fem 12.0.2, NumPy 2.5.5,
SciPy 1.18.1 and PyAMG 5.4.1.

```sh
python -m pip install gmsh scikit-fem numpy scipy pyamg
OPENBLAS_NUM_THREADS=1 python static_check.py
OPENBLAS_NUM_THREADS=1 python static_check.py --size 3.2
```

[printing]: https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135
[petg]: https://prusament.com/materials/prusament-petg/
[tds]: https://prusament.com/wp-content/uploads/2022/10/PETG_Prusament_TDS_2021_10_EN.pdf
