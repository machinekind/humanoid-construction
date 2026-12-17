# Czesio · fixed USB camera head

Print [the mount](print/01-Mount.3mf) and [the shell](print/02-Shell.3mf)
for the **bare Luxonis OAK-D-IoT-75**. Open [Fixed-Head.FCStd](Fixed-Head.FCStd)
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

Open each 3MF as geometry at 100% in PrusaSlicer. Keep the supplied
orientations and print each plate once. Select your printer and filament
locally. The individual STLs below are also in millimetres and ready to slice.
For a first fit check, print [Carrier.stl](print/Carrier.stl) alone and
try the board and USB-C plug before printing the rest. Omit the carrier
from plate 01 if you keep the test print.

| Plate | Parts and bed contact | PETG | Time |
| --- | --- | ---: | ---: |
| [01-Mount](print/01-Mount.3mf) | [Pedestal](print/Pedestal.stl) on its foot, [Carrier](print/Carrier.stl) on its back, [Visor](print/Visor.stl) face down | 166 g | 13 h 10 min |
| [02-Shell](print/02-Shell.3mf) | [Crown](print/Crown.stl) upside down, [LeftCheek](print/LeftCheek.stl) and [RightCheek](print/RightCheek.stl) outside faces down | 122 g | 8 h 12 min |

Estimates are from PrusaSlicer 2.9.6 with **Original Prusa i3 MK3S & MK3S+**
([250 × 210 × 210 mm][printer]), **0.20mm SPEED @MK3**, Prusament PETG,
a 0.4 mm nozzle, three perimeters, four top and bottom layers, 15% grid
infill and supports off. Allow about **288 g and 21 h 22 min**. Use dark
filament to reduce reflections. The silver visor edge in the views is an
optional paint detail. Keep the inside of the optical openings matte.

## Hardware

Use socket head screws. Lengths are measured under the head. All M2 and
M3 fasteners take plain hex nuts. The rail screws use the existing taps.

| Joint | Screws | Other hardware |
| --- | --- | --- |
| Pedestal to chest | 4 × M4×12 | 4 × Ø9 × 0.8 mm M4 washers |
| Carrier to pedestal | 4 × M3×16 | 4 × M3 nuts |
| Camera to integral posts | 4 × M2×25 | 4 × M2 nuts and 4 insulating washers, Ø2.2 × Ø4.5 × 0.5 mm |
| Cheeks to carrier and crown | 8 × M3×16 | 8 × M3 nuts |
| Visor to carrier | 4 × M3×35 | 4 × M3 nuts |
| USB strain relief | 2 × 2.5 × 100 mm cable ties | One per cheek |

**Check the cable before fitting the shell.** Use a USB 3 data cable with
a slim 90° USB-C plug pointing towards the back of the head and a straight
USB-A plug. The camera plug in the model has an 11 × 7.5 mm rounded body
extending 17.9 mm out from the socket. The USB-A body is 17 × 9 × 27 mm.
The model uses 522 mm of Ø4.5 mm cable between mouldings, with 20 mm
centreline bends. Allow slack and respect the actual cable's bend radius.
A 0.75 m lead is a starting point. Secure any excess clear of the shoulder.

## Fit on a supported, stationary robot

| Board and USB-C elbow before fitting the cheeks | Cable to the inverted Pi 5 with the crown and torso hidden |
| --- | --- |
| ![Bare OAK on four posts with the connectors on the viewer's left](views/Carrier.png) | ![Rear USB path to the Pi below the controller tray](views/USB.png) |

1. Disconnect power. Check the carrier against the board first. Clear
   stringing from the holes and confirm all four pads sit flat. The narrowest
   modelled gap to a component beside the lower USB-side pad is about
   **0.4 mm**. Stop if a post presses on a solder joint or connector.
2. Install the [controller tray](../../components/README.md#raspberry-pi-5-and-rbe-on-czesio)
   first. Face the pedestal's broad upper flange forward. Bolt the foot to the
   four M4 taps at X ±62.5 and Y ±20 mm. The tray uses Y ±30 mm. Check
   5.2 mm usable engagement with the actual washers. The tab clearance is 1 mm.
3. Seat the carrier on the front of the pedestal. Insert four M3×16 screws
   through the recessed holes in the chin and hold the nuts behind the flange.
4. Face the lenses forward, with the USB sockets on the robot's right.
   Use the **four open corner notches**. Leave the central compute module
   fasteners in place. Put the insulating washers under the M2 heads on
   the camera side and the nuts behind the carrier. Tighten evenly only
   until seated. Do not bend the board or pinch a ribbon.
5. Connect USB-C with the elbow pointing back through the open side of
   the carrier. The adjacent micro-USB port serves the ESP32. Route the lead
   across the open back, down inside the left cheek, then below the left
   shoulder to a blue USB-A port on the Pi 5. Use the paired slots to tie
   the lead loosely to each inner pad. Keep the rear module and vents clear.
6. Bolt the cheeks to the carrier from outside. Hold the nuts inside before
   fitting the visor. Insert the four long screws through the visor from
   the front. Seat the crown between the cheeks and fit its four side screws.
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
FreeCAD. The export replaces the two plates and six STLs.

```sh
export PYTHONPATH=/usr/lib/freecad/lib
python export_prints.py
python verify.py
```

[printer]: https://www.prusa3d.com/product/original-prusa-i3-mk3s-10th-anniversary-edition-3d-printer/
[board]: https://github.com/luxonis/oak-hardware/tree/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI
[step]: https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK-D-IOT-75/DM1098OAKW.STEP
[case]: https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI/Mechanical/OAK-D-IOT-75_enclosure.stp
[datasheet]: https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM1098OBC_DepthAI_USB3C_WIFI/Datasheet/OAK-D-IoT-75_Datasheet.pdf
[pi]: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#maximum-power-output
