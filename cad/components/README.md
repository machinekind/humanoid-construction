# Mounting references

To see what a component model covers, select its `Body` in FreeCAD and open
the **Data** tab. Under **Component reference**, `Reference` gives the source
of the dimensions, `Frame` the origin and axes, and `Scope` what the model
includes and omits. The RBE substrate records its STEP file in `Source`.

Check `Representation` before editing. A `parametric` model has editable
construction features. A `library` model is a fixed copy of a generated
size, and `supplier` identifies a preserved manufacturer solid. On a
`library-with-features` model only the operations after the copied solid
are editable. Use another library size to change the underlying hardware.

Show `MountFrame` in the tree to locate a component. Shared hardware has
one local frame. Orient each instance with its link. The frame on a panel
fitting follows the axis at the panel plane, and the handle frame follows
the midpoint of the two feet as the span changes.

| Component | Origin and mounting geometry |
| --- | --- |
| Damiao actuators | `CaseFrame` belongs to the housing. Use `Rotor.OutputFrame` and `Rotor.OutputMount` on the rotating flange, or `KitRotor.KitOutputFrame` and `KitRotor.KitOutputMount` on the kit flange. Each sketch label gives the thread size and depth. |
| Bearings and universal joint cross | The bore of a bearing lies on the Z axis. The arms of the cross lie on the X and Y axes. |
| Screws and dowel pins | The origin of a screw is under its head, and the shank points towards −Z. A dowel pin starts at the origin and extends towards +Z. |
| Electronics | The RDK X5 has a `MountFrame` at one of its mounting holes. For the RBE board, see [RBE board fit](#rbe-board-fit). Allow room for connectors, cables and cooling. |
| Panel fittings | Use `MountFrame` on the outer face of the rear plate. The handle includes the grip profile and two recessed M6 seats on 100 mm centres. |

The switch and socket profiles follow the stepped envelopes in the
RoboParty display meshes. The barrels use the tap drill diameter through
the 6 mm plate. Use the [rear plate drawing](../drawings/RB000170_02-drawing.FCStd)
for the M22×1.5 and M16×1 threads. In the torso, the stop button's
**Clocking** angle turns its contact block around the panel axis.
At 18° the block clears the battery by 0.35 mm and the closest M3 screw
by 0.23 mm in the nominal model. The printed [carrier](../parts/printed/PCB-Carrier.FCStd)
has a local recess for the retaining key. Set the body's **Tip** to
`BaseGeometry` to see the released shape before `KeyRelief`.
Allow for tolerances and wire terminals when adapting this fit.

## Fasteners

The [fastener catalog](../README.md#fasteners) lists installed quantities.
The `SHCS` bodies use ISO 4762 geometry from
[FreeCAD Fasteners 0.6.04](https://github.com/shaise/FreeCAD_FastenersWB/tree/101c030a2d86cd9481f981e7efb92a7313135356).
The M3×25 extends the plain shank of the M3×20 by 5 mm.
They open without the workbench. To change length, select the link and
set **Linked Object** to the `Body` of the other size. The head stays
seated. To generate another size, turn **Thread** off and keep the
under-head plane at Z = 0.

Some holes have a sharp edge at the screw seat. The M3×20, M3×25, M4×6, M4×8, M4×10,
M5×8, M5×10, M5×12, M5×16 and [M6×10](fasteners/SHCS-M6x10.FCStd) bodies end in a
groove that omits the under-head radius. When designing a new seat, set
the body tip to the first feature to check the full profile. Allow R0.1
for M3, R0.2 for M4 and M5 and R0.25 for M6.

The same workbench supplies the ISO 7380-1 M4×8 button head
(Ø7.6 × 2.2 mm) and ISO 8734 dowels for kit items 82 and 83
(Ø4 × 18 and Ø4 × 22 mm). The button head uses the same removable
groove for the ankle rod seats. Each pin starts at Z = 0 and points up.
The `LowHead` screws retain their Ø8 × 1.2 mm mounting envelope.
A DIN 7984 M4 head is 2.8 mm high and would change the available clearance.

The [ISO 7379 shoulder screw](fasteners/Shoulder-5x16-M4.FCStd) uses the
under-head datum. The 16 mm shoulder precedes 8 mm of M4 thread. The
[M3 washer](fasteners/Washer-M3.FCStd) and [4 × 12 pin](fasteners/Pin-4x12.FCStd)
extend along +Z from their seating faces. The [M3 stud](fasteners/Stud-M3x30.FCStd)
uses the two assembled ball centres as inspection datums. Its actual ends
lie 11.5 mm inside those centres at nominal adjustment. These are plain
envelopes. Use the manufacturer drawings for chamfers, fits and runout.

## Bearings

The [AXK6085 cage](bearings/AXK6085.FCStd) and the
[waist bearing](bearings/Bearing-130x165x18.FCStd) sit on Z = 0.
Use the bore, outside diameter and end faces for mounting. The waist
bearing's ball count and internal clearance are schematic.

At each end of an ankle rod, link the [G8](bearings/Bearing-G8.FCStd)
outer ring (`Body`) to the rod and `Ball` to the pin so they can swivel.
The [16 × 40 cross](bearings/Cross-16x40.FCStd) shows the two trunnion
axes and omits the caps and retaining rings.

## Actuators

The [J3507](actuators/DM-J3507-2EC.FCStd) uses the flange face as its origin.
The [head](../assemblies/Head.FCStd) selects the [48 V version](../concepts/czesio-head/mechanics.md#48-v-supply)
on all three axes. Check the drive label against the link's `OrderCode`.
The front case seat is 1 mm behind it. The rear seat is 37.9 mm behind
it, with 3.2 mm of clearance before the M3 threads. The output sketch
distinguishes six M3 holes on a 24 mm circle and three locating holes
on a 25 mm circle. The [drawing](https://github.com/dmBots/DM-J3507-2EC/blob/d768163b0c63dd1ce7eb58085edf89a1d2be0efd/drawings/2d/DM-3507-2EC-2D-20261130.PDF)
calls out a 9 mm centre recess. The STEP measures 8 mm there. Leave the
centre clear and gauge the actual motor before adding a pilot.

The [J10010L drawing](https://github.com/dmBots/DM-J10010L-2EC/blob/8cb9a8878504b0ef120d860c2606ef676dc93e66/drawings/2d/dm-j10010l-2ec-2D%E5%B0%BA%E5%AF%B8%E5%9B%BE.pdf)
specifies 5 mm of thread on both M4 case faces and on the M5 output.
The plain bore in the STEP extends beyond the thread. Measure screw
reach from the mating face. The working assembly uses 4 mm at the waist
and hip cases, 3.5 mm at the hip outputs and 4.5 mm at the knee outputs.
These are nominal dimensions for fit checks. Verify thread engagement
and clamp load for the intended joint before manufacture.

Link the housing (`Body`) and one output flange per drive. The
[DM-J4340P-2EC](actuators/DM-J4340P-2EC.FCStd) offers two flange bodies.

- `Rotor` uses the 4 mm locating bores in the
  [supplier STEP](https://cdn.shopify.com/s/files/1/0696/3832/4277/files/DAMIAO_DM_J4340P_2EC_Motor.stp?v=1779348448).
- `KitRotor` extends those bores to fit the 6 mm bosses on `RB000153_02`,
  `RB000166_02` and `RB000179_01`. This is the clearance required by the
  released parts. The supplier drawing does not establish that depth.

Both flanges share the same origin. Switch the link's **Linked Object**
to compare them. The depths are `Dimensions.RegisterDepth` and
`Dimensions.KitRegisterDepth`, respectively.

## RBE board fit

The [RBE V2.0 assembly](../assemblies/RBE-Board-Assembly.FCStd) uses the
[production substrate](electronics/RBE-Board.FCStd). The four mounting
holes are on an 87.084 × 49.208 mm pattern. The module origin and substrate
`MountFrame` are at the centre of that pattern on the underside. The
corresponding datum on the [tray](../parts/printed/PCB-Carrier.FCStd)
is `BoardFrame`. The tray's own `MountFrame` is on the torso centreline.
The working mount uses four M3×20 socket screws through the 2.63 mm
PCB and 14 mm carrier, with ISO 4032 nuts underneath. This removable
arrangement reserves room for the heads and nuts when designing nearby
parts. It is a fit option inferred from the through holes.

Edit `Dimensions.CN2X` and `Dimensions.CN2Y` in the substrate to move the
two XT60 drills and the linked connector together. For a variant, replace
the **Linked Object** of the bare board with the copied substrate's
`Body`. The connector reads the dimensions through that link.

The XT60 body comes from the mechanical PCB STEP. The mounted version
uses the straight portion of each slot as an envelope for the compressed
spring tabs. The package library also holds `XT60Free` with the original
tabs for checking insertion. The model does not simulate spring force.

## Designing an RDK X5 mount

The [torso](../assemblies/Chest.FCStd) leaves the RDK X5 position open.
Link the [board and connector clearances](electronics/RDK-X5-PCB.FCStd)
into your design and move the link to try a location. Its `MountFrame`
is on the underside at the first of four Ø2.5 mm holes on a nominal
49 × 58 mm pattern. Positive Y points towards the stacked USB sockets.

The PCB is 56 × 85 mm. The ports project up to 3.23 mm beyond the USB
end and 2.27 mm beyond the opposite end. The component envelopes reach
17.68 mm above the mounting plane and 2.99 mm below it. Use the
[local supplier model](#local-supplier-models) for individual packages.

The [V4 adapter](../parts/printed/PCB-Adapter-V4.FCStd) is available
separately as a reference.

## OAK 4 D Wide

The [camera](electronics/OAK-4-D-Wide.FCStd) uses the midpoint of the
two bottom M4 holes as its origin. X points forward, Y left, Z up.
The front lip is 47.95 mm forward of the origin. Link `Body` in either
the working model or the local supplier file with the same placement.
Use `Enclosure` alone in the supplier file for mechanical checks.
The common STEP contains two superimposed front windows and adhesive
layers. The non-IR assembly uses the three-aperture window. The spare
pair is hidden under `AlternateWindow`, outside the installed body.

The [product photo](https://shop.luxonis.com/products/oak-4-d?variant=46428694479071)
and [Luxonis diagram](https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK4-D/OAK-4-D_product-diag.webp)
guide the silver finish, tinted glass and cyan example state of the RGB
light. The AP203 file contains no colour data. In the local supplier file,
hide `Optics` to remove the illustrative mask, lenses and light. Use the
Wide sensor specification for optics.

## Local supplier models

For detailed clearance checks, run the [supplier import macro](../../tools/import_supplier_models.FCMacro)
in FreeCAD from this checkout. From the repository root you can also run

```sh
freecad tools/import_supplier_models.FCMacro
```

The macro downloads the [manufacturer STEP files](../NOTICE.md#local-supplier-references),
checks their SHA-256 hashes and reopens each saved model before placing it in `cad/supplier`.
If a download fails, the macro still builds the other models. Run it
again to retry missing files. Move an existing file aside to rebuild it.
Keep local references out of assemblies you share with others.

For the RDK X5, save a new document and link the top-level `Body` in
`RDK-X5-PCB-detail.FCStd`. It shares the outline's mounting frame.
The edge connectors and pin headers can be hidden separately. Allow room
for mated plugs, cable bends and the cooler in your design.

For a Damiao drive, open the matching `-detail.FCStd`. If it contains only
one rigid `Motor`, move the file aside and rerun the macro. In a local copy
of the assembly, add two links and hide the working geometry they replace.

| Detail link | Parent and placement to copy |
| --- | --- |
| `Housing` | Same group and **Placement** as the working housing link |
| `Output` | Same group and **Placement** as the working flange link |

The two placements can differ even at the saved joint angle. The importer
splits the STEP at the flange seat for external clearance checks. The split
does not describe internal bearings. The J10010L open shells are visual
references only. For the [kit flange](#actuators) fit, keep `KitRotor`
visible and omit the supplier `Output`.

## Raspberry Pi 5 and RBE on Czesio

Open [Controllers](../assemblies/Controllers.FCStd) for the removable,
two-sided [tray](../parts/printed/Controller-Tray.FCStd). The origin is at
the top of the torso halfway between the rails. Four M4 screws at
(±62.5, ±30) suspend the tray independently of the head. The RBE V2.0
assembly fits above it, on four M3 bosses with insulating washers.
Its mounting pattern centre moves to (2, 5, −35) mm. Do not install the
original controller carrier as well.

The [Pi 5](electronics/Raspberry-Pi-5.FCStd) uses the centre of its
58 × 49 mm hole pattern on the underside as the mounting datum. Four
M2.5 × 8 screws enter the bosses below the tray. The board faces down,
with USB and Ethernet towards the left shoulder and USB-C towards the back.
The [Raspberry Pi drawing](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008347-DS-1-raspberry-pi-5-mechanical-drawing.pdf)
is a reference. Check the plug bodies, actual cooler, thread inserts,
air intake, storage access and the switched supply before making the tray.
The Pi mounting plane is at (21, 12, −60) mm. The cooler envelope leaves
7.68 mm to the battery and the board clears the shoulder by 2.14 mm.
Remove the head and disconnect plugs. Once the four screws are out, slide
the tray 6 mm to the right (−Y) before lifting. Trial-fit the strap and
confirm access to the emergency stop with the cover installed.

## Head bearings and rod ends

For the neck prototype, use the [THK RAU6008](https://tech.thk.com/en/products/pdfs/en_a18_032.pdf)
60 × 76 × 8 ring. The stationary pilot locates the inner ring and the
rotating cup carries the outer ring. The solid model represents the shared
installation space of both rings. Use the vendor data for preload and fits.
The [NMB L-1260ZZ](https://product.minebeamitsumi.com/en/product/category/bearing/miniature_small/parts/L1260ZZ.html)
is a 6 × 12 × 4 shielded radial bearing.

Each [igus KBRM-03 or KBLM-03](https://igus.partcommunity.com/3d-cad-models/FileService/CatalogFile/igus/igubal_gelenklager/gelenkkopf/kbrm_kblm_english.pdf?doctype=pdf&rev=1764658710018)
is supplied with its spherical insert. The separate igubal-Ball body is
the moving insert of that purchase. R3 uses four right-hand KBRM-03 ends
and four right-hand locknuts on two fully threaded M3×30 studs. The
3 mm pin, socket sweep and 13 mm head are mounting envelopes. Check
actual swivel travel with both upper spacers and the retaining screw.
The left-hand KBLM-03 and its nut belong to R2.
