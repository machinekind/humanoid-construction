"""Resume a Blender render or assemble the three 24 fps films with FFmpeg."""

import argparse
import json
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 24
SHOTS = {"01-Silhouette": (1, 192), "02-Motion": (193, 576), "03-Mechanism": (577, 864)}
SPLIT = 769
SIDE = 544


def complete(path, width):
    if not path.is_file() or path.stat().st_size < 32:
        return False
    with path.open("rb") as file:
        file.seek(16)
        dimensions = struct.unpack(">II", file.read(8))
        file.seek(-8, 2)
        return dimensions == (width, 1080) and file.read(8) == b"IEND\xaeB`\x82"


def intervals(folder, start, end, width):
    """Reuse completed frames, including after an interrupted render."""
    first = None
    for frame in range(start, end + 1):
        if not complete(folder / f"{frame:04}.png", width):
            if first is None:
                first = frame
        elif first is not None:
            yield first, frame - 1
            first = None
    if first is not None:
        yield first, end


def render(root, first, last, camera, samples):
    width = 1920 if camera == "Master" else SIDE
    folder = root / camera
    folder.mkdir(parents=True, exist_ok=True)
    for start, end in intervals(folder, first, last, width):
        scene = "import bpy;sc=bpy.context.scene;"
        if camera != "Master":
            scene += f'sc.camera=bpy.data.objects["{camera} linkage"];sc.render.resolution_x={width};'
        if samples:
            scene += f"sc.eevee.taa_render_samples={samples};"
        subprocess.run(
            [
                "blender",
                "--background",
                "--threads",
                "12",
                str(HERE / "Czesio.blend"),
                "--python-exit-code",
                "1",
                "--python-expr",
                scene,
                "--render-output",
                str(folder / "####"),
                "--frame-start",
                str(start),
                "--frame-end",
                str(end),
                "--render-anim",
            ],
            check=True,
        )


def source(root, camera, start):
    return [
        "-framerate",
        str(FPS),
        "-start_number",
        str(start),
        "-i",
        str(root / camera / "%04d.png"),
    ]


def encode(root, output, name):
    """The rear view remains centred between opposing side views of the same crank pair."""
    start, end = SHOTS[name]
    sources = source(root, "Master", start)
    last = name == "03-Mechanism"
    filters = ""
    if last:
        for side in ("Left", "Right"):
            sources += source(root, side, SPLIT)
        split_frame = SPLIT - start
        mid = 1920 - 2 * SIDE
        filters = (
            f"[0:v]split=2[before][after];[before]trim=end_frame={split_frame},setpts=PTS-STARTPTS,setsar=1[intro];"
            f"[after]trim=start_frame={split_frame},setpts=PTS-STARTPTS,crop={mid}:1080:{SIDE}:0[rear];"
            "[1:v][rear][2:v]hstack=inputs=3:shortest=1,setsar=1,"
            f"drawbox=x={SIDE - 1}:y=0:w=2:h=ih:c=0x141920:t=fill,"
            f"drawbox=x={1919 - SIDE}:y=0:w=2:h=ih:c=0x141920:t=fill[three];"
            "[intro][three]concat=n=2:v=1:a=0,"
        )
    else:
        filters = "[0:v]"
    filters += "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[out]"
    output.mkdir(parents=True, exist_ok=True)
    temp = output / f".{name}.partial.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-y",
            *sources,
            "-filter_complex",
            filters,
            "-map",
            "[out]",
            "-frames:v",
            str(end - start + 1),
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-preset",
            "medium",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-movflags",
            "+faststart",
            str(temp),
        ],
        check=True,
    )
    stream = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(temp),
            ]
        )
    )["streams"][0]
    assert (stream["width"], stream["height"]) == (1920, 1080)
    assert (
        stream["avg_frame_rate"] == "24/1"
        and int(stream["nb_read_frames"]) == end - start + 1
    )
    temp.replace(output / f"{name}.mp4")
    print(f"{name} · {end - start + 1} frames", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, default=HERE / "frames")
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--film", choices=SHOTS)
    parser.add_argument("--encode-only", action="store_true")
    parser.add_argument("--samples", type=int)
    args = parser.parse_args()
    for name in [args.film] if args.film else SHOTS:
        start, end = SHOTS[name]
        if not args.encode_only:
            render(args.frames.resolve(), start, end, "Master", args.samples)
            if name == "03-Mechanism":
                for side in ("Left", "Right"):
                    render(args.frames.resolve(), SPLIT, end, side, args.samples)
        encode(args.frames.resolve(), args.output, name)


if __name__ == "__main__":
    main()
