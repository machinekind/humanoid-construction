# Migration from RoboParty ROBOTO_ORIGIN V2.0

The models in this library were converted from RoboParty's SolidWorks and
STEP files. This page lists the imports that need attention and explains how
to check a model. The [hardware notice](NOTICE.md) gives the RoboParty
revision that we used.

## Notes on individual imports

- `Cal-Shoulder-1` and `Cal-Shoulder-2` come from one STEP file that
  contained both fixtures. Each keeps its position from that file.
- `Cable-Guide-Cover` has three bodies in one `Part`, as in its SolidWorks
  file.
- `RB000152_02`, `RB000153_02` and `RB000179_01` also contain open surfaces
  from the STEP export. They are in a hidden object, **Auxiliary STEP
  surfaces**, next to the solid.
- `Camera-Bracket` and `Chest-Bracket-V3` were converted from meshes, so
  flat triangles replace their curved faces. Take the dimensions of curved
  faces from the RoboParty files.
- `Battery-48V-15Ah` measures 140 × 140 × 115 mm, as in the kit BOM and the
  geometry of its SolidWorks file. The name of that file, `270x60x70电池`,
  gives an older size.

The appearance panels of the prototype are not in this library. RoboParty
publishes them as STL files in its [appearance archive](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_appearance).

## Checking the models

After a change, run the geometry check on your file from the repository
root. It opens the model, recomputes it and checks that the result is a valid
solid.

```sh
python3 tools/check_parts.py path/to/your-part.FCStd
```

The script finds the FreeCAD modules through `freecadcmd`, which must be on
your `PATH`. Without a file argument, the check covers the whole library.

`python3 tools/parts_index.py --check` reports a catalog that is out of date.

## Comparing a part with its original geometry

This comparison shows that an imported solid still matches its RoboParty
file. Check out [roboto_origin](https://github.com/Roboparty/roboto_origin)
at the revision in the [hardware notice](NOTICE.md) and set `V2` to its
`modules/rpo_hardware/V2.0` folder.

The checker reads STEP and STL files directly. SolidWorks files must be
converted first, using Python 3.13 with `olefile==0.47`,
[OpenSW at 45b4bc6](https://github.com/cehaho/OpenSW/tree/45b4bc675c8c0b0f7f803e159bed7c094b1c7f54)
and [sldprt-export at 31d3b5a](https://github.com/XRTC5/sldprt-export/tree/31d3b5a9b115d9cbfc19bbf10906fcc29e8e3c57).

```sh
python tools/prepare_solidworks.py --source "$V2" --output /tmp/roboto-transfer \
  --opensw /path/to/OpenSW --mesh-reader /path/to/sldprt-export
```

Then compare the models:

```sh
python tools/check_parts.py --source "$V2" --converted /tmp/roboto-transfer
```

The comparison looks only at the **Source geometry** feature of each model,
so features that you added later do not affect it. To compare selected
models, add their paths to the command.

`RB000155_01-mirror` is converted differently. Its SolidWorks file gave an
invalid face, so the converter uses the unmirrored design part, after
checking that the faces and vertices of both files agree. The checker mirrors
the result, `RB000155_01-mirror-master.step`, across the XY plane.
