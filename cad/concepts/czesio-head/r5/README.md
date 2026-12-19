# Czesio R5 | Lower camera and lighter parallel tilt mechanism

Open [Czesio-Head-R5.FCStd](Czesio-Head-R5.FCStd) in FreeCAD 1.1.4.
Select **Joint angles (degrees)** and edit **Yaw Deg** (±60°),
**Pitch Deg** (−15° to +40°) and **Roll Deg** (±15°) in the Data panel.
Set all three to zero for neutral. The document includes the solids,
inverse kinematics and travel clamps. It moves without external macros.

Open [Czesio with R5](Czesio-with-R5.FCStd) to inspect the head on the
standing robot. The [installed views](installed/README.md) include full
height, front, side, rear and turned views and matched R3, R4 and R5 portraits.

| Neutral | Drive side | Combined motion |
| --- | --- | --- |
| ![R5 with the ventilated hood](Head.png) | ![Base motors and linkages with the optics hidden](Drives.png) | ![R5 yaw 30°, pitch 24°, roll −12°](Tilt.png) |
| The orange motor case turns with the OAK. | The two teal cases stay on the bridge. Both drive X and Y. | The local Z axis tilts with the head. |

**Decision.** Keep the three DM-J3507-2EC 48 V drives and the OAK 4 D
Wide for a restrained prototype. R5 meets the unwired mass and base
parts targets. The calculated drive loads fit the [catalogue rating][motor].
The 1 mm socket gap, finished metal and shop time goals remain open.
The narrowest joints, loss of power and blocked crank loads prevent
release for powered use. Read the [release checks](engineering.md#faults-and-physical-release)
before ordering hardware.

- [Design, assembly, load cases and test limits](engineering.md)
- [Measured CAD quantities and estimated prices](cost-r5.csv) and [cost assumptions](cost.md)
- [STEP parts and quantities for quotation](R5-quotation.zip)
- [Matched R4 and R5 results](comparison.csv), [candidate ranking](candidates.csv)
  and [finite-element results](structure.csv)

## Comparison

| Before wiring | [R3](../README.md) | [R4](../r4/README.md) | R5 |
| --- | ---: | ---: | ---: |
| Complete head and neck, g | 2,156 | 2,000 | **1,881** |
| All moving groups, g | 1,770 | 1,432 | 1,336 |
| Yaw payload, g | 1,770 | 1,074 | 991 |
| Roll payload, g | 911 | 1,272 | 1,175 |
| Pitch payload, g | 939 | 1,353 | 1,256 |
| Centre above rails, mm | 89.8 | 111.1 | 108.3 |
| Peak crank speed, rpm | 23.57 | 39.85 | 36.04 |
| Combined load at zero speed, higher crank / Z, Nm | 0.606 / 0.271 | 0.533 / 0.145 | 0.479 / 0.164 |
| Same case, higher rod estimate, N | 16.25 | 17.99 | 13.49 |
| Installed pieces | 157 | 134 | 129 |
| Estimated machining hours | 29.45 | 22.60 | 18.45 |
| Finished metal, gross PLN | 8,620.47 | 6,745.35 | 5,933.91 |
| Parts, gross PLN | 17,947.35 | 15,166.20 | **13,799.16** |

Axis payloads overlap. R5 removes 119 g overall and 97 g of moving mass
from R4. It still puts more mass on X and Y than R3 because the tilt
assembly carries the yaw motor. A 40 mm crank, new link anchors and
a camera mounted 6 mm lower reduce the required tilt effort. A vented
PA12 hood replaces four printed parts. The profiled bridge loses 25 g
and deflects 54% more in the [component test](engineering.md#stiffness-and-loaded-component-modes).
The 136 CAD items include three flanges and four balls counted with their
parent purchases. The 129 installed pieces include 67 screws.

R5 retains the R4 orientation map. The angle columns in the [gaze table](../r4/gaze.csv)
apply to R5. The effort columns belong to R4. The same 692 of 1,092
sampled R3 attitudes can be matched, with a different optical centre.

## What controls the decision

| Including speed and base acceleration | R4 | R5 | R5 design goal |
| --- | ---: | ---: | ---: |
| Nominal higher crank, Nm | 0.539 | 0.481 | ≤0.50 |
| Nominal Z, Nm | 0.147 | 0.166 | Within motor rating |
| Nominal higher rod, N | 18.21 | 13.66 | ≤16 |
| Higher crank with 50 g aft, Nm | 0.575 | 0.498 | ≤0.50 |
| Higher rod with 50 g aft, N | 19.72 | 14.54 | ≤16 |
| Higher crank with 50 g and extra 0.5 N pull, Nm | 0.602 | 0.523 | ≤0.50 |
| Same case, higher rod, N | 20.57 | 15.26 | ≤16 |
| Upper / lower local gaps at ±5° spin, mm | 0.366 / 0.547 | 0.353 / 0.531 | ≥1 |

- **Drive and cable.** The 0.5 Nm design target leaves room for only
  0.043 N extra pull at the nominal balance with 50 g added. The
  [proposed loop](engineering.md#motion-cable-and-heat) needs 340 mm
  of free cable. Verify space, drag and cooling on actual hardware.
- **Travel and faults.** Three mechanical stops limit travel. At ±10°
  rod spin near the stops the smallest sampled gap is 0.067 mm.
  [Tolerance sampling](engineering.md#clearances-and-tolerance-study)
  shows the need to measure and select the stop stacks. Provide a
  separate catch, braking margin and paired fault protection.
- **Walking.** The [walking simulation](engineering.md#walking-sensitivity)
  reaches 7.42° neck roll on a 3° command. The locked-head case raises
  peak base tilt. Retest tracking before walking with the new mass.
- **Cost.** The estimate allows 200.84 PLN under the 14,000 parts target,
  excluding delivery and the catch. Applying the same laser and sleeve
  process to R4 reduces the R5 saving to 461.42 PLN. With matched
  processes R5 metal costs 94.18 PLN more. Quote the nominal STEP solids
  before using any saving in a procurement decision.

## Reproduction

Run from this directory after materialising the repository CAD objects
in Git LFS. Use Python matching FreeCAD's ABI. The CAD checks used
FreeCAD 1.1.4, Python 3.14, NumPy 2.5.5 and python-fcl 0.7.0.11.
The scripts operate offline and issue no hardware commands.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python geometry.py
python document.py
python search.py
python verify.py
python tolerances.py
python stops.py
python harness.py
python performance.py
python pricing.py
python export.py /tmp/r5-runs
python exchange.py /tmp/r5-quote.zip
```

The archive command creates a new file. To regenerate the assembly,
move the previous FCStd aside and run [build.FCMacro](build.FCMacro)
in a fresh FreeCAD GUI session with NumPy. After geometry changes,
use `--write` with `search.py`, `performance.py` and `pricing.py` to
regenerate the tables. Review the new poses, views and clearances.

For the remaining checks use a separate solver environment. The runs
used Python 3.13, NumPy 2.5.5, SciPy 1.18.1, Gmsh 5.0.0, scikit-fem
12.0.2, CVXOPT 1.3.3, MuJoCo 3.10.0, ONNX Runtime 1.32.0 and PyYAML
6.0.5. Point `LAB` and `INFERENCE` at the [RPO inputs](../gait.md#reproduce).

```sh
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python structure.py /tmp/r5-runs --out /tmp/structure.csv
for revision in r4 r5
do
  python ../simulate.py --head-dir "/tmp/r5-runs/$revision" \
    --scene "$LAB/robots/roboto_origin/source/mjcf/rpo.xml" \
    --policy-dir "$INFERENCE/robots/rpo"
done
```

[motor]: https://www.worldrobotconference.com/profile/robot/download/2025/06/30/%E8%BE%BE%E5%A6%99%E7%A7%91%E6%8A%80DAMIAO%20-%202025%E5%B9%B4%E4%BA%A7%E5%93%81%E9%80%89%E5%9E%8B%E6%89%8B%E5%86%8C_20250630192546A441.pdf#page=7
