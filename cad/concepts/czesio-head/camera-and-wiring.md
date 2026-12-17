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
`260430_OAK4-D-ALL_CCMS_ENCLOSURE.step`. The concept rebuilds the envelope
and interface features. The optical details and fin count are illustrative.

| Feature | X | Y | Z |
| --- | ---: | ---: | ---: |
| Front lip at lens height | 78.00 | 0 | 49.00 |
| Bottom mounting pair | 30.05 | ±37.50 | 27.75 |
| Rear mounting pair | 10.66 | ±37.50 | 60.50 |
| M12 socket end | 11.16 | 18.38 | 41.66 |
| Moving strain relief exit | −46.00 | 18.38 | 41.66 |

The STEP transformation is $(X,Y,Z)=(47.10+Z_s,X_s,49+Y_s)$. The lower
M4 axes are 47.95 behind the lip. The 4.75 mm thick, 14 mm deep rail
avoids a full-width floor under the heat sink. Check the real bearing pads
and use two small stand-offs if needed. The bottom pilot geometry is
shallow. Measure usable thread depth with the actual camera, account for
the washer and never bottom a screw in the enclosure. Fit the M12 plug
with the crown removed. Check clearance to the capped M8, reset button,
USB-C and the nut tool before installing the cable stay.

At neutral the eye line is about 1.234 m above the floor. At 40° down and
zero roll, the nominal centre ray meets a flat floor about 1.49 m forward
of the yaw axis. The bottom stereo ray reaches about 0.30 m forward, using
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

## Electrical interfaces

```mermaid
flowchart LR
    subgraph Torso
        PC["Onboard computer · Ethernet"] <-->|Data| INJ["Active PoE+ injector · 30 W"]
        DC["Protected DC supply"] -->|Matched input| INJ
        DC --> REG["Protected 24 V drive supply"]
        REG --> Y["Yaw drive"]
        CTRL["CAN controller"] <--> Y
    end
    subgraph Head
        CAM["OAK 4 D Wide"]
    end
    subgraph Turret
        L["Left crank"]
        R["Right crank"]
    end
    INJ <-->|"Data + power · RJ45 to M12 X"| CAM
    Y <-->|"CAN via centre bore"| L
    L <-->|CAN| R
    REG -->|24 V via centre bore| L
    REG -->|24 V via centre bore| R
```

Connect the computer's Ethernet port to **Data In** and the OAK to
**PoE Out**. Keep the computer, injector and conversion losses in the
torso. Select an active 30 W IEEE 802.3at injector or switch per the
[OAK4 startup guide][startup]. Specify 2.5GBASE-T support through the NIC,
injector, cable and connectors for full link speed. Verify negotiation
and sustained RGB and stereo throughput at the computer. Assign a known
address or provide DHCP on the robot network. Check discovery after a cold
start without an external network. The CAD reserves only the camera-side
cable termination in the torso. It does not allocate a particular computer
or injector body.

The camera socket is M12 **female, X-coded, eight contacts**. Use the
matching male plug, shield continuity and four twisted pairs. Verify
the [Luxonis pin assignment][hardware] against the assembled lead. The
2 m lead included with the camera is useful for initial network checks.
Its routing life in a moving neck needs separate evidence. Keep M8 capped
and USB-C accessible for service.

Use a separately protected 24 V rail for the selected 24 V drives. The
battery model carries a 48 V label. Check the real minimum, full-charge
and transient voltages at the converter and injector inputs. Provide a
defined path for braking energy. Size protection from conductor ratings,
converter limits and measured simultaneous bus current. The catalogue
phase currents and 12 W mechanical rating cannot size the DC supply.
The camera should stay online when drive torque is disabled.

Use a linear CAN trunk with short drops, unique addresses and termination
at the two physical ends. Check for built-in termination before adding
resistors. See [TI's CAN network guidance][can]. Verify supported control
mode, watchdog, units, rotation signs and the firmware-specific MIT mapping
on a restrained single drive first. The [existing Damiao guide][setup]
describes a different drive model.

## Where the cable moves

| Level | 40° down, 15° roll |
| --- | --- |
| ![Neutral Ethernet loop](views/Profile.png) | ![Loop with the chin descending in front of the shield](views/Nod.png) |

**Blue** is a single PoE+ lead. **Orange** denotes the drive leads. The
plug, cable clamp and camera move together. The rotating fork and pushrods
would interrupt a straight route from the socket down the yaw bore.
An external rear loop keeps both clamps accessible, lets the mechanism move
inside the loop and avoids an Ethernet slip ring.

1. Reserve Ø18 at the coupling and 48 mm total plug and boot projection
   behind the socket. Grip the jacket in a split padded clamp on the
   camera spine. The jacket exits 57.16 mm behind the socket, tangent
   along local −X. Reject a plug whose stiff tail reaches the flex zone.
2. Leave **370 mm between clamps**, measured along the jacket centreline.
   It leaves through the open nape. Use a soft witness stripe to observe
   twist. Let the run settle at neutral before locking either clamp.
3. Return along torso +X at $(-85,0,16)$ relative to the bridge. The
   60 mm radius fixed bend runs through the rear saddle opening and ends
   pointing down at $(-25,0,-44)$. Protect the opening from abrasion.
4. The plug and mating port together have a **20 × 22 × 37 mm** budget.
   The lowest point is 4.68 mm above the battery envelope. A short
   bootless termination and a right-angle board jack are candidates.
   Check latch access and insertion travel with the saddle off. Attach
   the port to the torso structure. If the stack is taller, relocate
   the jack and redraw the fixed tail before committing to the bridge.
   Keep the battery removable.
5. The Ø20 yaw bore carries the two Ø5.4 drive-lead allowances only.
   The leads branch through Ø9.2 passages with 12 mm radius bends on the
   rotating side. Use fine-stranded flex conductors, strain relief and
   protected edges. Route twisted CAN with the power return close to its
   supply. Keep the Ethernet shield and motor wiring separate. Fit a small
   distribution point on the deck if required by the actual CAN connectors.

The drive-lead solids indicate space. If the entire 60° yaw were forced
into just the 88 mm straight run, the average twist would be **682°/m**.
Provide free length below the turret or a guided rolling loop and qualify
the chosen conductors. For example, a 360°/m rating alone would require
167 mm of effective twisting length. A 12 mm bend is only a placeholder
for individual flex leads. Test routing with the actual connectors and
overcurrent protection before energising the neck.

One option to quote for the straight section is a single custom hybrid
trunk with a breakout on the turret. [LAPP MÜLLER F1 GOLD SERVOMOTOR,
p. 25][lapp] lists 51796 at Ø7.9 and a family limit of up to ±720°/m
for torsion alone, subject to consultation. The combined bending test
uses a lower twist. Request written confirmation of the free length,
power ampacity and 120 Ω CAN pair. The stock signal pair has no such
impedance guarantee in that table. Keep the outer sheath straight and
break out to individual leads before the tight bends. Until a harness
is qualified, lock yaw for the powered pitch and roll test. At ±25°
the same 88 mm run would see about 284°/m.

## What the simulation establishes

[harness.py](harness.py) fits a quintic Bézier centreline to the two clamp
positions and tangents. The arc length is constrained by quadrature. A
smooth high-power curvature penalty and a penalty on non-uniform parameter
speed keep the solution on a consistent path. The local radius is
$R=\lVert c'\rVert^3/\lVert c'\times c''\rVert$. Parallel transport of the
moving clamp normal to the fixed end, referenced to neutral, estimates
total twist. This assumes the neutral cable is installed without twist.

| Sampled result | Value |
| --- | ---: |
| Poses, yaw step 10°, pitch step 5°, roll −15°, 0°, 15° | 468 |
| Smallest free-loop radius | 62.32 mm at yaw 20°, pitch −15°, roll −15° |
| Neutral radius | 73.87 mm |
| Twist relative to neutral | −95.37…+74.40° |
| Largest average absolute twist over 370 mm | 258°/m |
| Most rearward centreline | 216.73 mm behind yaw |
| Largest absolute lateral reach | 117.60 mm from centre |
| Smallest distance from jacket to shell / cable stay / lifting eyes | 6.33 / 2.79 / 101.91 mm |

Two yaw sweeps at upward pitch with opposite rolls and one pitch sweep
track 101 material stations every 0.5°. Largest station movement was
1.99 mm per step. The solver predicts possible shapes. It omits gravity,
jacket stiffness, friction, local torsion concentration, tolerances and
fatigue. The cyan loop may swing or snag. Reserve at least **230 mm aft
and 130 mm either side** for the first hand sweep, plus room for dynamic
motion. Remove lifting slings before moving the head. This arrangement
needs a guarded route or a different harness for walking.

[Belden 74009PU][belden] is a candidate bulk lead, four-pair Cat 5e,
6.4 mm nominal OD. Its sheet reports 30 mm stationary and 60 mm installation
radii and a 360° torsion test over 1 m. These are separate conditions.
Ask the assembler to qualify the complete short lead for 802.3at,
2.5GBASE-T, repeated bending at 60 mm and combined twist. The simulated
radius leaves only about 2 mm above that design target. For comparison,
the [Basler M12/RJ45 DrC cable][basler] specifies a 60 mm drag-chain
radius and explicitly excludes robotic use. Neither sheet validates this
particular loop. Use a dummy lead to establish the envelope first.

[oak]: https://shop.luxonis.com/products/oak-4-d?variant=46428694479071
[hardware]: https://docs.luxonis.com/hardware/products/oak-4-d
[step]: https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK4-D/260430_OAK4-D-ALL_CCMS_ENCLOSURE.step
[thermal]: https://docs.luxonis.com/hardware/platform/environmental-specifications/operating-temperature
[startup]: https://docs.luxonis.com/hardware/platform/deploy/oak4-deployment-guide/oak4-getting-started
[can]: https://www.ti.com/lit/ds/symlink/tcan334.pdf#page=27
[setup]: ../../../docs/damiao-motor-setup/README.md
[belden]: https://www.belden.com/products/cable/ethernet-cable/category-5e-cable/74009pu
[basler]: https://docs.baslerweb.com/basler-cable-gige-cat6-m12-rj45-drc
[lapp]: https://t3.lappcdn.com/fileadmin/DAM/Miltronic_Sweden/4_Servicecenter/2_Nedladdningscenter/LappMuller_Robot.pdf#page=25
