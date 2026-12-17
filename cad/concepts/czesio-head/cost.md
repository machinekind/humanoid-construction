# One Czesio head, revision 3

**PLN 17,947.35 gross** for one set of installed parts, a reduction of
**PLN 2,001.30 (10.0%)** against the [R2 estimate](cost-r2.csv). The
[order list](cost-r3.csv) prices 157 installed pieces on 47 lines, plus
one finishing lot. The [Luxonis OAK 4 D Wide](camera-and-wiring.md)
(OAK-4-D-W, PLN 5,024.99 base), three 48 V drives, THK ring and four
NMB bearings are included. This is a one-off purchasing estimate.
Confirm the variant, stock, finish and prices before ordering.

| Gross PLN | R2 base | R3 base | Saving |
| --- | ---: | ---: | ---: |
| Machined parts including stock and anodising | 10,680.12 | 8,620.47 | 2,059.65 |
| Purchased items including full packs | 8,035.93 | 8,029.28 | 6.65 |
| PA12 shell | 952.60 | 952.60 | 0.00 |
| Polyurethane bushes, sleeves and pads | 280.00 | 345.00 | −65.00 |
| **Parts** | **19,948.65** | **17,947.35** | **2,001.30** |

Only the **Head** rows of the [BOM](bom.csv) enter this comparison.
A separate PLN 650 allowance for delivery and import handling brings
the base order to PLN 18,597.35. The controller module, wiring, bench
equipment, design, documentation, assembly and testing are outside
both estimates.

| Matched scenario, gross PLN | R2 parts | R3 parts | Saving | R3 plus delivery and import |
| --- | ---: | ---: | ---: | ---: |
| Low | 15,550.66 | 14,255.26 | 1,295.40 | 14,575.26 |
| Base | 19,948.65 | 17,947.35 | 2,001.30 | 18,597.35 |
| High | 30,230.03 | 26,957.13 | 3,272.90 | 28,107.13 |

## What to quote

Request one lot of 25 metal parts from 18 drawings, down from 41 parts
and 24 drawings. The [review sheets](drawings/Head-and-tray.pdf) and
[inspection notes](assembly.md) identify critical fits. Price the two
fork seats together, the turned registers after finish and the matched
shaft lengths explicitly. The time allowances below include programming,
setup, cutting and inspection for the **whole quantity** on each drawing.

| Change | R2 hours | R3 hours | Basis |
| --- | ---: | ---: | --- |
| Dog, bumpers, keepers, shims, tie and rods | 5.30 | 0 | Shoulder stops, plain washers, recessed motor screws, keyed saddles and stock studs |
| Bridge | 1.50 | 1.20 | Four top recesses, through holes from below |
| Two forks | 3.20 | 2.10 | Common 6 mm stock, profile as a pair, finish bearing seats together |
| Two saddles | 2.30 | 1.65 | One flat profile with four spotfaces per piece, two edge taps |
| Hub | 1.70 | 0.90 | Flat turned disc with reamed pin holes |
| Seat, motor plate, rim and ring | 5.30 | 5.70 | Six extra minutes per drawing for the registers and inspection |
| Lug beam | 1.70 | 1.50 | Two flat tapped ends without projecting lands |
| Ball spacers | 0.75 | 0.95 | Four identical pieces cut from one bar, including deburring and bore checks |
| Other metal drawings | 15.45 | 15.45 | Retain R2 allowances, including the deck and cross |
| **Total** | **37.20** | **29.45** | Net stock drops from PLN 511 to PLN 464 solely from deleted parts |

If the bridge, fork, saddle, hub and lug beam each take their full R2
time, with all additional operations charged, the base saving falls to
**PLN 1,213.49**. At PLN 258.30 gross per extra
shop hour the projected saving is spent after 7.75 additional hours.
With the other R3 prices fixed, **PLN 10,621.77 gross** for all finished
metal parts is the break-even quote against the R2 base estimate.

## Price inputs and reproduction

[The calculator](cost.py) uses the frozen R2 prices and tax basis to
isolate the design change. Run `python cost.py` in this directory to
check the order against the BOM. Use `python cost.py --write` after
updating the inputs. Each price column is the gross **line total** in
PLN, rounded to grosz. Blank pack sizes denote fabrication. R2 allocated
anodising across parts. R3 lists it once at the bottom of the file.

- Net shop rates are PLN 170 / 210 / 270 per hour, hours scale by
  0.8 / 1 / 1.3, stock by 0.8 / 1 / 1.35 and anodising costs PLN
  200 / 360 / 620 net per lot. Apply the R2 factor of 1.23 once.
  Delivery and import allowances are PLN 320 / 650 / 1,150.
- Carry forward each common purchased line at its R2 price per pack,
  rounding the order up to complete packs. Retain the shell and pad
  allowances. Budget PLN 45 per stop sleeve and PLN 75 per flanged
  blind bush gross, with the R2 polyurethane factors 0.7 / 1 / 1.6.
- The [ISO 7379 screw](https://www.ebmia.pl/sruby-pasowane-iso-7379-stal/150748-sruba-pasowana-iso-7379-5-m4-16-stal.html)
  was listed at PLN 20.76 without stock. Three at the
  [PLN 44.32 reference](https://air-com.pl/p/sruba-pasowana-iso-7379-5x16-mm-m4-stal-blyszczaca-czarna-129%2C63350%2C1999242)
  add PLN 70.68 to base. The [4 × 12 dowel](https://air-com.pl/p/kolek-walcowy-din-6325iso-8734-4x12-mm-stal-hartowana-i-szlifowana%2C63355%2C2000149)
  is PLN 1.86. For one [five-pack of M3 studs](https://www.rc-race-shop.de/en/revtec/gf-0160-002-revtec-threaded-rod-m3x30-galvanised-5-pcs)
  use EUR 2.15 divided by 1.19, then the R2 assumptions of PLN 4.4504
  per EUR and the 1.23 gross factor. Verify grade and thread depth.
  Allow 40% extra for pins and studs in the high case.
- The M3 washers, M3×25 and M4×10 socket screws are allowances of
  PLN 4, 9 and 8 gross per ten, scaled by 0.85 / 1 / 1.4.
  References include size examples and rate guides. Obtain supplier
  quotes for the specified materials, tolerances and small quantities.
