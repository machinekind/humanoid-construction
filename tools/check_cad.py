"""Run SolidCraft on local edits and their dependents, selected files, or all designs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import subprocess
import sys
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "cad"
CLI = ROOT / "tools/solidcraft-cli"
EXTENSIONS = {".scprt", ".scasm", ".scdwg"}


def git_paths(command, *args):
    names = subprocess.check_output(["git", command, "-z", *args], cwd=ROOT)
    return {ROOT / name.decode() for name in names.split(b"\0") if name}


def dependencies(path):
    """Read the saved references without loading solids or following external paths."""
    drawing = path.suffix == ".scdwg"
    with ZipFile(path) as archive:
        doc = json.loads(archive.read("drawing.json" if drawing else "document.json"))
    links = doc["sources"] if drawing else doc.get("links", {}).values()
    sources = set()
    for link in links:
        name = Path(link["path"])
        source = (path.parent / name).resolve()
        if name.is_absolute() or not source.is_relative_to(CAD) or not source.is_file():
            sys.exit(f"{path.relative_to(ROOT)}: invalid CAD link {name}")
        sources.add(source)
    return sources, bool(doc.get("configs"))


def check(path, configured):
    commands = []
    args = [CLI, "run", "-", "--results", "--param-check", "strict"]
    if path.suffix == ".scdwg":
        commands.append(("doc.open", {"path": str(path)}))
        commands.append(("drawing.check", {}))
    else:
        args.extend(["--in", path])
        if configured:
            commands.append(("config.rebuild_all", {}))
        if path.suffix == ".scasm":
            commands.append(("component.links", {}))
            commands.append(("joint.solve", {"quiet": True}))
            commands.append(("joint.list", {"quiet": True, "moving_only": True, "summary": True}))

    script = {"commands": [{"command": name, "params": params} for name, params in commands]}
    result = subprocess.run(args, text=True, input=json.dumps(script), capture_output=True)
    if result.returncode:
        return [result.stderr.strip() or result.stdout]
    problems = []
    for (name, _), reply in zip(commands, json.loads(result.stdout), strict=True):
        if name == "component.links":
            problems.extend(f"Refresh {link['path']}" for link in reply["links"]
                            if not link["found"] or link["changed"])
        elif name == "config.rebuild_all" and reply["failed"]:
            problems.append(f"{reply['failed']} configurations failed")
            for row in reply["rows"]:
                if row.get("failures"):
                    problems.append(f"{row['name']}: {row['failures']}")
        elif name == "joint.list":
            problems.extend(reply["floating"])
        elif name == "doc.open" and reply["errors"]:
            problems.append(f"Drawing source failed to open cleanly ({reply['errors']})")
        elif name in ("joint.solve", "drawing.check"):
            for key in ("errors", "conflicts", "findings"):
                problems.extend(reply.get(key, []))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--all", action="store_true", help="check the entire CAD tree")
    scope.add_argument("--since", metavar="REF", help="include edits since this commit (default HEAD)")
    scope.add_argument("files", nargs="*", type=Path, help="check only these files")
    args = parser.parse_args()
    selected = {path.resolve() for path in args.files}
    for path in selected:
        if not path.is_relative_to(CAD) or path.suffix not in EXTENSIONS or not path.is_file():
            sys.exit(f"Unknown CAD file: {path}")
    if not args.files and not args.all:
        changes = git_paths("diff", "--name-only", "--no-renames", args.since or "HEAD", "--")
        changes |= git_paths("ls-files", "--others", "--exclude-standard", "--", "cad")
        args.all = bool(changes & {CLI, Path(__file__), ROOT / ".github/workflows/check.yml"})
        selected = {p for p in changes if p.is_relative_to(CAD) and p.suffix in EXTENSIONS}
        if not args.all and not selected:
            return

    files = selected if args.files else {p for p in CAD.rglob("*") if p.suffix in EXTENSIONS and p.is_file()}
    graph, configured = {}, {}
    for path in sorted(files):
        try:
            graph[path], configured[path] = dependencies(path)
        except (BadZipFile, ValueError, KeyError) as error:
            sys.exit(f"{path.relative_to(ROOT)}: {error}")
    if args.all:
        # Standalone parts and their installed configurations can differ.
        selected = files.copy()

    order = TopologicalSorter(graph)
    try:
        order.prepare()
    except CycleError as error:
        sys.exit("Circular CAD links: " + " -> ".join(str(p.relative_to(CAD)) for p in error.args[1]))
    with ThreadPoolExecutor(max_workers=3) as pool:
        while order.is_active():
            ready = order.get_ready()
            if not args.files:
                selected.update(p for p in ready if p in graph and graph[p] & selected)
            batch = sorted(selected.intersection(ready))
            failed = False
            reports = pool.map(check, batch, (configured[p] for p in batch))
            for path, problems in zip(batch, reports):
                print(path.relative_to(ROOT), flush=True)
                for problem in problems:
                    failed = True
                    print(f"  {problem}", file=sys.stderr)
            if failed:
                sys.exit(1)
            order.done(*ready)


if __name__ == "__main__":
    main()
