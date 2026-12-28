# Fixed R7 camera carrier

For an existing set, print only the [replacement carrier](print/R7-Carrier-P1S-PLA.3mf)
on its flat back. Bambu Studio 2.9.2.65 estimates 26.38 g of PLA and 1 h 05 min
on the P1S. The same part is `Carrier_1` on plate 02 of the [full project](print/R7-P1S-PLA.3mf).
Keep the other seven prints. The new window extends down between the two
mounting strips, with a single recessed screw on the USB side.

Open the 3MF as a project. Keep 100% scale, a 0.4 mm nozzle, 0.20 mm layers
from the first layer, four walls and 15% gyroid. The profiles use Generic PLA
and a textured PEI plate with supports off. If printing the full set, clip the
five thin webs in the jaw slots after cooling.

## Fit the OAK heatsink

1. With the electronics out, put two M3 nuts in the **robot's left** flange
   pockets. Leave both right pockets empty. Fit the carrier from the front
   with two M3×14 screws and their usual washers on the left. Start them loosely.
2. On the robot's right, put a third M3×14 screw and its Ø7 × 0.5 mm washer
   in the recessed hole beside the flange. From behind, slide a steel sleeve
   (3.2 mm bore, 6 mm OD, 6 mm long) over the screw. Add a flat steel washer
   (3.2 mm bore, 15 mm OD, 1.2 mm thick) and an M3 nut. The wide washer must
   bear on the back of the flange. The nominal overlap is 4 mm. The sleeve
   sits beside the flange.
3. Check the sleeve against the actual flange thickness. The washer must
   bear on both, with the carrier flush against the deck. Snug the three screws
   and check that the right edge cannot lift or slide. If the sleeve holds
   the washer off the flange or the washer tilts, correct the fit before assembly.
4. Bring the camera straight in from the front, USB on the robot's right.
   Check that all four board seats touch evenly without pressing on the fins.
   The 40 × 30 × 15 mm Luxonis heatsink has 1.22 mm clearance to the carrier,
   1.75 mm to the deck and 5.78 mm to the nearest flange washer in CAD.
   Check the real gaps, retention and cooling on the bench.

## Rework a solid carrier

The two cuts below reproduce the new solid. With the project's 15% infill,
print the replacement instead. Machining the washer seat can expose infill
where the screw needs a solid bearing surface. For solid stock, use `Carrier`
in [Fixed-R7.FCStd](Fixed-R7.FCStd) as the machining reference. Face the
camera posts toward you, USB cutout on your left. Measure from the left and
bottom edges of the 142 × 55 mm plate, in millimetres.

- Extend the window through the plate from 41.5 to 84.0 across, down to
  4.0 above the bottom. Blend the lower corners and both shoulders into
  the old opening with 2 mm radii. This removes both old holes on that side.
- At 33.5 across and 15.5 up, drill Ø3.6 through. Counterbore Ø9 from the
  post side through the edge of the raised rib, leaving 3.0 mm of material
  measured from the flat back.

## Verify the fit in FreeCAD

[Czesio-with-Fixed-R7.FCStd](Czesio-with-Fixed-R7.FCStd) links the head into
the robot. The `Heatsink` solid includes the air gaps between fins. Run
[`verify.py`](verify.py) in a Python environment with FreeCAD 1.1.4 to check
the insertion path, clamp contact and tool access. To compare the envelope
with the actual fins, download the [Luxonis STEP][sink] and run the following
command from this directory.

```sh
python3 verify.py --heatsink-step /tmp/OAK-SoM-IoT_wHS.step
```

[sink]: https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/SoMs/OAK-SoM-IoT/OAK-SoM-IoT_wHS.step
