"""One installed R4 head. Compare gross cash outlay using the R3 lots and rates."""

import argparse
import csv
import io
from collections import Counter
from decimal import Decimal as D

from model import HERE, build

# isort: split
# model makes the R3 pricing helpers available.
import cost

# Whole batch per design: pieces, shop hours, stock net PLN. See README for operations.
METAL = {
    "R4-Bridge": (1, "2.35", 62),
    "R4-Post": (2, "1.80", 48),
    "R4-Gimbal": (1, "2.10", 42),
    "R4-Housing": (1, "3.60", 58),
    "R4-Journal": (1, "1.60", 28),
    "R4-Keeper": (1, "0.55", 5),
    "R4-Reaction": (1, "1.65", 22),
    "R4-Bar": (1, "2.00", 26),
    "R4-Sleeve": (8, "1.25", 8),
}
# Unit budget allowances in gross PLN. References identify geometry, not offers.
ALLOWANCE = {
    "6710": (
        75,
        150,
        300,
        "https://www.smbbearings.com/firebrick/ckeditor/plugins/upload/Uploads/Documents/bearingpdfs/6710-thin-section-bearing-50x62x6mm.pdf",
    ),
    "Shoulder-6x8-M5": (
        15,
        25,
        45,
        "https://www.vital-parts.co.uk/socket-shoulder-bolts-iso-7379/38778-sho7379-60-m5-8-129",
    ),
    "Spacer-3.2x7x8": (2, 4, 8, ""),
}


def bill(items):
    counts = Counter()
    weight = Counter()
    for item in items:
        if item.part == "Output":
            assert item.body.mass == 0
            continue
        if item.part == "igubal-Ball":
            weight["KBRM-03"] += item.body.mass
            continue
        counts[item.part] += 1
        weight[item.part] += item.body.mass
    assert abs(sum(weight.values()) - sum(i.body.mass for i in items)) < 1e-10
    assert counts["KBRM-03"] == sum(i.part == "igubal-Ball" for i in items) == 4
    return counts, weight


def prices(code, qty, baseline):
    if code in METAL:
        count, hours, stock = METAL[code]
        if qty != count:
            raise ValueError(f"Reprice {code} for {qty} pieces")
        amounts = [
            (D(hours) * time * rate + stock * factor) * cost.VAT
            for rate, time, factor, _ in cost.SHOP
        ]
        return qty, "", hours, stock, *amounts, ""
    if code in ALLOWANCE:
        *amounts, url = ALLOWANCE[code]
        return qty, 1, "", "", *(D(qty * a) for a in amounts), url
    # Carry the full old jaw allowance to avoid crediting unquoted print savings.
    return cost.price("Neck-Jaw" if code == "R4-Chin" else code, qty, baseline)


def metal(rows):
    return [r for r in rows if r["hours"] or r["part"] == "Anodising lot"]


def calculate(items):
    counts, weight = bill(items)
    old = cost.read((HERE.parent / "cost-r3.csv").read_text(encoding="utf-8"))
    baseline = {row["part"]: row for row in old}
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow([*old[0], "installed_g"])
    for part, qty in sorted(counts.items()):
        ordered, pack, hours, stock, *amounts, ref = prices(part, qty, baseline)
        writer.writerow(
            [
                part,
                qty,
                ordered,
                pack,
                hours,
                stock,
                *map(cost.money, amounts),
                ref,
                f"{weight[part] * 1000:.3f}",
            ]
        )
    writer.writerow([*baseline["Anodising lot"].values(), ""])
    rows = cost.read(data.getvalue())
    now = {row["part"]: row for row in rows}
    for key, n in (("OAK-4-D-Wide", 1), ("DM-J3507-2EC (48 V)", 3)):
        assert counts[key] == n
        assert all(now[key][k] == baseline[key][k] for k in cost.SCENARIOS)
    assert cost.totals(old)[1] == D("17947.35") and cost.totals(metal(old))[1] == D(
        "8620.47"
    )
    for title, lines in (("R3", old), ("R4", rows)):
        cnc = [row for row in lines if row["hours"]]
        hours = sum(D(r["hours"]) for r in cnc)
        print(
            title,
            "pieces",
            sum(int(r["quantity"] or 0) for r in lines),
            "metal",
            sum(int(r["quantity"]) for r in cnc),
            "designs",
            len(cnc),
            "hours",
            hours,
            "labour",
            hours * cost.SHOP[1][0] * cost.VAT,
            "stock net",
            sum(D(r["stock_net_pln"]) for r in cnc),
        )
        print(
            "Metal incl. finish", cost.totals(metal(lines)), "parts", cost.totals(lines)
        )
    for label, before, after in [
        ("metal", metal(old), metal(rows)),
        ("parts", old, rows),
    ]:
        saving = cost.totals(before)[1] - cost.totals(after)[1]
        print(
            label,
            "saving",
            saving,
            "extra shop hours at break-even",
            cost.money(saving / (cost.SHOP[1][0] * cost.VAT)),
        )
    return data.getvalue()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    path = HERE / "cost-r4.csv"
    output = calculate(build())
    if cli.parse_args().write:
        path.write_text(output, encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == output, "Regenerate cost-r4.csv"
