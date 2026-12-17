# Locomotion sensitivity to the head

The reference robot completed six short simulations. This supports
testing the existing 23-action policy with a restrained head first.
Whether it needs retuning or retraining remains open. The moving-head
run overshot its 3° roll request, reaching 7.08° during gait.

## Test

[simulate.py](simulate.py) loads the RPO model with the default ONNX
policy. The three variants share initial coordinates, foot placement,
policy history, timing, ground and gains. Each variant stands for 10 s
in one run. In a separate run it stands for 2 s and then receives a
0.30 m/s forward command for 8 s. The moving variant begins its scan
after 2 s in both runs. It ramps the sine amplitudes over one second
to 10° yaw, 5° pitch and 3° roll, with respective angular frequencies
of 2, 2.4 and 1.5 rad/s.

| Payload | Standing peak base tilt | Walking peak base tilt | Walking final base X | Final base Y |
| --- | ---: | ---: | ---: | ---: |
| RPO reference | 2.24° | 6.92° | 2.268 m | −0.061 m |
| Complete head locked level | 2.20° | 6.15° | 2.269 m | −0.049 m |
| Approximate moving head | 2.16° | 6.13° | 2.256 m | −0.070 m |

Peak tilt is the angle between the floating base vertical and world
vertical. The stop condition follows the policy profile's projected
gravity threshold of −0.5. None of the runs reached that threshold.
Peak absolute neck angles in the moving walking run were 10.19°, 6.15°
and 7.08°. The smaller base angle in one deterministic run does not
demonstrate a stability improvement.

| Initial model property | RPO | RPO with head |
| --- | ---: | ---: |
| Mass | 33.757 kg | 35.912 kg |
| Centre height | 647.93 mm | 677.44 mm |
| Centre X | −40.26 mm | −39.65 mm |
| Pitch inertia about the transverse line through the ankles | 14.682 kg m² | 17.278 kg m² |

The 29.51 mm rise in centre height and 17.68% increase in ankle-axis
inertia are for this RPO configuration. Treat the full CAD installation
as an additive payload. The RPO torso may already include some original
hardware. The change in electronics, harness mass, strap, power conversion
and any replaced cover have not been reconciled against a weighed Czesio.

## Model boundary

- [head-locked.urdf](head-locked.urdf) carries a full centre-of-mass
  tensor and a fixed joint to `torso_link`. Its CAD mount is 237.176 mm
  above the torso origin. The MJCF adapter carries over the CAD offset
  of 29.5 mm above the left shoulder. In RPO the resulting height is
  235.676 mm.
- [head-inertia.xml](head-inertia.xml) separates the fixed base, rotating
  platform, cross and face. It holds crank and rod inertias in neutral
  on the platform. The simulation verifies that the complete neutral
  mass, centre and ankle inertia match the locked case. The real
  linkage kinematics and torque envelope are checked separately in
  [loads.py](loads.py).
- MuJoCo advances at 1 ms. The body servo updates every 4 ms and the
  10-frame, 780-value policy every 20 ms. The neck uses ideal independent
  joint efforts, bias compensation and a ±0.4 Nm per-axis clip at the
  simulation step. This does not model CAN timing, crank saturation,
  backlash, image stabilisation, head collision geometry or the optional
  torsion spring. A real robot needs paired-drive fault handling.
- Before a supported walk, measure mass, tensor, drag, backlash and
  joint tracking. Replay measured base accelerations. Check foot slip,
  actuator limits, starts, turns, disturbances and stops with a supported
  robot. Assess tracking against repeatable reference trials before
  changing policy weights.

## Reproduce

From this directory, the example assumes sibling lab and inference
checkouts. Supply the actual paths if they live elsewhere. Use an isolated
environment with NumPy, PyYAML, MuJoCo 3.10.0 and ONNX Runtime 1.32.0.
The policy and robot meshes stay in their respective projects.

```sh
python simulate.py \
  --scene ../../../../humanoid-lab/robots/roboto_origin/source/mjcf/rpo.xml \
  --policy-dir ../../../../humanoid-inference/robots/rpo
```

| Input | Revision or SHA-256 |
| --- | --- |
| Lab | `f47a42a` |
| RPO XML | `36a5c5eccfba758ef76173d92817b04320b5308bcec37403640101bdc3e3e6f3` |
| Inference | `beeffb7` |
| Policy | `6983bc76d4b6dd2f9d773f7543fb26aec26abacde1da11157da8f50b951a7653` |
| Default profile | `7c045e861ff1384ee8fe9212f3164dd38b7581ecd195ef817b808e48acdeae83` |
