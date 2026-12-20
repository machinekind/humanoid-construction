"""Price one installed Head in gross PLN on the frozen R2 purchasing basis."""

import argparse
import csv
import io
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIOS = ("low_pln", "base_pln", "high_pln")
# Shop rate, time multiplier, stock multiplier, one anodising lot (net).
SHOP = (
    (170, D("0.8"), D("0.8"), 200),
    (210, D(1), D(1), 360),
    (270, D("1.3"), D("1.35"), 620),
)
VAT = D("1.23")
# Hours for the complete quantity on each drawing, including setup and inspection.
HOURS = {
    "Neck-Bridge": "1.2",
    "Neck-Yoke": "1.5",
    "Neck-Spacer": "0.95",
    "Neck-Fork": "2.1",
    "Neck-Saddle": "1.65",
    "Neck-Hub": "0.9",
    "Neck-MotorPlate": "1.2",
    "Neck-Seat": "1.5",
    "Neck-Ring": "1.3",
    "Neck-Rim": "1.7",
}
# Pack size, gross price per pack in each scenario, product or size reference.
STUD = D("2.15") * D("4.4504") * VAT / D("1.19")
NEW = {
    "Stud-M3x30": (
        5,
        (STUD, STUD, STUD * D("1.4")),
        "https://www.rc-race-shop.de/en/revtec/gf-0160-002-revtec-threaded-rod-m3x30-galvanised-5-pcs",
    ),
    "Pin-4x12": (
        1,
        ("1.86", "1.86", "2.60"),
        "https://air-com.pl/p/kolek-walcowy-din-6325iso-8734-4x12-mm-stal-hartowana-i-szlifowana%2C63355%2C2000149",
    ),
    "Shoulder-5x16-M4": (
        1,
        ("20.76", "20.76", "44.32"),
        "https://www.ebmia.pl/sruby-pasowane-iso-7379-stal/150748-sruba-pasowana-iso-7379-5-m4-16-stal.html",
    ),
    "Washer-M3": (
        10,
        ("3.40", "4", "5.60"),
        "https://www.ettinger.de/en/product-datasheet/9f2277cedfaf6ee829adb6c8b8bd02fb/create",
    ),
    "SHCS-M3x25": (10, ("7.65", "9", "12.60"), ""),
    "SHCS-M4x10": (10, ("6.80", "8", "11.20"), ""),
}


def money(n):
    return str(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def price(part, qty, baseline):
    """Return ordered pieces, pack, batch hours, stock, three lot costs and reference."""
    if part in NEW:
        pack, prices, ref = NEW[part]
        packs = (qty + pack - 1) // pack
        return packs * pack, pack, "", "", *(packs * D(p) for p in prices), ref
    old = baseline[part]
    ref = old["reference"]
    hours, stock = HOURS.get(part, old["hours"]), old["stock_net_pln"]
    if hours:
        batch = 4 if part == "Neck-Spacer" else int(old["quantity"])
        assert qty == batch, f"Re-estimate machining batch for {part}"
        prices = [
            (D(hours) * rate * time + D(stock) * material) * VAT
            for rate, time, material, _ in SHOP
        ]
        return qty, "", hours, stock, *prices, ref
    pack = int(old["pack"] or 1)
    ordered = ((qty + pack - 1) // pack) * pack
    if part == "Neck-Coupler":
        prices = [qty * 75 * D(scale) for scale in ("0.70", "1", "1.60")]
    else:
        prices = [D(old[k]) * ordered / int(old["ordered"]) for k in SCENARIOS]
    return ordered, old["pack"], "", "", *prices, ref


def read(table):
    return list(csv.DictReader(io.StringIO(table)))


def totals(rows):
    return tuple(sum(D(row[k]) for row in rows) for k in SCENARIOS)


def calculate(bom):
    baseline = read((HERE / "cost-r2.csv").read_text(encoding="utf-8"))
    old = {r["part"]: r for r in baseline}
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(baseline[0])
    for row in read(bom):
        if row["module"] != "Head":
            continue
        part, qty = row["part"], int(row["quantity"])
        ordered, pack, hours, stock, *prices, ref = price(part, qty, old)
        writer.writerow(
            [part, qty, ordered, pack, hours, stock, *map(money, prices), ref]
        )
    writer.writerow(
        ["Anodising lot", "", 1, "", "", "", *(money(s[3] * VAT) for s in SHOP), ""]
    )
    table = out.getvalue()
    current = read(table)
    (camera,) = (r for r in current if r["part"] == "OAK-4-D-Wide")
    assert camera == old["OAK-4-D-Wide"]
    for key, before, now in zip(
        SCENARIOS, totals(baseline), totals(current), strict=True
    ):
        print(
            f"{key}: R2 {before}, R3 {now}, saving {before - now} ({1 - now / before:.1%})"
        )
    return table


def check(bom, *, write=False):
    path = HERE / "cost-r3.csv"
    table = calculate(bom)
    if write:
        path.write_text(table, encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == table, "Regenerate cost-r3.csv"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    check((HERE / "bom.csv").read_text(encoding="utf-8"), write=cli.parse_args().write)
