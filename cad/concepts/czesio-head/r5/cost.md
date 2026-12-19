# R5 one-head estimate

[Prototype](README.md) · [Priced quantities](cost-r5.csv) · [Calculation](pricing.py) · [Quotation solids](R5-quotation.zip)

## Separate the design saving from the purchase method

All prices are gross PLN for one order. The [R3 reference](../cost.md)
and [R4 order](../r4/cost-r4.csv) supply the same pack prices, VAT, shop
rates and finishing assumptions. The OAK 4 D Wide costs 5,024.99 and the
three 48 V DM-J3507-2EC units cost 1,611.29 together in every base case.
The motor line inherits a family reference from R3. Specify 48 V on the
order and verify the actual unit before accepting a quote.

| Order | Shop hours | Finished metal | Other parts | Parts total |
| --- | ---: | ---: | ---: | ---: |
| R3 as costed | 29.45 | 8,620.47 | 9,326.88 | 17,947.35 |
| R4 as costed | 22.60 | 6,745.35 | 8,420.85 | 15,166.20 |
| R4 with cut blanks | 18.10 | 5,839.73 | 8,420.85 | 14,260.58 |
| R5 fully machined | 22.95 | 6,835.76 | 7,865.25 | 14,701.01 |
| **R5 with cut blanks** | **18.45** | **5,933.91** | **7,865.25** | **13,799.16** |

Of the 1,367.04 saved against the R4 order, 905.62 is available by
changing the R4 process alone. On that same process R5 saves 461.42.
Other parts fall by 555.60, mainly through the new cover. Finished
metal **increases by 94.18** because R5 adds stop features and inspection.
Keeping both orders fully machined saves only 465.19 overall. The R5
estimate includes the three nominal stops. R4 lacks them. Neither
order includes the required independent catch.

The R5 base case saves 4,148.19 against R3. Adding the same 650 delivery
and import allowance puts R5 at 14,449.16. Exclude assembly labour,
controllers, wiring, bench equipment, design and testing from all rows.
These are budget estimates. Obtain quotations before committing to a process.

## Quote the operations

The [STEP archive](R5-quotation.zip) contains a manifest and one solid
per hand or repeated geometry. The [exporter](exchange.py) reimports each
file, checks validity, solid count, volume, centre and total quantity.
Price 26 metal pieces under 13 codes, plus one PA12 print. The STEP
files describe finished nominal surfaces. The shop must add finishing
allowance and specify fits, drill sizes, edge relief and coating masks.

| Batch | Pieces | Cut route, h | Fully machined, h | Operations to quote |
| --- | ---: | ---: | ---: | --- |
| Bridge | 1 | 1.45 | 2.35 | Finish rail datums, keyed pads, holes and recesses |
| Saddles | 2 | 1.00 | 1.65 | Finish register, edges, holes and screw seats |
| Posts | 2 | 1.35 | 2.00 | Match stepped bearing seats and gauge both pitch stop positions |
| Reaction plate | 1 | 1.00 | 1.65 | Finish bushes, edge taps and both roll stop faces |
| Camera bar | 1 | 1.15 | 2.00 | Face mounting pads, spotface, drill and tap |
| Keeper | 1 | 0.25 | 0.55 | Face and deburr, inspect thickness and runout |
| Pivot sleeves | 8 | 0.75 | 1.25 | Finish, match and gauge the set |
| Cranks | 2 | 2.20 | 2.20 | Mill both hands, registers, dowels and screw seats |
| Yaw housing | 1 | 3.75 | 3.75 | Coaxial seats, legs, pivot ears and blind stop thread |
| Pitch ring | 1 | 2.10 | 2.10 | Profile, two opposed bore setups |
| Journal | 1 | 1.60 | 1.60 | Turn, drill and inspect the cup |
| Hub and ball spacers | 5 | 1.85 | 1.85 | Retain R3 operations |

Hours are estimates per batch including setups. The cut route counts
laser processing as a separate charge. It also retains stock allowances
for the plate lots. The base shop rate is PLN 210 net per hour with 23%
VAT. The anodising allowance is PLN 442.80 gross.

The [laser tariff](https://cnc.co.pl/cennik/) is applied separately to
1, 5 and 6 mm aluminium. Approximate each path from the largest planar
face and its large windows. Finish the precision features after cutting.
For thickness $t$, length $L_t$ in metres and $n_t$ starts, use
$\max(50,25+r_tL_t+p_t n_t)$ net. The allowance excludes nesting
optimisation, scrap penalties and extra operations for distortion.

| Thickness, mm | Length, m | Starts | PLN/m | PLN/start | Net PLN |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.2664 | 2 | 3.12 | 0.10 | 50.00 |
| 5 | 0.5524 | 4 | 11.70 | 0.30 | 50.00 |
| 6 | 2.8462 | 9 | 14.56 | 0.33 | 69.41 |

The three lots cost 208.38 gross. Allow 61.96 gross for three packs
of four [R153002 blanks](https://www.lmi-racing.com/Ersatzteile_24) at
EUR 4.49 per pack, converting German to Polish VAT at 4.4504 PLN/EUR.
Eight are installed. The four spares allow selection and machining loss.
Verify material, face flatness and cost of finishing these small rings.
If this fails, use the bar-machined sleeves from the other route.

## Sensitivity

| R5 with cut blanks | Low | Base | High |
| --- | ---: | ---: | ---: |
| Finished metal | 3,966.74 | 5,933.91 | 9,720.89 |
| Whole order | 11,406.02 | 13,799.16 | 20,734.71 |

The range uses the [R3 scenarios](../cost.py) with new allowances in
[pricing.py](pricing.py). These are scenarios without assigned probabilities.
The PA12 hood has a provisional lot cost of 220 / 375 / 660 gross.
The 14,000 parts goal allows a hood up to 575.84 with other lines fixed.
At 258.30 gross per additional hour, only 0.78 extra shop hours consume
the same margin. The 18 h goal is missed by 0.45 h. To reach the 5,500
metal ceiling at these rates requires another 433.91, equivalent to
1.68 h. First request separate quotes for the housing seats, matched
posts, pivot sleeves and hood. Include the stop inspection in the bids.
