# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Export a review panel written in HTML as a PNG and check that it reads.

    uv run export_panel.py <panel.html> <out.png>

Lays the page out at its own width in Chromium, which is the width a pull
request comment shows it at, and writes the PNG enlarged for sharp display.
<out>.preview.png is the same panel at the size the reviewer sees; look at
that one to judge legibility. Prints the number of words on the panel, so
that the author can judge whether a reviewer takes them in at a glance.

Fails when text is smaller than the minimum, a font fell back, an image is
missing, content runs out of its box, two labels overlap or a label lies on
a part of the drawing that leaves it hard to read.
"""

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

SMALLEST_TEXT = 11  # CSS px at display width
LOWEST_CONTRAST = 3  # between a label and the drawing under it
LARGEST_OBSCURED = 0.25  # share of a label that may lie on such a background
INK = (13, 15, 16)
EXPORT_SCALE = 4
BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")

PROBE = """
<pre id="panel-report" hidden></pre>
<script>
addEventListener("load", async () => {
  await document.fonts.ready;
  const panel = document.querySelector(".panel") || document.body;
  const box = panel.getBoundingClientRect();
  const report = {width: box.width, height: box.height, small: [], fonts: [], broken: [], overflow: [], labels: [], words: 0};
  const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT);
  for (let node; (node = walker.nextNode());) {
    const text = node.textContent.trim().replace(/\\s+/g, " ");
    const style = getComputedStyle(node.parentElement);
    if (!text || style.display === "none") continue;
    report.words += text.split(" ").filter(word => /[a-z0-9]/i.test(word)).length;
    if (parseFloat(style.fontSize) < SMALLEST_TEXT)
      report.small.push(`${parseFloat(style.fontSize)} px: ${text.slice(0, 40)}`);
    report.fonts.push(style.fontFamily);
    const range = document.createRange();
    range.selectNodeContents(node);
    const area = range.getBoundingClientRect();
    if (area.left < box.left - 0.5 || area.right > box.right + 0.5)
      report.overflow.push(text.slice(0, 40));
  }
  for (const label of panel.querySelectorAll(".label, .marker")) {
    const area = label.getBoundingClientRect();
    const style = getComputedStyle(label);
    report.labels.push({text: label.textContent.trim(), colour: style.color,
                        backed: style.backgroundColor !== "rgba(0, 0, 0, 0)",
                        box: [area.left - box.left, area.top - box.top, area.right - box.left, area.bottom - box.top]});
  }
  for (const image of panel.querySelectorAll("img"))
    if (!image.naturalWidth) report.broken.push(image.getAttribute("src"));
  report.fonts = [...new Set(report.fonts)];
  document.getElementById("panel-report").textContent = JSON.stringify(report);
});
</script>
""".replace("SMALLEST_TEXT", str(SMALLEST_TEXT))


def chromium(*arguments):
    browser = next((path for path in map(shutil.which, BROWSERS) if path), None)
    if browser is None:
        raise SystemExit("Install Chromium to export panels.")
    return subprocess.run(
        [browser, "--headless", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", *arguments],
        capture_output=True, text=True, check=True,
    ).stdout


def fallbacks(stacks):
    """Return the font stacks whose first family is not installed."""
    listed = subprocess.run(["fc-list", "--format", "%{family}\n"], capture_output=True, text=True, check=True).stdout
    installed = {name.strip().lower() for line in listed.splitlines() for name in line.split(",")}
    missing = []
    for stack in stacks:
        families = [name.strip().strip("\"'") for name in stack.split(",")]
        used = next((name for name in families if name.lower() in installed), "a generic font")
        # A variable font can register under a longer name, such as "… Thin".
        if not used.startswith(families[0]):
            missing.append(f"{families[0]} -> {used}")
    return missing


def luminance(colour):
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (value / 255 for value in colour)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def label_problems(labels, bare):
    """Return the labels that overlap each other and those hard to read on the drawing."""
    overlapping, obscured = [], []
    for index, label in enumerate(labels):
        left, top, right, bottom = label["box"]
        for other in labels[index + 1 :]:
            if min(right, other["box"][2]) - max(left, other["box"][0]) > 1 \
                    and min(bottom, other["box"][3]) - max(top, other["box"][1]) > 1:
                overlapping.append(f"{label['text']} / {other['text']}")
        red, green, blue, *alpha = (float(value) for value in re.findall(r"[\d.]+", label["colour"]))
        opacity = alpha[0] if alpha else 1
        text = luminance([opacity * c + (1 - opacity) * i for c, i in zip((red, green, blue), INK)])
        if label["backed"]:
            continue  # it brings its own background
        data = bare.crop((round(left), round(top), round(right), round(bottom))).tobytes()
        under = [luminance(data[offset : offset + 3]) for offset in range(0, len(data), 3)]
        low = sum((max(text, back) + 0.05) / (min(text, back) + 0.05) < LOWEST_CONTRAST for back in under)
        if under and low / len(under) > LARGEST_OBSCURED:
            obscured.append(label["text"])
    return overlapping, obscured


def main(source, output):
    source, output = Path(source).resolve(), Path(output)
    with tempfile.TemporaryDirectory() as scratch:
        probe = Path(scratch) / "probe.html"
        probe.write_text(f'<base href="{source.parent.as_uri()}/">\n{source.read_text()}\n{PROBE}')
        dom = chromium("--virtual-time-budget=5000", "--dump-dom", probe.as_uri())
        found = re.search(r'<pre id="panel-report"[^>]*>(.+?)</pre>', dom, re.S)
        if not found:
            raise SystemExit("The page did not finish loading.")
        report = json.loads(html.unescape(found.group(1)))
        width, height = round(report["width"]), round(report["height"])

        shot = Path(scratch) / "shot.png"
        # The window includes browser chrome in some versions, so overshoot and crop.
        chromium(f"--window-size={width},{height + 200}", f"--force-device-scale-factor={EXPORT_SCALE}",
                 f"--screenshot={shot}", source.as_uri())
        image = Image.open(shot).convert("RGB").crop((0, 0, width * EXPORT_SCALE, height * EXPORT_SCALE))

        # The same page without its labels shows what each label lies on.
        bare = Path(scratch) / "bare.html"
        bare.write_text(f'<base href="{source.parent.as_uri()}/">\n{source.read_text()}\n'
                        "<style>.label, .marker { visibility: hidden }</style>")
        chromium(f"--window-size={width},{height + 200}", f"--screenshot={shot}", bare.as_uri())
        overlapping, obscured = label_problems(report["labels"], Image.open(shot).convert("RGB"))

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)
    preview = output.with_suffix(".preview.png")
    image.resize((width, height), Image.LANCZOS).save(preview)
    print(f"{output}  {image.width}x{image.height} px, shown at {width}x{height}")
    print(f"{preview}  as the reviewer sees it, {report['words']} words")

    problems = {
        f"text below {SMALLEST_TEXT} px": report["small"],
        "font not installed, fell back": fallbacks(report["fonts"]),
        "image not found": report["broken"],
        "text outside the panel": report["overflow"],
        "labels overlap": overlapping,
        "label hard to read on the drawing under it": obscured,
    }
    for title, items in problems.items():
        for item in items:
            print(f"PROBLEM {title}: {item}")
    return 1 if any(problems.values()) else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
