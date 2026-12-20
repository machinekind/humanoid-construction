"""Price the CAD quantities in gross PLN under two fabrication routes."""

import argparse
import csv
import io
from decimal import Decimal as D

import design
import geometry as g

# isort: split
import cost
import order

# Donor design, rough-cut route, fully machined route. Hours per batch.
# The stop thread and matched pitch pin positions add inspection on both routes.
PROCESS = {
    "R5-Bridge": ("R4-Bridge", "1.45", "2.35"),
    "Neck-Saddle": ("Neck-Saddle", "1.00", "1.65"),
    "R5-Post": ("R4-Post", "1.35", "2.00"),
    "R5-Reaction": ("R4-Reaction", "1.00", "1.65"),
    "R5-Bar": ("R4-Bar", "1.15", "2.00"),
    "R4-Keeper": ("R4-Keeper", ".25", ".55"),
    "R5-Crank": ("Neck-Crank", "2.20", "2.20"),
    "R5-Housing": ("R4-Housing", "3.75", "3.75"),
    "R4-Sleeve": ("R4-Sleeve", ".75", "1.25"),
}
# Whole order or single piece, not an offer. The one-piece hood carries a new
# lot allowance, with the R4 print estimate tested as a separate fallback.
BUY = {
    "R5-Hood": (1, 220, 375, 660, "https://3d-druck.in-circuit.de/"),
    "Spacer-3.2x7x2": (4, 8, 16, 32, ""),
    "Spacer-3.5x5x17": (1, 7, 14, 30, ""),
}
LASER = "https://cnc.co.pl/cennik/"
RINGS = "https://www.lmi-racing.com/Ersatzteile_24"
RATES = {1: ("3.12", ".10"), 5: ("11.70", ".30"), 6: ("14.56", ".33")}
PLATE = {
    "Bridge": 6,
    "LeftPost": 6,
    "RightPost": 6,
    "LeftSaddle": 6,
    "RightSaddle": 6,
    "Reaction": 6,
    "Bar": 5,
    "Keeper": 1,
}


def profiles(items):
    result = {k: [0, 0.0] for k in RATES}
    for item in items:
        if item.name not in PLATE:
            continue
        row = result[PLATE[item.name]]
        # Measure plane outlines on the largest flat face. Ignore all tapped,
        # seated and small drilled features, including the saddle register.
        face = max(item.shape.Faces, key=lambda f: f.Area)
        for wire in face.Wires:
            if wire.isSame(face.OuterWire) or (
                wire.Length > 50 and "Saddle" not in item.name
            ):
                row[0] += 1
                row[1] += wire.Length
    totals = []
    for thickness, (starts, mm) in result.items():
        rate, pierce = map(D, RATES[thickness])
        net = max(D(50), 25 + rate * D(str(mm)) / 1000 + starts * pierce)
        print(
            thickness,
            "mm",
            starts,
            "contours",
            round(mm, 1),
            "mm,",
            cost.money(net),
            "net",
        )
        totals.append(net)
    return sum(totals)


def amounts(row):
    return [D(row[k]) for k in cost.SCENARIOS]


def calculate(items, cutting, baseline, hybrid, original=False, *, process=PROCESS):
    counts, grams = order.bill(items)
    table = io.StringIO()
    out = csv.writer(table, lineterminator="\n")
    out.writerow(list(next(iter(baseline.values())).keys()))
    codes = {**process}
    if original:
        codes = {v[0]: (v[0], v[1], v[2]) for v in process.values()}
        codes["R4-Post"] = ("R4-Post", "1.15", "1.80")
        codes["R4-Housing"] = ("R4-Housing", "3.60", "3.60")
    for code, qty in sorted(counts.items()):
        ordered = qty
        pack = hours = stock = ref = ""
        if code in codes:
            donor, rough, solid = codes[code]
            old = baseline[donor]
            assert int(old["quantity"]) == qty
            hours = rough if hybrid else solid
            stock = 0 if hybrid and code == "R4-Sleeve" else int(old["stock_net_pln"])
            prices = [
                (D(hours) * time * rate + stock * factor) * cost.VAT
                for rate, time, factor, _ in cost.SHOP
            ]
        elif code in BUY:
            n, *prices, ref = BUY[code]
            assert n == qty
            prices = list(map(D, prices))
        else:
            old = baseline[code]
            if old["hours"] or qty == int(old["quantity"]):
                assert qty == int(old["quantity"])
                ordered, pack, hours, stock, ref = [
                    old[k]
                    for k in ("ordered", "pack", "hours", "stock_net_pln", "reference")
                ]
                prices = amounts(old)
            else:
                ordered, pack, hours, stock, *prices, ref = cost.price(
                    code, qty, baseline
                )
        out.writerow(
            [
                code,
                qty,
                ordered,
                pack,
                hours,
                stock,
                *map(cost.money, prices),
                ref,
                f"{grams[code] * 1000:.3f}",
            ]
        )
    if hybrid:
        rings = 3 * D("4.49") / D("1.19") * D("4.4504") * cost.VAT

        def lot(code, amount, qty, pack, ref):
            out.writerow(
                [
                    code,
                    "",
                    qty,
                    pack,
                    "",
                    "",
                    *[cost.money(amount * s) for s in map(D, ("1", "1", "1.4"))],
                    ref,
                    "",
                ]
            )

        lot("R153002 sleeve blanks", rings, 12, 4, RINGS)
        lot("Laser lots", cutting * cost.VAT, 3, "", LASER)
    out.writerow(list(baseline["Anodising lot"].values()))
    return table.getvalue()


def report():
    path = g.HERE.parent
    base = cost.read((path / "r4/cost-r4.csv").read_text())
    old = {r["part"]: r for r in base}
    r3 = cost.read((path / "cost-r3.csv").read_text())
    old.update(
        {r["part"]: {**r, "installed_g": ""} for r in r3 if r["part"] not in old}
    )
    cases = {"R4 as priced": base}
    for label, items, original in (
        ("R4", design.old.build(), True),
        ("R5", design.build(), False),
    ):
        cutting = profiles(items)
        for use_cut in (False, True):
            current = calculate(items, cutting, old, use_cut, original)
            rows = cost.read(current)
            cases[label + (" cut" if use_cut else " milled")] = rows
            if original and not use_cut:
                assert cost.totals(rows) == cost.totals(base)
            for code in ("DM-J3507-2EC (48 V)", "OAK-4-D-Wide"):
                assert amounts(next(r for r in rows if r["part"] == code)) == amounts(
                    old[code]
                )
    for name, rows in cases.items():
        metal = [
            r
            for r in rows
            if r["hours"]
            or r["part"] in ("R153002 sleeve blanks", "Laser lots", "Anodising lot")
        ]
        print(
            name,
            sum(int(r["quantity"] or 0) for r in rows),
            "parts",
            sum(D(r["hours"] or 0) for r in rows),
            "hours",
        )
        print("Metal", cost.totals(metal), "Total", cost.totals(rows))
    return current


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    path = g.HERE / "cost-r5.csv"
    data = report()
    if cli.parse_args().write:
        path.write_text(data)
    else:
        assert path.read_text() == data
