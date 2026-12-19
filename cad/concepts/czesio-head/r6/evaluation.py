"""Reproduce the R5 load cases and budget with the installed R6 part quantities."""

import argparse
import csv
import io
from decimal import Decimal as D

import numpy as np

import face
import layout as g

# isort: split
import cost
import model
import performance
import pricing


def loads(items):
    bodies = model.bodies(items)
    for group, body in bodies.items():
        print(group, round(body.mass, 6), body.centre)
    installed = model.loads.combine(
        [
            model.loads.located(body, model.placement(g.frames(0, 0, 0)[name]))
            for name, body in bodies.items()
        ]
    )
    print("Neutral centre", installed.centre)
    port = np.array([-28.89 + face.FORWARD, 18.38, 52.81 - g.r5.BAR_DROP])
    after = performance.report("R6", bodies, g, port=port)
    stream = io.StringIO()
    table = csv.writer(stream, lineterminator="\n")
    table.writerow(["metric", "unit", "R5", "R6", "difference"])
    with (g.r5.HERE / "comparison.csv").open() as reference:
        for row in csv.DictReader(reference):
            metric, unit = row["metric"], row["unit"]
            value = after.pop((metric, unit))
            before = float(row["R5"])
            table.writerow(
                [
                    metric,
                    unit,
                    row["R5"],
                    f"{value:.6f}",
                    f"{round(value, 6) - before:.6f}",
                ]
            )
    assert not after
    return stream.getvalue()


def bill(items):
    root = g.HERE.parent
    base = {r["part"]: r for r in cost.read((root / "r4/cost-r4.csv").read_text())}
    for r in cost.read((root / "cost-r3.csv").read_text()):
        base.setdefault(r["part"], {**r, "installed_g": ""})
    # Round up for the larger rectangular plate and saddle blanks.
    base["R4-Bridge"]["stock_net_pln"] = "78"
    base["Neck-Saddle"]["stock_net_pln"] = "40"
    # Per-lot time allowances include the two extra stop taps on the camera bar.
    process = {
        **pricing.PROCESS,
        "R6-Bridge": ("R4-Bridge", "1.45", "2.35"),
        "R6-Post": ("R4-Post", "1.35", "2.00"),
        "R6-Saddle": ("Neck-Saddle", "1.10", "1.75"),
        "R6-Bar": ("R4-Bar", "1.25", "2.10"),
    }
    base["R6-Chin"] = base["Neck-Jaw"]
    base["SHCS-M4x5"] = base["SHCS-M4x8"].copy()
    base["SHCS-M4x5"]["reference"] = ""
    cutting = pricing.profiles(items)
    for hybrid in (False, True):
        data = pricing.calculate(items, cutting, base, hybrid, process=process)
        rows = cost.read(data)
        metal = [
            r
            for r in rows
            if r["hours"]
            or r["part"] in ("R153002 sleeve blanks", "Laser lots", "Anodising lot")
        ]
        print(
            "Cut" if hybrid else "Milled",
            sum(int(r["quantity"] or 0) for r in rows),
            "parts",
            sum(D(r["hours"] or 0) for r in rows),
            "hours",
        )
        print("Metal", cost.totals(metal), "Total", cost.totals(rows))
        for code in ("DM-J3507-2EC (48 V)", "OAK-4-D-Wide"):
            assert pricing.amounts(
                next(r for r in rows if r["part"] == code)
            ) == pricing.amounts(base[code])
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    write = cli.parse_args().write
    parts = face.build()
    for filename, calculation in [("cost-r6.csv", bill), ("comparison.csv", loads)]:
        path = g.HERE / filename
        content = calculation(parts)
        if write:
            path.write_text(content)
        else:
            assert path.read_text() == content
