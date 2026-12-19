"""Prepare the manufactured R5 pieces for quoting and verify STEP round trips."""

import argparse
import csv
import io
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

import design
import geometry as g


def export(path):
    with (g.HERE / "cost-r5.csv").open() as order:
        codes = {
            row["part"]: int(row["quantity"])
            for row in csv.DictReader(order)
            if row["hours"] or row["part"] == "R5-Hood"
        }
    totals = Counter()
    manifest = io.StringIO()
    table = csv.writer(manifest, lineterminator="\n")
    table.writerow(["part", "model", "quantity", "filename", "solid_mm3"])
    directory = tempfile.TemporaryDirectory()
    with (
        directory as folder,
        zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as archive,
    ):
        for i in design.build():
            if i.part not in codes:
                continue
            # Keep both hands for the crank dowels, stop bores and saddle features.
            copies = codes[i.part] if i.part in ("Neck-Spacer", "R4-Sleeve") else 1
            if copies > 1 and totals[i.part]:
                continue
            name = f"{i.part}_{i.name}.step"
            location = Path(folder) / name
            i.shape.exportStep(str(location))
            s = design.Part.read(str(location))
            assert s.isValid() and len(s.Solids) == len(i.shape.Solids) == 1, name
            np.testing.assert_allclose(s.Volume, i.shape.Volume, rtol=1e-6)
            assert s.CenterOfGravity.isEqual(i.shape.CenterOfGravity, 1e-5), name
            table.writerow([i.part, i.name, copies, name, f"{s.Volume:.4f}"])
            archive.write(location, name)
            totals[i.part] += copies
        assert totals == codes
        archive.writestr("parts.csv", manifest.getvalue())
        archive.writestr(
            "README.md",
            """# Czesio R5 quotation geometry

Nominal solids in millimetres. Use parts.csv for quantity and handed features.
Price 26 metal pieces and one PA12 hood. Both posts have the same outer profile
and mirrored stepped seats. Keep the rearward pitch stop offset on both sides.
Repeated pivot sleeves and ball spacers each use one representative solid.

For review and quotation only. Taps are nominal cylinders. Do not use the thread
envelopes as drill sizes. Determine tolerances after finishing, cutter relief,
locating fits, blank allowances and edge breaks before cutting. Verify stop
positions and the thin socket spacers on a gauge. These files omit commercial
hardware and have local group coordinates. Use the FreeCAD assembly for motion.
""",
        )
    print(sum(totals.values()), "manufactured pieces", len(totals), "order codes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    export(parser.parse_args().archive)
