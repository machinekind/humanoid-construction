# Czesio on the Meec Tools workshop crane

[60° camera orbit](Czesio-orbit.webm) · [Full view](Czesio.png) · [Shoulder attachments](Suspension.png) · [Blender scene](Czesio.blend)

The scene and renders use Git LFS. Run `git lfs pull` in your clone to download them.

Open [Czesio.blend](Czesio.blend) in Blender 4.5 LTS. The **Czesio | 60° orbit**
scene opens at frame 72, which matches the full view. Play frames 1–144 to
preview the six-second camera move at 24 fps. Press **Ctrl+F12** to render
the 1080 × 1350 WebM video in `//renders/`.

For the 2160 × 2700 still, select **Czesio | Suspension test** and press **F12** to
render the full view in Cycles. The scene includes the geometry and all three
label textures. The **Cameras** collection also contains a shoulder close-up,
a front view and a rear view.

[Czesio](../cad/robots/Czesio.scasm) keeps the saved upright joint angles,
lowered arms, wiring and [markings](../cad/NOTICE.md#czesio-markings).
The robot faces 14° to the right of the boom axis. Both soles rest
on the floor. The cord passes through the right shoulder eyes and connects
to the left pair with snap hooks. Left and right are the robot's own.

## Reuse the crane

| Model | Controls and coordinates |
| --- | --- |
| [SolidCraft assembly](../cad/workshop/crane/Meec-013933.scasm) | In **Config Table**, select **Position 1** (shortest) through **Position 4** (longest). In **Parameters**, set `elevation` in degrees above horizontal. |
| [Blender collection](Czesio.blend) | Append the collection containing **Meec Tools 013933**. Rotate `Boom \| Tilt about Y` about local Y. The saved rotation is −15.92423°. The jack tracks the upper pin and the hook stays vertical. In the full scene the robot and cord follow the hook. |
| [glTF 2.0](Meec-013933.glb) | Standalone static crane with embedded textures and a lighter mesh. Units are metres. The glTF axes point forward (+X), up (+Y) and left (−Z). |

Place the origin on the floor under the centre of the rear crossmember.
SolidCraft uses millimetres and Blender uses metres. Both use +X along the reach,
+Y to the left and +Z up. In the saved pose the inner hook seat is at
(1236.80, 0, 1559.14) mm. The hook seat and floor origin serve as alignment points for other equipment.

## References and limits

The nameplate identifies Meec Tools **T31002CX-GS**, item **013933**.
The [Jula manual](https://assets.cdn.jula.com/v2/162392?lastmodified=20250819122351)
gives a deployed size of 1515 × 1050 × 1445 mm. The
[product listing](https://www.jula.pl/catalog/motoryzacja/artykuly-garazowe/urzadzenia-podnosnikowe/podnosniki-uniwersalne/zuraw-warsztatowy-013933/)
lists 1540 × 1040 × 1450 mm. The model uses the manual as the reference for
the frame. The casters, pump handle and raised boom extend beyond it.
`DrawingItem` refers to the [exploded drawing](https://assets.cdn.jula.com/v2/177704?lastmodified=20241102015803).

The [editable decal sheet](Meec-013933.svg) uses `photo_2026-12-16_18-01-54.jpg`,
`photo_2026-12-16_18-01-56.jpg` and `photo_2026-12-16_18-01-58.jpg` as visual
references. The Blender scene and glTF model embed PNG exports of the
`Rating-plate`, `Cylinder-label` and `Cylinder-warning` groups. The 146 × 60 mm
plate size and wrap positions are estimates. Fine strokes stand in for the
paragraphs of small print. The simplified warnings are for the visualization only.

The suspension follows `video_2026-12-16_18-02-00.mp4`. The section sizes,
pivot positions, cord lengths, knots and fittings are visual estimates.
The floor and backdrop are studio scenery. The scene models motion
geometrically and does not simulate loads, cord tension or collisions.
