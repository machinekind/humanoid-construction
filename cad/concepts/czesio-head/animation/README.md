# Czesio head films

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
