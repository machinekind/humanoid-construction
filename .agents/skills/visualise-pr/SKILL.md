---
name: visualise-pr
description: Show a reviewing engineer what a pull request or project change does, in Machinekind's dark style. Use for engineering review panels, CAD comparisons and visual updates for publication.
---

# Visualise a pull request

A pull request illustration lets engineers see what changed from the
base branch without opening the model.

A panel has two goals, in this order:

1. **Tell the reviewing engineer correctly and clearly what the pull
   request changed.** Take every view, label and number from the two
   versions of the design, so the reviewer can check it.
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
  hashes, branch names, file paths, long lists of parts, commands and
  links.

Draft the text along with the panel. Return it in your reply for the
developer to post.

## Explain each change

Read the diff alongside the PR description. Before choosing views, write
a short explanation of each significant change for the panel itself.
Name the affected part, describe the previous state and say what the PR
changes and why it matters.

Place each explanation beside the evidence that lets the reviewer check
it. Label the previous and proposed states, give comparable measurements
where relevant and say what still needs verification. When sources
disagree, show which reference the PR follows and how the design changes.

## Choose what matters

Use the PR's actual base. Exclude changes inherited from earlier PRs.

A single panel suits a focused change that a reviewer can take in at a
glance. For a large change, deliver a series of separate PNG files.
Group the changes by subsystem or review question before laying out the
views. Keep related changes on one panel and give unrelated topics their
own. When in doubt, choose the smaller panel and the shorter series.

Lead with the change most likely to affect a design decision. Show one
representative example of repeated fixes and say how many places it
covers. Keep distinct problems visible even when they affect the same
part. Leave housekeeping and purely textual changes in the PR
description.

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
with its matching linked parts. Use temporary copies for edits. Label
an edit made to demonstrate a behaviour as a test, apart from the changes
in the PR. A single annotated view can explain the result. Pair or
overlay views when useful.

Preserve the original colours, materials and markings of components in
renders and photographs. Carry part, instance and face colours through
CAD export and check the result against the source model.

If the critical difference is hidden or too small to see in context,
add a close-up, section or diagram beside the model. Put measurements
on the features they describe. Explain the consequence in the caption.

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

This style is the default for every panel. Adapt a rule only where it
would make the change harder to see.

Pair a tall, condensed white headline with the illustration on an
uninterrupted ink background (`#0d0f10`). Set the headline flush left
and finish it with a soft red full stop (`#d86a6a`).
Leave generous space between the words and the geometry.

State the engineering result in plain English. For a clearance fix, pair
**THE SHAFT CLEARS THE COVER.** with a section showing the measured gap
at the closest point. Explain which edit created the gap. Omit hype
and exclamation marks. Leave commit hashes, branch names, PR numbers and
file paths to the accompanying text.

### Compose around the change

- **Local detail.** Crop to the feature and its mating part. Anchor a
  compact title near the lower left. Add a locator only if needed.
- **Wide panel.** Centre the left text block vertically opposite a large
  view on the right. Align the headline and optional supporting line.
- **Several locations.** Use the assembly as a map. Key numbered leaders
  to matching detail headings. Give the comparisons room first, then
  size the overview and title around them.
- **Series.** Make each file stand on its own. Keep the views,
  measurements, key and open questions of one comparison together.
  Split crowded views across images before shrinking labels. Repeat
  margins, type sizes and annotation styles across the series.

Size the canvas to the change. When in doubt, keep it minimal. Scale from
128 px margins and 44 px gaps between text blocks at 1920 × 1080, or
88 px margins on a 1080 px square. Separate groups with whitespace or
white rules at 20% opacity, 1 px thick at display size. Use square
corners. Avoid boxed cards, shadows, glows and decorative icons.

### Type on ink

Use these proportions as a starting point at 1920 × 1080 before export.
Line height is relative to font size. Tracking is in em.

| Role | Face and weight | Size | Line height | Tracking | White opacity |
| --- | --- | --- | --- | --- | --- |
| Uppercase headline | Big Shoulders Display 500 | 168 px | 0.86 | 0.012 | 100% |
| Supporting sentence | IBM Plex Sans 400 | 36 px | 1.42 | −0.01 | 82% |
| Uppercase label above title | IBM Plex Mono 500 | 22 px | 1.3 | 0.20 | 82% |
| Measurements and IDs | IBM Plex Mono 500 | 21 px | 1.3 | 0.04 | 82% |
| Secondary technical notes | IBM Plex Mono 400 | 21 px | 1.3 | 0.14 | 55% |

Break longer headlines at a phrase boundary. Use 116–132 px and a line
height of at least 0.96 for wrapped capitals. When a subsystem or part
name helps locate the change, put it above the title after a thin rule
(76 px plus a 24 px gap). Omit captions and footers that add no information.

Use IBM Plex Sans 500 in sentence case for small headings and labels
at 82% white. Use tabular numerals and preserve unit case. Big Shoulders
Display may appear as Big Shoulders Display Thin, weight Medium. Fall
back to Oswald or Arial Narrow for titles, system sans for prose and
system monospace for data.

### Draw attention to the engineering

Light the model so edges, recesses and mating faces remain distinct.
Use functional colours to distinguish revisions, groups of parts,
clearances or interference. Give each colour one meaning and label it
directly or in a key. Place labels in open space with fine leaders
ending on the feature. On overlays, label the dashed original and solid
replacement directly.

Use labelled outlines or translucent highlights over the original
colours to pick out affected instances. Carry the same key from the
locator to the section so the reviewer can follow each part.

For a photo that serves as evidence, show the actual assembly under
review in its true colours. For a decorative machine photo, convert to
greyscale, multiply by brand red (`#bd3e3e`) and darken the lower edge
beneath text. Keep this darker red off small text on ink. Avoid stock
imagery.

### Optional signature

Use supplied official artwork only. Place the white symbol or horizontal
lockup at the upper left, at least 32 px or 140 px wide respectively
at display size. Leave one sixth of the symbol width clear around the
complete logo. Never redraw, typeset, recolour or distort it.

In unused space, an oversized brand-red symbol may enter from the right,
cropped by the frame at 15% opacity. Omit it if it competes with the
drawing. The composition should read as Machinekind without a logo.

## Deliver

Verify geometry, measurements and behaviour against the models. Label
schematics. Inspect at the intended display width, including the GitHub
comment column for PRs. Keep all text at least 11 px at that width.
For example, a 1920 px layout displayed at 700 px needs at least 31 px
type before export. Enlarge small labels or split the graphic as needed.

Then read the views and labels without the explanations. Can a reviewer
point to the affected feature, tell the two states apart and see the
decisive difference? Revise any view that fails this test.

Export opaque PNGs at 2× outside the repository. Check leader endpoints
and colour fidelity. At a glance, the headline and changed feature
should stand out even with the logo hidden. Check that the set covers
every significant change. For a series, use numbered, descriptive
filenames and return a separate link to each PNG in reading order.
