# Czesio · fixed USB camera head

Print [the mount](print/01-Mount.3mf) and [the shell](print/02-Shell.3mf)
for the **bare Luxonis OAK-D-IoT-75**. For the [Bambu Lab A1](#bambu-lab-a1),
use the [combined project](print/Czesio-A1.3mf). Open [Fixed-Head.FCStd](Fixed-Head.FCStd)
to inspect the parts, or [Czesio-Mockup.FCStd](Czesio-Mockup.FCStd) for the
installation with the [Pi 5 tray](../../assemblies/Controllers.FCStd).
The installed view needs the [repository models](../../../README.md#getting-started).

| On the chest rails | Right side and cable tie slots |
| --- | --- |
| ![Fixed head installed on Czesio](views/Mounted.png) | ![Faceted crown, open cheek, visor and integral jaw](views/Shell.png) |

The rigid pedestal replaces the [R3 neck](../czesio-head/README.md).
The camera looks straight ahead. The stereo centres are 75 mm apart and
159.27 mm above the rails, about 1,219 mm from the floor. The printed
head is 162 mm wide. The chin sits 93 mm above the rails and the crown
reaches 209 mm. The visor comes off independently of the camera.

## Print

### Bambu Lab A1

Open [Czesio-A1.3mf](print/Czesio-A1.3mf) **as a project** in Bambu Studio.
Keep the saved positions, 100% scale and **By layer** sequence. On an untested
printer, slice plate 03 first and check the [fastener fit](#fastener-fit).
Print plates 01 and 02 once each. Leave time-lapse off.

| Plate | Parts | PETG | Length | Estimated time |
| --- | --- | ---: | ---: | ---: |
| 01 · Mount | Pedestal, carrier and visor | 187.33 g | 61.33 m | 8 h 04 min |
| 02 · Shell | Crown and both cheeks | 130.87 g | 42.84 m | 5 h 09 min |
| **Head** | **Six parts** | **318.20 g** | **104.17 m** | **13 h 13 min** |
| 03 · Fit gauge (optional) | M2, M3 and M4 test piece | 3.59 g | 1.17 m | 26 min |

[Bambu Studio 2.9.2.65][studio] estimated **321.79 g and 13 h 39 min** with
the gauge. Have **360 g** available for priming and a margin. Times include
the slicer's startup estimate for each job. Calibration, cooling and manual
plate changes can add time. These are digital [slice checks](checks.md#bambu-lab-a1).

The project uses **Bambu Lab A1 0.4 nozzle**, **Textured PEI Plate** and
**Generic PETG @BBL A1** (1.75 mm, 1.27 g/cm³, 8 mm³/s maximum flow).
The preset uses 255 °C at the nozzle and 80 °C at the bed. Check the spool's
temperature range and re-slice if you select a different filament profile.

- Use **0.20 mm** throughout, including the first layer. Each of the two
  steps over the nut pockets is one layer high.
- Use **four Arachne wall loops** around the holes and posts, **five top**
  and **four bottom layers**. **15% gyroid** keeps the broad panels light.
- Keep **supports, brim and raft off**. Inspect the short bridges over the
  nuts on the gauge and check adhesion under the pedestal and crown.

### PrusaSlicer

Open each 3MF as geometry at 100% in PrusaSlicer. Keep the supplied
orientations and print each plate once. Select your printer and filament
locally. The individual STLs below are also in millimetres and ready to slice.

**Start with the optional [fit gauge](Fit-Gauge.stl)** on an untested printer.
It takes 3.8 g and 28 min. Check the [fastener fits](#fastener-fit) before
printing the [carrier](print/Carrier.stl) and trying the board and plug.
Omit the carrier from plate 01 if you keep the test print. The gauge
is separate from the six head parts.

| Plate | Part and bed contact | X × Y × height on bed (mm) | PETG | Time | Print check |
| --- | --- | ---: | ---: | ---: | --- |
| 01 | [Pedestal](print/Pedestal.stl) on foot | 138 × 100 × 127 | 94.4 g | 7 h 20 min | Tallest part. Check foot adhesion and the short window bridges. |
| 01 | [Carrier](print/Carrier.stl) on back | 154 × 90 × 24 | 69.8 g | 5 h 58 min | Most sensitive fit. Inspect the bridged nut seats and post tips. |
| 01 | [Visor](print/Visor.stl) face down | 56 × 150 × 26 | 31.1 g | 2 h 37 min | Flat face. Remove strings in the optical openings. |
| 02 | [Crown](print/Crown.stl) upside down | 162 × 124 × 37 | 95.2 g | 6 h 02 min | Largest footprint. Keep the wide roof flat and check the side pockets. |
| 02 | [Left cheek](print/LeftCheek.stl) outside down | 124 × 57.4 × 13.5 | 20.2 g | 1 h 34 min | Flat print. Check the rear cable slots and lower rib. |
| 02 | [Right cheek](print/RightCheek.stl) outside down | 57.4 × 124 × 13.5 | 19.7 g | 1 h 30 min | Flat print. Check the cable slots by the USB elbow. |

These are individual slices. The combined jobs include their own skirts
and travel. [01-Mount](print/01-Mount.3mf) uses 194.91 g in 15 h 55 min.
[02-Shell](print/02-Shell.3mf) uses 134.85 g in 9 h 05 min. Each part fits
individually within 180 × 180 × 180 mm. Arrange smaller beds separately.

Estimates are from PrusaSlicer 2.9.6 with **Original Prusa i3 MK3S & MK3S+**
([250 × 210 × 210 mm][printer]), **0.20mm SPEED @MK3**, Prusament PETG,
a 0.4 mm nozzle, **four perimeters**, four top and bottom layers, 15% gyroid
infill and **supports off**. Keep the 0.20 mm layer height throughout.
Allow about **330 g (108 m) and 25 h 01 min**. Have 370 g available for
the gauge and a margin. Use a clean satin or textured sheet for PETG.
See the [print and static load checks](checks.md) for the limits. Use dark
filament to reduce reflections. The silver visor edge in the views is an
optional paint detail. Keep the inside of the optical openings matte.

## Hardware

Use [socket head screws][screws] (ISO 4762, coarse pitch). Lengths are
measured under the head. Use plain [DIN 934 hex nuts][nuts] and put one
washer under every head. The rail screws use the existing taps.

| Joint | Screws | Other hardware |
| --- | --- | --- |
| Pedestal to chest | 4 × M4×12 | 4 × [DIN 125 A][washers] Ø4.3 × Ø9 × 0.8 mm washers |
| Carrier to pedestal | 4 × M3×14 | 4 × M3 nuts and 4 × DIN 125 A Ø3.2 × Ø7 × 0.5 mm washers |
| Camera to integral posts | 4 × M2×25 | 4 × M2 nuts and 4 × [DIN 433 nylon][insulators] Ø2.2 × Ø4.5 × 0.3 mm washers |
| Cheeks to carrier and crown | 8 × M3×14 | 8 × M3 nuts and 8 × M3 DIN 125 A washers |
| Visor to carrier | 4 × M3×35 | 4 × M3 nuts and 4 × M3 DIN 125 A washers |
| USB strain relief | 2 × 2.5 × 100 mm cable ties | One per cheek |

**Check the cable before fitting the shell.** Use a USB 3 data cable with
a slim 90° USB-C plug pointing towards the back of the head and a straight
USB-A plug. The camera plug in the model has an 11 × 7.5 mm rounded body
extending 17.9 mm out from the socket. The USB-A body is 17 × 9 × 27 mm.
The model uses 522 mm of Ø4.5 mm cable between mouldings, with 20 mm
centreline bends. Allow slack and respect the actual cable's bend radius.
A 0.75 m lead is a starting point. Secure any excess clear of the shoulder.

### Fastener fit

These dimensions are in the CAD model. Actual printed clearances depend
on calibration and material. Use the same profile and filament for the
gauge and the parts. From the low end towards the raised end, the vertical
holes are M2, M3 and M4. The raised end also has a transverse M3 hole.

![Fit gauge viewed from above and from the bed side](views/Fit-Gauge.png)

| Screw | Hex key | Through bore | Diametral allowance | Nut width × height | Pocket across flats × depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| M2 × 0.4 | 1.5 mm | 2.5 mm | 0.5 mm | 4 × 1.6 mm | 4.3 × 1.4 mm |
| M3 × 0.5 | 2.5 mm | 3.6 mm | 0.6 mm | 5.5 × 2.4 mm | 5.9 × 2.2 mm |
| M4 × 0.7 | 3 mm | 4.6 mm | 0.6 mm | Rail tap | None |

The bolts should slide through by hand. Seat each nut from the open
side. The printed flats should prevent rotation. A nominal full-height
nut stands 0.2 mm proud. The M2, M3×14 and M3×35 bolts project about
2.1, 1.3 and 2.3 mm beyond their nuts respectively. Clear loose strands
by hand. If the gauge binds or a nut spins, correct the extrusion or
adjust the bore and pocket parameters in [mockup.py](mockup.py) and
reprint the gauge. Do not scale the assembly or drill the camera board.

## Fit on a supported, stationary robot

| Board and USB-C elbow before fitting the cheeks | Cable to the inverted Pi 5 with the crown and torso hidden |
| --- | --- |
| ![Bare OAK on four posts with the connectors on the viewer's left](views/Carrier.png) | ![Rear USB path to the Pi below the controller tray](views/USB.png) |

1. Disconnect power. Check the carrier against the board first. Clear
   stringing from the holes and confirm all four pads sit flat. The narrowest
   modelled gap to a component beside the lower USB-side pad is about
   **0.64 mm**. The modelled plug clears the upper post by 0.85 mm.
   Stop if a post presses on a solder joint or connector.
2. Install the [controller tray](../../components/README.md#raspberry-pi-5-and-rbe-on-czesio)
   first. Face the pedestal's broad upper flange forward. Bolt the foot to the
   four M4 taps at X ±62.5 and Y ±20 mm. The tray uses Y ±30 mm. Check
   5.2 mm usable engagement with the actual washers. The tab clearance is 1 mm.
3. Seat four M3 nuts in the back of the pedestal flange. Place the carrier
   against the flange and insert four M3×14 screws through the recessed
   holes in the chin. Start all four before tightening diagonally.
4. Face the lenses forward, with the USB sockets on the robot's right.
   Use the **four open corner notches**. Leave the central compute module
   fasteners in place. Put the insulating washers under the M2 heads on
   the camera side and the nuts in the rear pockets. Tighten evenly only
   until seated. Do not bend the board or pinch a ribbon.
5. Connect USB-C with the elbow pointing back through the open side of
   the carrier. The adjacent micro-USB port serves the ESP32. Route the lead
   across the open back, down inside the left cheek, then below the left
   shoulder to a blue USB-A port on the Pi 5. Use the paired slots to tie
   the lead loosely to each inner pad. Keep the rear module and vents clear.
6. Put four M3 nuts in the inside faces of the carrier lugs. Start the four
   M3×14 cheek screws loosely from outside. Fit the visor with M3×35 screws
   and four nuts in the back of the carrier. Lower the crown between
   the cheeks with the lugs closest to an end at the rear (25 mm from
   the rear edge to the screw axes). Start the front pair of crown
   screws first, then the rear pair through the short slots. Use M3×14
   screws with nuts in the crown lugs. Each rear slot allows ±0.5 mm along
   the cheek. The top edges have 0.6 mm clearance to the cap. The tapered
   lugs bear on flat lands. Do not pull a warped panel into place with a
   screw. Snug the joints by hand, check cable slack and trim the ties.
   For camera access undo the four visor screws first.

**Power and bench check.** The [Luxonis datasheet][datasheet] lists up to
7.5 W, about 1.5 A at 5 V. The [Pi 5 USB budget][pi] is shared with the
fan and other peripherals. It is 1.6 A with a detected 5 A supply and only
0.6 A with a 3 A supply. Use a suitably rated powered USB 3 hub if the
available current is insufficient. Verify USB link stability and temperature
at the intended workload. Compare the corners of all three raw images and
the rectified stereo pair with the visor off and on. This is a digital
bench prototype. Physical fit, optical coverage and retention under vibration
still need testing.

## Geometry and checks

The [Luxonis board files][board] identify the camera as DM1098OAKW.
The [bare STEP][step] and [enclosure fasteners][case] locate the corner
seats. Relative to the stereo midpoint, the columns are at Y −49.11 and
+44.825 mm and the rows at Z −25.825 and +4.825 mm. The PCB is asymmetric.
The camera faces +X, +Y points left and +Z points up. The board back
rests at X 52.8 mm. FreeCAD uses simplified component and plug envelopes.
The renders use the local Luxonis board geometry with illustrative optics
and the [Czesio chassis](../czesio-head/animation/README.md).

[verify.py](verify.py) opens the saved scene, checks fastener and driver
clearances, the PCB seats, the rail pilots, USB routing in the standing
pose, solid meshes and bed placement. A 90° full cone starting 1 mm behind
each modelled lens face clears the visor by at least 0.76 mm. This is a
geometric gauge. The actual entrance pupil positions are unknown.

Edit [mockup.py](mockup.py) for the six solids and [installation.py](installation.py)
for hardware and cable envelopes. Run [build_mockup.FCMacro](build_mockup.FCMacro)
in a fresh FreeCAD 1.1.4 GUI session to regenerate both FCStd files.
Run the following in this directory with a Python interpreter matching
FreeCAD. The export replaces the two plates, six part STLs and fit gauge.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
python export_prints.py
python verify.py
```

To rebuild the A1 project from those STLs, run [export_a1.py](export_a1.py)
with Python 3.10+ and the executable and system profiles from the same
[Bambu Studio release][studio]. The script reopens the project, slices all
three plates, checks the parts and supports, and reports the estimates.
Only the editable project is saved.

```sh
python export_a1.py /path/to/bambu-studio /path/to/resources/profiles/BBL
```

[studio]: https://github.com/bambulab/BambuStudio/releases/tag/v02.09.02.65
[printer]: https://www.prusa3d.com/product/original-prusa-i3-mk3s-10th-anniversary-edition-3d-printer/
[screws]: https://www.wasishop.de/pdf_datenblatt/din912_en.pdf
[nuts]: https://eshop.boellhoff.de/out/media/pdf/DIN_934_Stahl_8_gv___en.pdf
[washers]: https://www.westfieldfasteners.co.uk/Datasheets/Washer_FormA_M.pdf
[insulators]: https://www.fastenright.com/general-fixings/plastic-flat-washers-din-433
[board]: https://github.com/luxonis/oak-hardware/tree/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI
[step]: https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK-D-IOT-75/DM1098OAKW.STEP
[case]: https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI/Mechanical/OAK-D-IOT-75_enclosure.stp
[datasheet]: https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI/Datasheet/OAK-D-IoT-75_Datasheet.pdf
[pi]: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#maximum-power-output
