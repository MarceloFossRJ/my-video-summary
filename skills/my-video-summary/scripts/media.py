#!/usr/bin/env python3
"""ffmpeg helpers for my-video-summary. Stdlib only; needs ffmpeg on PATH.

  media.py sheet OUT.jpg IMG [IMG ...] [--cols N] [--width W]
  media.py sheet OUT.jpg --from-report REPORT.md [--cols N] [--width W]
      Tile images (in the given order, or every frame a watch report lists)
      into one contact sheet for review.

  media.py still VIDEO TIME OUT.jpg [--width 1280]
      Grab one full-resolution frame at TIME (SS, MM:SS, or decimal seconds).

  media.py gif VIDEO START DURATION OUT.gif [--max-bytes 1000000]
      Cut a palette-optimised GIF. Steps down width/fps until it fits the budget
      and prints the final size; exits 3 when even the smallest setting is over.
"""
import argparse
import math
import os
import re
import subprocess
import sys
import tempfile


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def report_frames(report):
    text = open(report, encoding="utf-8").read()
    return re.findall(r"`([^`]*frame_\d+\.jpg)`", text)


def sheet(args):
    if args.from_report:
        args.images = report_frames(args.from_report) + list(args.images)
    if not args.images:
        sys.exit("sheet: no images")
    cols = args.cols
    rows = math.ceil(len(args.images) / cols)
    with tempfile.TemporaryDirectory() as tmp:
        for i, img in enumerate(args.images):
            os.symlink(os.path.abspath(img), os.path.join(tmp, f"{i:04d}.jpg"))
        run(["ffmpeg", "-loglevel", "error", "-y", "-start_number", "0", "-i",
             os.path.join(tmp, "%04d.jpg"),
             "-vf", f"scale={args.width}:-1,tile={cols}x{rows}", "-frames:v", "1", args.out])
    print(args.out)


def still(args):
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(args.time), "-i", args.video,
         "-frames:v", "1", "-vf", f"scale='min({args.width},iw)':-2", "-q:v", "3", args.out])
    print(args.out)


def gif(args):
    for width, fps, colors in ((720, 10, 96), (640, 10, 64), (560, 8, 64), (480, 8, 48), (400, 6, 32)):
        vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
              f"[a]palettegen=max_colors={colors}[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(args.start), "-t", str(args.duration),
             "-i", args.video, "-vf", vf, args.out])
        size = os.path.getsize(args.out)
        if size <= args.max_bytes:
            print(f"{args.out} {size} bytes ({width}px, {fps}fps)")
            return
    print(f"{args.out} {size} bytes: over budget even at 400px/6fps; shorten the clip", file=sys.stderr)
    sys.exit(3)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet"); s.add_argument("out"); s.add_argument("images", nargs="*")
    s.add_argument("--from-report")
    s.add_argument("--cols", type=int, default=4); s.add_argument("--width", type=int, default=480)
    s.set_defaults(fn=sheet)
    s = sub.add_parser("still"); s.add_argument("video"); s.add_argument("time"); s.add_argument("out")
    s.add_argument("--width", type=int, default=1280); s.set_defaults(fn=still)
    s = sub.add_parser("gif"); s.add_argument("video"); s.add_argument("start"); s.add_argument("duration")
    s.add_argument("out"); s.add_argument("--max-bytes", type=int, default=1_000_000); s.set_defaults(fn=gif)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
