# Czesio head films

The saved Blender scene and films show R2. The CAD exporter now reads
the [R3 assembly](../README.md) with its revised fasteners and linkage.

## Production plan

Make three silent, independently usable Blender films for a funding presentation.
Frame each shot in 16:9 at 24 fps. Keep the standing robot planted on both feet,
with arms lowered, torso fixed and no hoist. Move the camera and the head.
Use a dark studio, soft highlights on the anodised aluminium, the installed
shell colours and the silver OAK 4 D Wide with its tinted glass.

| Film | Camera and action | What to check |
| --- | --- | --- |
| 01 · Silhouette | Move from a full-length three-quarter view to the face. Let Czesio turn towards the viewer. | Both feet and the crown are visible together. The floor contact stays fixed. |
| 02 · Head motion | Show yaw, pitch and roll separately against the shoulders, then combine the three axes. | Return to neutral between axes. Use the bench envelope of ±60° yaw, 15° up to 40° down and ±15° roll. |
| 03 · Neck mechanism | Move close to the yaw platform, show the cranks and rods from the side and compare both drives from behind. | Show the fixed base, rotating deck, equal crank travel for pitch and differential travel for roll. Keep the neck attached to the chest. |

## Work sequence

1. Extract the standing geometry from [Czesio with the head](../Czesio-Head.FCStd).
   Use the local supplier references for the camera and three neck drives.
   Keep the supplier meshes in local build files as described in the
   [hardware notice](../../../NOTICE.md#local-supplier-references).
2. Animate the rigid groups from [placement.py](../placement.py) and the
   [neck solver](../neck.py) at every frame. Verify both 53 mm rod spans,
   joint seating, crank angles and a stationary bridge through all three films.
3. Build an editable Blender scene, light the model and review framing at
   neutral, at the motion extremes and at each cut. Check that the view into
   the linkage makes the two modes of actuation easy to distinguish.
4. Render and encode the three films. Inspect the decoded results for
   duration, framing, continuity and detail. Save the Blender project,
   the clips and instructions for rebuilding from the CAD sources.

These are kinematic visualisations of the digital prototype. The timing is
for presentation and does not establish physical performance under load.

## Timeline and playback

Open the local `Czesio.blend` in Blender 5.2.2. The scene embeds the meshes,
studio environment and sampled transforms. Scrub in camera view or jump
between the eight shot markers. Each moving group has a keyed frame object
under **Chest datum**. Keep the fixed chassis at the origin. As in the
[FreeCAD motion views](../README.md#move-the-head), the neutral head lead
is hidden for motion.

| Output | Blender frames | Shot starts | Duration |
| --- | ---: | --- | ---: |
| [01-Silhouette.mp4](01-Silhouette.mp4) | 1–192 | 1 portrait | 8 s |
| [02-Motion.mp4](02-Motion.mp4) | 193–576 | 193 yaw, 313 pitch, 409 roll, 493 combined | 16 s |
| [03-Mechanism.mp4](03-Mechanism.mp4) | 577–864 | 577 turntable, 673 parallel cranks, 769 differential cranks | 12 s |

The last four seconds use three simultaneous views. **Presentation camera**
shows the rear between **Left linkage** and **Right linkage**. The motors
obscure the crank ends in the rear view alone. The film encoder assembles
the three views from matching Blender frame numbers.

## Render or resume

Run the following from this directory with Blender, Python, FFmpeg and
ffprobe on the path. Frames go into a local cache. Reuse that cache after
an interrupted render. Use a fresh cache when changing the scene.

```sh
python films.py --frames "$HOME/.cache/czesio-head-film/frames"
```

Select one film with `--film 03-Mechanism` or use `--encode-only` to encode
existing frames. The encoder checks frame count, frame rate and Full HD
resolution before replacing a film.

## Rebuild the scene

First [build the supplier detail head](../README.md#working-geometry-and-local-detail)
and follow the [FreeCAD Python setup](../README.md#reproduce-the-checks).
The following example uses the interpreter from that setup. The Blender
build replaces the local project. Save a separate copy of hand edits.

```sh
mesh="$HOME/.cache/czesio-head-film/mesh"
PYTHONPATH=/usr/lib/freecad/lib /tmp/neck-env/bin/python export_cad.py "$mesh"
PYTHONPATH=/usr/lib/freecad/lib /tmp/neck-env/bin/python motion.py "$mesh/motion.json"
blender --background --factory-startup --python-exit-code 1 --python studio.py -- "$mesh" Czesio.blend
```

The packed lighting environment is Blender's CC0 `studio.exr` by Greg Zaal.
The [hardware notice](../../../NOTICE.md) covers the original hardware
and markings. The scene reproduces the [camera finishes](../../../components/README.md#oak-4-d-wide)
with representative lens reflections and an example LED state.
