# Workshop equipment

The [Meec workshop crane](crane/Meec-013933.scasm) has four reach settings.
In **Config Table**, **Position 1** gives the shortest reach and **Position 4**
the longest. The `elevation` parameter sets the boom angle above horizontal.
The hydraulic cylinder follows the boom and the hook stays vertical.

The [suspension scene](../../lab/) shows the attachment points on Czesio.
The crane models the lifting geometry only. Use the manufacturer's
[manual](https://assets.cdn.jula.com/v2/162392?lastmodified=20250819122351)
for load limits.

## Calibration fixtures

| Joint | Fixture | Adjustable features |
| --- | --- | --- |
| Shoulder | [Gauge](fixtures/Cal-Shoulder-1.scprt) · [Mount](fixtures/Cal-Shoulder-2.scprt) | Gauge thickness, hole spacing and counterbores |
| Elbow | [Elbow](fixtures/Cal-Elbow.scprt) | Mounting rectangle, bore and screw seats |
| Waist | [Waist](fixtures/Cal-Waist.scprt) | Inner span and bore diameter |
| Thigh | [Locating block](fixtures/Cal-Thigh-Block.scprt) | Block outline, locating boss, bore and screw seat |
| Thigh | [Rear](fixtures/Cal-Thigh-Rear.scprt) · [Compact](fixtures/Cal-Thigh-Compact.scprt) · [10 mm](fixtures/Cal-Thigh-10mm.scprt) | Depth of both stops below the bridge |
| Knee | [Knee](fixtures/Cal-Knee.scprt) | Rim height above the step |
| Ankle | [Ankle](fixtures/Cal-Ankle.scprt) | Bore diameter |
| Foot | [Foot](fixtures/Cal-Foot.scprt) | Thickness of the support plate |
