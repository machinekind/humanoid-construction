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
missing or content runs out of its box.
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
EXPORT_SCALE = 4
BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")

PROBE = """
<pre id="panel-report" hidden></pre>
<script>
addEventListener("load", async () => {
  await document.fonts.ready;
  const panel = document.querySelector(".panel") || document.body;
  const box = panel.getBoundingClientRect();
  const report = {width: box.width, height: box.height, small: [], fonts: [], broken: [], overflow: [], words: 0};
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
    }
    for title, items in problems.items():
        for item in items:
            print(f"PROBLEM {title}: {item}")
    return 1 if any(problems.values()) else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
