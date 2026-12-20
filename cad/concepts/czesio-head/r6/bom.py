"""Reconcile the R6 purchase schedule with the saved FreeCAD assembly."""

import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import FreeCAD as App
import Part  # noqa: F401 - register Part features before opening the document

HERE = Path(__file__).resolve().parent
LOTS = {
    "R153002 sleeve blanks": ("Sleeves", "blanks"),
    "Laser lots": ("Aluminium", "lots"),
    "Anodising lot": ("Aluminium", "lots"),
}
NOTES = {
    "DM-J3507-2EC (48 V)": "Family price only. Confirm a quote for the 48 V variant.",
    "6710": "Dimensional reference. Budget allowance per bearing.",
    "Shoulder-6x8-M5": "Dimensional reference. Budget allowance per screw.",
    "Pin-3x7": "Motor drawing for fit only. Pack price estimated.",
    "R6-Chin": "Print allowance based on the minimum print and dye charges.",
    "SHCS-M4x5": "Pack price based on M4x8.",
    "R4-Sleeve": "Finishing only. Blanks are charged separately.",
    "R153002 sleeve blanks": "Eight blanks plus four for selection. Verify material.",
    "Laser lots": "Separate aluminium cutting charges for 1, 5 and 6 mm stock.",
    "Anodising lot": "One finishing charge for the aluminium parts.",
}
CATEGORIES = {
    "OAK-4-D-Wide": "Camera",
    "DM-J3507-2EC (48 V)": "Drives",
    "6710": "Bearings and joints",
    "NMB-L-1260ZZ": "Bearings and joints",
    "KBRM-03": "Bearings and joints",
    "Neck-Spacer": "Sleeves",
    "R4-Sleeve": "Sleeves",
    "Neck-Coupler": "PU",
    "Neck-Crown": "PA12",
    "Neck-LeftTemple": "PA12",
    "Neck-RightTemple": "PA12",
    "R6-Chin": "PA12",
}


def measurements(shape):
    """Report the local envelope with sorted sides so orthogonal copies agree."""
    box = shape.optimalBoundingBox(False)
    sides = sorted([box.XLength, box.YLength, box.ZLength], reverse=True)
    return *(round(x, 3) for x in sides), round(shape.Volume / 1000, 4)


def schedule(doc, prices):
    items = defaultdict(list)
    for group in doc.RootObjects:
        if group.TypeId == "App::Part":
            for obj in group.Group:
                items[obj.OrderCode].append(obj)

    # The motor outputs and the four socket balls have their own motion frames.
    outputs = items.pop("Output")
    balls = items.pop("igubal-Ball")
    assert len(outputs) == len(items["DM-J3507-2EC (48 V)"]) == 3
    assert all(o.EstimatedGrams == 0 for o in outputs)
    assert len(balls) == len(items["KBRM-03"]) == 4
    assert {r["part"] for r in prices} == items.keys() | LOTS.keys()
    assert len(prices) == len(items) + len(LOTS)

    for row in prices:
        code = row["part"]
        ordered = int(row["ordered"])
        pack = int(row["pack"] or 1)
        assert ordered % pack == 0, code
        dims = ("",) * 4
        if code in LOTS:
            category, unit = LOTS[code]
            assert not row["quantity"] and not row["installed_g"], code
        else:
            group = items[code]
            n = len(group)
            assert n == int(row["quantity"]) and ordered - pack < n <= ordered, code
            grams = sum(obj.EstimatedGrams for obj in group)
            if code == "KBRM-03":
                grams += sum(obj.EstimatedGrams for obj in balls)
            assert f"{grams:.3f}" == row["installed_g"], code
            category = CATEGORIES.get(code, "Aluminium" if row["hours"] else "Hardware")
            unit = "pieces"
            if row["hours"] or category in ("PU", "PA12"):
                # Handed pairs can have different hole locations.
                dims = measurements(group[0].Shape)
                assert all(measurements(o.Shape) == dims for o in group), code

        yield {
            "category": category,
            "part": code,
            "installed": row["quantity"],
            "installed_g": row["installed_g"],
            "ordered": ordered,
            "order_unit": unit,
            "per_pack": row["pack"],
            "packs": ordered // pack if row["pack"] else "",
            "long_mm": dims[0],
            "middle_mm": dims[1],
            "short_mm": dims[2],
            "piece_cm3": dims[3],
            "batch_hours": row["hours"],
            "stock_net_pln": row["stock_net_pln"],
            **{f"{s}_gross_pln": row[f"{s}_pln"] for s in ("low", "base", "high")},
            "pricing_note": NOTES.get(code, ""),
            "reference": row["reference"],
        }


def export(path):
    with (HERE / "cost-r6.csv").open() as source:
        prices = list(csv.DictReader(source))
    doc = App.openDocument(str(HERE / "Czesio-Head-R6.FCStd"))
    try:
        rows = list(schedule(doc, prices))
    finally:
        App.closeDocument(doc.Name)
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        len(rows) - len(LOTS),
        "codes,",
        sum(int(r["installed"] or 0) for r in rows),
        "pieces,",
        sum(Decimal(r["base_gross_pln"]) for r in rows),
        "PLN gross",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    export(cli.parse_args().output)
