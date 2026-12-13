# Machinekind dark style

Pair a tall, condensed white headline with the illustration on an
uninterrupted ink background (`#0d0f10`). Set the headline flush left
and finish it with a soft red full stop (`#d86a6a`).
Leave generous space between the words and the geometry.

State the engineering result in plain English. For a clearance fix, pair
**THE SHAFT CLEARS THE COVER.** with a section showing the measured gap
at the closest point. Explain which edit created the gap. Omit hype
and exclamation marks. Leave commit hashes, branch names, PR numbers and
file paths to the accompanying text.

## Compose around the change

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

Lay out a panel for a pull request at 700 px, the width at which a
GitHub comment shows it, and let the height follow the content. Use
40 px margins, 16 px between text blocks and 32 px on each side of the
rule between two changes.

## Type on ink

Use these proportions as a starting point for a single frame at
1920 × 1080 before export. Line height is relative to font size.
Tracking is in em.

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

On a 700 px review panel, use these sizes. They are the sizes the
reviewer sees, so keep every text at 11 px or more.

| Role | Face and weight | Size | Line height | Tracking | White opacity |
| --- | --- | --- | --- | --- | --- |
| Uppercase headline | Big Shoulders Display 500 | 56 px | 0.96 | 0.012 | 100% |
| Supporting sentence | IBM Plex Sans 400 | 16 px | 1.5 | −0.01 | 82% |
| Small heading | IBM Plex Sans 500 | 19 px | 1.14 | 0 | 82% |
| Explanation | IBM Plex Sans 400 | 15 px | 1.5 | 0 | 82% |
| Label on a view or in a key | IBM Plex Sans 500 | 13 px | 1.25 | 0 | 82% |
| Uppercase label above title | IBM Plex Mono 500 | 11.5 px | 1.3 | 0.20 | 82% |
| Measurements and IDs | IBM Plex Mono 500 | 13 px | 1.3 | 0.04 | 82% |
| Secondary technical notes | IBM Plex Mono 400 | 11.5 px | 1.3 | 0.14 | 55% |

The thin rule before the label above the title is 40 px plus a 12 px gap.

Use IBM Plex Sans 500 in sentence case for small headings and labels
at 82% white. Use tabular numerals and preserve unit case. Big Shoulders
Display may appear as Big Shoulders Display Thin, weight Medium. Fall
back to Oswald or Arial Narrow for titles, system sans for prose and
system monospace for data.

## Draw attention to the engineering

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

## Annotation colours

Use each colour for the same meaning on every panel. Explain the ones
you use in a key or label them directly.

| Meaning | Colour |
| --- | --- |
| Proposed state, tracked feature or grounded group | Mint `#80DBC2` |
| Previous state or fault | Coral `#FF8B82` |
| Separate reference, missing part or open question | Amber `#FAC17F` |
| Confirmed overlap of solids | Diagonal `#FFB3A5` hatching on `#B13F3C` |
| Mating parts in a section | Blue `#537A84` with `#ACD6DF` edges and slate `#52616B` with `#B9CFDA` edges |
| Translucent overlay on a group of parts | Mint `#5FDFBF` at 29% opacity or coral `#F66653` at 46%, with matching outlines at 87% |

In a series, number each panel in mint before the label above the title,
as in `01 / 04`. Use the same two-digit numbers for markers on an
overview and at the start of the filenames.

Draw marks on a view 1 px thick at display size, in the annotation
colour of what they mark or in white at 82%.

| Mark | Form |
| --- | --- |
| Leader | Straight line ending in a 5 px dot on the feature |
| Ring around a feature | Circle, unfilled |
| Numbered marker | 24 px ring on ink with the number in IBM Plex Mono 500 at 11.5 px |
| Dimension line | Line with a 9 px tick across each end and the value beside it |

For a relationship that no view shows, write the parts as labels in a
row, in the order in which each one positions the next. Join them with
28 px rules in white at 55%. Leave a gap in the middle of a coral rule
where a connection is missing.

## Optional signature

Use supplied official artwork only. Place the white symbol or horizontal
lockup at the upper left, at least 32 px or 140 px wide respectively
at display size. Leave one sixth of the symbol width clear around the
complete logo. Never redraw, typeset, recolour or distort it.

In unused space, an oversized brand-red symbol may enter from the right,
cropped by the frame at 15% opacity. Omit it if it competes with the
drawing. The composition should read as Machinekind without a logo.
