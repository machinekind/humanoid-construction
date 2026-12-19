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
| Front lip at housing centre | 54.00 | 0 | 44.00 |
| Glass mask, stereo apertures | 52.72 | ±37.50 | 44.27 |
| Glass mask, RGB aperture | 52.72 | 0 | 44.27 |
| Bottom mounting pair | 6.05 | ±37.50 | 22.75 |
| Rear mounting pair | −13.34 | ±37.50 | 55.50 |
| M12 socket end | −12.84 | 18.38 | 36.66 |

The STEP transformation is $(X,Y,Z)=(23.10+Z_s,X_s,44+Y_s)$. The lower
M4 axes are 47.95 behind the lip. The 5 mm thick, 20 mm deep
[rail](../../parts/head/Neck-Rail.FCStd) bolts to the roll carrier. Two M4×8 screws
through Ø4.4 clearance holes enter the factory bottom taps by a nominal
3 mm. Verify usable thread depth, installed screw length and contact
at both pads before tightening. Fit the M12 plug with the crown removed.

The unused rear pair would constrain a second mounting plane. Add a
slotted support only if vibration testing justifies it. The glass mask
is 3.72 mm ahead of the leading edge of the shell and the outer glass
surface is 4.25 mm ahead. These offsets are fixed throughout head
motion. The supplier STEP defines the apertures but does not establish
the true entrance pupils.

At neutral the eye line is about 1.219 m above the floor. At 40° down and
zero roll, the nominal centre ray meets a flat floor about 1.48 m forward
of the yaw axis. The bottom stereo ray reaches about 0.29 m forward, using
half the vertical field angle. This is a geometric estimate using the lip as
the pupil. Lens distortion, stereo rectification, the torso and raised arms
can cut that field. Compare all four corners of all three raw images and the
rectified stereo overlap, shell off and on. At 40° down the bottom RGB ray reaches about 0.37 m ahead.
The nominal stereo field misses the floor directly underneath the head.
A target 0.40 m forward, 0.20 m to either side and 0.80 m above the
floor is geometrically inside both fields at 40° down. Record actual
hand and foot targets to check arm occlusion and usable depth.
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
end to end for full link speed. In [Head.FCStd](../../assemblies/Head.FCStd) the
6.4 mm Ethernet lead runs from the M12 strain relief around the right
edge of the deck and down behind the bridge. In neutral the jacket clears
the deck by 5.17 mm and the right motor saddle by 8.57 mm. The modelled
segment has a 259 mm centreline and a minimum bend radius of about 45 mm.
The segment ends inside the torso, before the injector.

Hide **Head wiring** before moving the head. Validate bend radius, strain relief and clearance on
the actual harness throughout the motion. The [48 V motor branch](mechanics.md#48-v-supply) is separate from PoE+.

The rear view shows connector access before the loop was moved outward.
Use the assembly above for the current route.

![Rear access to the camera connector](views/Harness.png)

[oak]: https://shop.luxonis.com/products/oak-4-d?variant=46428694479071
[hardware]: https://docs.luxonis.com/hardware/products/oak-4-d
[step]: https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK4-D/260430_OAK4-D-ALL_CCMS_ENCLOSURE.step
[thermal]: https://docs.luxonis.com/hardware/platform/environmental-specifications/operating-temperature
[startup]: https://docs.luxonis.com/hardware/platform/deploy/oak4-deployment-guide/oak4-getting-started
