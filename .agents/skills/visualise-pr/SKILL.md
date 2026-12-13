---
name: visualise-pr
description: Show a reviewing engineer what a pull request or project change does, in Machinekind's dark style. Use for engineering review panels, CAD comparisons and visual updates for publication.
---

# Visualise a pull request

A pull request illustration makes the review easier: engineers see
what changed from the base branch without opening the model. It is a
working document for the reviewer. It does not promote the change.

A panel has two goals, in this order:

1. **Tell the reviewing engineer correctly and clearly what the pull
   request changed.** Take every view, label and number from the two
   versions of the design, so the reviewer can check it. Show only what
   the reviewer needs in order to judge the change. A glance at the
   panel should be enough to understand it.
2. **Be beautiful.** Compose the panel with care in Machinekind's dark
   style.

Both goals matter. Where they pull apart, the first one wins. Keep the
change easy to see and adapt the style around it.

## Pair the panel with the pull request text

Reviewers read a panel together with the PR description or comment it
is posted in. Plan the two as one message. Assume the text will be there
unless the developer says otherwise.

- **The panel** shows what has to be seen: where the change is, the
  previous and proposed states and the effect on fit, motion or editing.
- **The text** holds what a reviewer may want to copy or look up: commit
  hashes, branch names, file paths, part numbers, long lists of parts,
  commands and links.

On the panel, name a part by what it is, such as "motor cover". Give
its number in the text, beside the same name.

Write the text before you compose a panel. Save it as `pr-text.md`
beside the panels and return it in your reply for the developer to post.

Write it as the description of the pull request: impersonal and in the
present tense, as in "The cover clears the shaft by 0.4 mm". Never use
the first person. Describe the design and leave out how you examined
it. Mention a check only if the reviewer has to repeat it, and then
give the command or the step.

Let the length follow the pull request. Say each thing the reviewer has
to judge once, in as few words as make it clear, and give a large pull
request the room it needs. Cut what would not change the reviewer's
decision: restatements, praise for the work and counts that only show
how much was checked.

## Explain each change

Read the diff alongside the PR description. Compare the two versions of
each changed model as well, because the diff of a model file does not
show what moved. List every change you find.

Write the text from that list before choosing views. Lead with the
changes that the reviewer has to judge: those that affect fit, motion,
the build or what gets ordered. For each one, name the affected part
and say what the PR changes. When a change is made to many parts, say
how many and which they are, even where a panel shows only one of
them. Add the previous state and the reason where the reviewer needs
them. Sum up routine changes briefly. Check
each statement and number against the two versions first.

Then illustrate the text. Each panel or section shows one of its
statements, in the same order and with the same names for parts and
states. A statement that needs no picture stays in the text alone. If a
view shows something the text does not say, add it to the text or
remove the view.

Let the views carry the explanation. Label the previous and proposed
states and put comparable measurements on the drawing. Keep the words
on a panel few: a headline that states the result, a short explanation
under it and a caption on each view are usually enough. The explanation
says in plain words what the picture shows and what the PR changed
there. Write captions and labels as ordinary phrases, without middle
dots between fragments. Say what still needs verification. Add a second
heading only
where a panel shows two separate things, and do not phrase a heading as
a question. When sources disagree, show which reference the PR follows
and how the design changes.

## Choose what matters

Use the PR's actual base. Exclude changes inherited from earlier PRs.
`scripts/revisions.sh <base> <head> <dir>` checks out both versions side
by side, with the base at the commit where the PR branched off.

Work in two stages.

1. **Choose the topics before creating any graphics.** Use the current
   diff, the two versions of the design and the PR text to list the
   questions a reviewer needs a picture to answer. For each question,
   identify what the reviewer must see. Do not start with a preset
   topic list or panel count, including those from an earlier PR.
2. **Create the panels and review them together.** Group related
   questions on one panel when the answers are clear at a glance.
   Give unrelated topics their own panels. As you work, drop any panel
   that adds nothing beyond the text or the other panels. Add panels
   wherever a review question still lacks a clear visual answer.

Check the whole set against the questions before numbering the panels.
For a series, deliver each panel as a separate PNG.

When the changes sit in several places on one assembly, mark them on an
overview with numbered markers. Use the same numbers in the headings of
the details.

Lead with the change most likely to affect a design decision. Show one
representative example of a change repeated on many parts. Say on the
panel that it is an example and how many parts the change covers.
Keep distinct problems visible even when they affect the same part.
Leave housekeeping and purely textual changes in the PR description.

For a fix, look for the original symptom in the linked issue, review
notes or failing check. Trace the requirement to the relevant drawing,
build step, supplier model or test. Distinguish a disagreement between
sources from the change made by the PR.

What would an engineer inspect, measure or move to decide whether the
change works? Repeat that check under the same conditions on both
versions. Show the result against the requirement, with units and any
remaining error. If a check is still open, say what decision depends on it.

## Match the view to the change

Use the actual design data from each version. For CAD, render the geometry
with its matching linked parts. Use temporary copies for edits. When
you edit a model to demonstrate a behaviour, say in plain words what was
moved or changed for the picture, so that the reviewer does not take it
for part of the PR. A single annotated view can explain the result. Pair or
overlay views when useful.

Preserve the original colours, materials and markings of components in
renders and photographs. Carry part, instance and face colours through
CAD export and check the result against the source model. Pick out a
part with an outline, which leaves its colour visible.

For FreeCAD models, these scripts produce the views. Run one without
arguments to see its options.

- `freecadcmd scripts/export_scene.py --pass <document> <scene-dir>`
  exports the visible solids and surface models with their linked parts
  and saved colours.
- `uv run scripts/compare_scenes.py <base-scene> <head-scene>` lists the
  parts whose count, shape or position differs between two exports. Run
  it on the two versions to find every change to the model. Run it
  before and after a test edit to see which parts followed.
- `uv run scripts/render_scene.py <scene-dir> <out.png>` renders the
  scene from a chosen direction and can outline selected parts in a
  colour. It trims the image to the model and reports the pixel position
  of each part. Repeat the frame options it prints for the other version
  to match the views.
- `freecadcmd scripts/section.py --pass <document> <out.svg> point=X,Y,Z
  normal=X,Y,Z` cuts a section in millimetres. It hatches the area
  where two solids overlap and prints the volume they share. Between
  solids that come close without touching, it prints the narrowest gap
  and where it lies.

If the critical difference is hidden or too small to see in context,
add a close-up, section or diagram beside the model. Put measurements
on the features they describe: draw a gap or an offset as a dimension
line between the two faces, with its value. Explain the consequence in
the caption.

Crop each view to the feature and the parts that locate it. Give a view
the space that its information needs, and set small views side by side.

- **Fit.** Match viewpoint, scale and mounting datum. Section hidden
  interfaces. Hatch only confirmed intersections or dimension the gap.
  Compare an offset with the clearance available for it. If only some
  of several similar interfaces clash, show a clear one alongside and
  give the overlap for each affected one.
- **Alignment and profiles.** Overlay centres, axes or outlines in a
  common frame. Name the datum and dimension the difference. Label the
  source and revision of each outline.
- **Orientation.** Show axes against a fixed reference. For a change to
  the opening view, show each saved viewpoint and label the camera change.
- **Constraints.** Mark the grounded part, highlight the groups with no
  path to it and show where the connection changes. Say how many links
  are affected out of the total checked.
- **Motion and editing.** Apply the same edit to both models and show
  which parts follow. Use a dependency diagram for relationships hidden
  in the resting pose. For a drawing dimension, mark the edge it measures
  and show whether the value follows an edit to that edge.
- **Components.** Use a close-up or exploded view to expose mating faces.
  Distinguish simplified models from supplier geometry. If an envelope
  appears to clash, check the same section with the supplier part when
  available. Show unmounted references separately from installed parts.
- **Quantities.** Compare installed occurrences by part ID in the two
  assembly trees. Where relevant, line up the counts from drawings,
  parts lists and kits for each part. State what each count covers.
  Separate spares and references from installed parts. Distinguish
  missing entries from zero. Mark missing and duplicated parts on the
  model itself.

## Machinekind dark style

Read [Machinekind dark style](references/machinekind-style.md) before
composing a panel. It holds the colours, type, layout and signature
rules. This style is the default for every panel. Adapt a rule only
where it would make the change harder to see.

Build the panel from `assets/panel.html` and `assets/panel.css`. They
set up the style at the width of a pull request comment: heading, paired
views with leaders and labels, dimension lines, rings, numbered markers,
key, measurements and open questions.
Copy both files next to your images and replace the placeholder content.

## Deliver

Verify geometry, measurements and behaviour against the models. Label
schematics.

`uv run scripts/export_panel.py <panel.html> <out.png>` writes an opaque
PNG and a preview at the width a PR comment shows it. Keep both outside
the repository. The script fails when text is smaller than 11 px at
that width, a font or image is missing, text runs off the panel, two
labels overlap or a label is hard to read on the drawing under it.
Inspect the preview. Enlarge small labels or split the graphic as needed.
The script also prints the number of words on the panel. If a reviewer
could not take them in at a glance, cut or move detail to the text.

Then read the views and labels without the explanations. Can a reviewer
point to the affected feature, tell the two states apart and see the
decisive difference? Revise any view that fails this test.

Check leader endpoints and colour fidelity. At a glance, the headline
and changed feature should stand out even with the logo hidden. Check
that the set shows every statement of the text that needs a picture,
and nothing that the text leaves out. For a series, use
numbered, descriptive filenames and return a separate link to each PNG
in reading order.

In your reply, list every presentation choice you made that the style
reference does not record, such as a colour, symbol, type size or naming
rule. Give its exact value, meaning and reason. The developer decides
whether to add it to the reference.
