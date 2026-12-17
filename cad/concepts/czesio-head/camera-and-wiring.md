# Eyes, cooling and cable routing

## Camera mount

Use [Luxonis OAK 4 D Wide, SKU OAK-4-D-W][oak]. The two OV9282 sensors
are the eyes, 75 mm apart. Leave the centre IMX586 and status LED visible.
The front of the camera is the face window. Keep extra glazing, deep
individual eye holes and a projecting brow out of this build. The outer
sensors need particularly wide side views.

| Feature | Value |
| --- | --- |
| Housing | 144.8 wide × 42.5 high × 67.3 deep |
| Wide stereo | 127° horizontal × 79.5° vertical, 149° diagonal |
| Wide RGB | 95° horizontal × 72° vertical, 120° diagonal |
| Rigid mount | Two bottom M4 holes at 75 mm centres |
| Camera data and power | Four-pair Ethernet, 2.5GBASE-T capable, 802.3at Class 4, up to 25 W |

These are the Wide specifications in the [sensor table][oak] and
[hardware guide][hardware]. The shared marketing drawing illustrates
the narrower lenses.

The frame below is relative to the neck pivot in the level head. The
dimensions come from the [Luxonis enclosure STEP][step], file
`260430_OAK4-D-ALL_CCMS_ENCLOSURE.step`. The portable model uses the
mounting interface and representative lenses. For the original housing
use [the local detail assembly](README.md#working-geometry-and-local-detail).

| Feature | X | Y | Z |
| --- | ---: | ---: | ---: |
| Front lip at lens height | 64.00 | 0 | 44.00 |
| Bottom mounting pair | 16.05 | ±37.50 | 22.75 |
| Rear mounting pair | −3.34 | ±37.50 | 55.50 |
| M12 socket end | −2.84 | 18.38 | 36.66 |

The STEP transformation is $(X,Y,Z)=(33.10+Z_s,X_s,44+Y_s)$. The lower
M4 axes are 47.95 behind the lip. The 5 mm thick, 20 mm deep rail is
part of the [yoke](../../parts/head/Neck-Yoke.FCStd). Two M4×8 screws
through Ø4.4 clearance holes enter the factory bottom taps by a nominal
3 mm. Verify usable thread depth, installed screw length and contact
at both pads before tightening. Fit the M12 plug with the crown removed.

At neutral the eye line is about 1.229 m above the floor. At 40° down and
zero roll, the nominal centre ray meets a flat floor about 1.48 m forward
of the yaw axis. The bottom stereo ray reaches about 0.29 m forward, using
half the vertical field angle. This is a geometric estimate using the lip as
the pupil. Lens distortion, stereo rectification, the torso and raised arms
can cut that field. Compare all four corners of all three raw images and the
rectified stereo overlap, shell off and on. Test the hands at working range.
Luxonis lists fixed focus from 85 cm for Wide RGB and 19.6 cm for the
Wide stereo sensors. An in-focus hand and valid depth are separate tests.

Vent from the throat and open back across the rear fins to the crown slots.
Keep cooling passages clear of foam and cable ties. Luxonis gives a
[full-system ambient range up to 50 °C][thermal]. Log air near the inlet,
camera temperature, delivered frame rate and throttling at maximum intended
workload. Repeat with warm drives and the shell fitted. Add ducting or
active cooling if the temperature does not settle within the equipment
limits. Reweigh the moving assembly after any change.

## Connection to the torso

Connect the onboard computer to **Data In** and the OAK to **PoE Out**
on an active [PoE+ injector][startup] in the torso. Specify 2.5GBASE-T
end to end for full link speed. The neutral model shows a rear service
loop and a fixed 60 mm radius bend through the bridge slot. The 6.4 mm
jacket clears the bridge by 2.60 mm. Hide **Head wiring** before
moving the head. Validate bend radius, strain relief and clearance on
the actual harness throughout the motion. The [48 V motor branch](mechanics.md#48-v-supply) is separate from PoE+.

![Neutral Ethernet lead and rear access](views/Harness.png)

[oak]: https://shop.luxonis.com/products/oak-4-d?variant=46428694479071
[hardware]: https://docs.luxonis.com/hardware/products/oak-4-d
[step]: https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK4-D/260430_OAK4-D-ALL_CCMS_ENCLOSURE.step
[thermal]: https://docs.luxonis.com/hardware/platform/environmental-specifications/operating-temperature
[startup]: https://docs.luxonis.com/hardware/platform/deploy/oak4-deployment-guide/oak4-getting-started
