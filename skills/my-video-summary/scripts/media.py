#!/usr/bin/env python3
"""ffmpeg helpers for my-video-summary. Stdlib only; needs ffmpeg on PATH.

  media.py sheet OUT.jpg IMG [IMG ...] [--cols N] [--width W]
  media.py sheet OUT.jpg --from-report REPORT.md [--cols N] [--width W]
  media.py sheet OUT.jpg --from-dir DIR [--cols N] [--width W]
      Tile images into one contact sheet for review, and print a GRID MAP:
      one line per sheet row, "[n] time name" for each tile left to right.
      Read the map with the sheet; it is the only reliable tile -> time link
      (ffmpeg builds without drawtext cannot label tiles).
      Times come from the watch report (t=MM:SS) or from file names holding
      "_<M>m<SS>s" (as written by `slides`); otherwise the file name is shown.

  media.py slides VIDEO OUTDIR [--every 2] [--polarity dark|bright]
                  [--threshold N] [--min-len 4] [--width 400]
      Find slide segments by frame brightness (slides vs presenter camera),
      across the WHOLE video. Writes one preview per segment, grabbed at the
      segment's last slide sample (animations are fully built by then), named
      slide_<NNN>_<M>m<SS>s.jpg, plus OUTDIR/index.tsv
      (n, start, end, grab). Default threshold: Otsu split of the brightness
      histogram. Default polarity: dark (dark slides, bright camera).

  media.py still VIDEO TIME STEM [--id=VIDEO_ID] [--width 1280] [--crop SIDE[:FRAC]|W:H:X:Y]
      Grab one full-resolution frame at TIME (SS, M:SS or H:MM:SS, decimals
      allowed). Prints the path it wrote.

  media.py gif VIDEO START DURATION STEM [--id=VIDEO_ID] [--max-bytes 1000000] [--crop ...]
      Cut a palette-optimised GIF. Steps down width/fps until it fits the budget
      and prints the path and final size; exits 3 when even the smallest
      setting is over.

  Asset names (still and gif): STEM is a path without extension, such as
  assets/03-caching. The file is written as
  <dir>/<VIDEO_ID>_<name>_<M>m<SS>s.jpg|.gif, using TIME or START as the
  video time (minutes may pass 59: 75m12s). VIDEO_ID is cleaned for file
  names ([A-Za-z0-9_-], others become "-", at most 32 characters); without
  --id the prefix is left out. A .jpg/.gif already on STEM is dropped.
  Pass the ID as --id=VALUE: YouTube IDs can start with "-".
      --crop keeps only part of the frame (e.g. the slide panel of a
      picture-in-picture layout): left|right|top|bottom[:FRAC] keeps that
      side's FRAC of the frame (default 0.65); W:H:X:Y is an explicit pixel crop.
"""
import argparse
import glob
import math
import os
import re
import subprocess
import sys
import tempfile



def run(cmd):
    """Run an ffmpeg command; on failure exit 1 with ffmpeg's own message, not a traceback."""
    out = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if out.returncode:
        detail = (out.stderr.strip().splitlines() or ["no output"])[-1]
        sys.exit(f"{cmd[0]} failed (exit {out.returncode}): {detail}")


def crop_filter(spec):
    """'left|right|top|bottom[:FRAC]' keeps that share of the frame (default 0.65);
    'W:H:X:Y' is an explicit pixel crop. Returns a filter prefix ending in ','."""
    if not spec:
        return ""
    if re.fullmatch(r"\d+:\d+:\d+:\d+", spec):
        return f"crop={spec},"
    m = re.fullmatch(r"(left|right|top|bottom)(?::(0?\.\d+|1(?:\.0)?))?", spec)
    if not m:
        sys.exit(f"--crop: expected left|right|top|bottom[:FRAC] or W:H:X:Y, got {spec!r}")
    side, frac = m[1], float(m[2] or 0.65)
    rest = 1 - frac
    return {
        "left": f"crop=iw*{frac}:ih:0:0,",
        "right": f"crop=iw*{frac}:ih:iw*{rest}:0,",
        "top": f"crop=iw:ih*{frac}:0:0,",
        "bottom": f"crop=iw:ih*{frac}:0:ih*{rest},",
    }[side]


def fmt(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def seconds(time):
    """Seconds in a video time: SS, M:SS or H:MM:SS, each with optional decimals.
    Used as an argparse type, so bad input is a clean usage error (exit 2)."""
    try:
        total = 0.0
        for part in str(time).split(":"):
            total = total * 60 + float(part)
    except ValueError:
        total = -1
    if total < 0:
        raise argparse.ArgumentTypeError(f"expected a video time (SS, M:SS or H:MM:SS), got {time!r}")
    return total


def time_tag(sec):
    """A video time as written in file names: <M>m<SS>s (minutes may pass 59)."""
    sec = int(sec)
    return f"{sec // 60}m{sec % 60:02d}s"


# ---------- sheet ----------

def report_frames(report):
    text = open(report, encoding="utf-8").read()
    return re.findall(r"`([^`]*frame_\d+\.jpg)`\s*\(t=([\d:]+)", text)


def label_for(path, known):
    if path in known:
        return known[path]
    m = re.search(r"_(\d+)m(\d{2})s", os.path.basename(path))
    if m:
        return f"{int(m[1])}:{m[2]}"
    return ""


def sheet(args):
    known = {}
    images = []
    if args.from_report:
        for path, t in report_frames(args.from_report):
            images.append(path)
            known[path] = fmt(seconds(t))
    if args.from_dir:
        images += sorted(glob.glob(os.path.join(args.from_dir, "*.jpg")))
    images += list(args.images)
    if not images:
        sys.exit("sheet: no images")
    cols = args.cols
    rows = math.ceil(len(images) / cols)
    w = args.width
    h = int(w * 9 / 16) // 2 * 2  # fixed 16:9 cells, so mixed sizes (crops) tile cleanly
    with tempfile.TemporaryDirectory() as tmp:
        # normalise every image to one cell size and pixel format first: the
        # image-sequence reader drops frames that differ from the first one
        for i, img in enumerate(images):
            run(["ffmpeg", "-loglevel", "error", "-y", "-i", img, "-vf",
                 f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
                 "format=yuvj420p",
                 "-q:v", "3", os.path.join(tmp, f"{i:04d}.jpg")])
        run(["ffmpeg", "-loglevel", "error", "-y", "-start_number", "0", "-i",
             os.path.join(tmp, "%04d.jpg"),
             "-vf", f"tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", args.out])
    print(args.out)
    print(f"GRID MAP ({rows} rows x {cols} cols, read left to right):")
    for r in range(rows):
        cells = []
        for c in range(cols):
            i = r * cols + c
            if i >= len(images):
                break
            lab = label_for(images[i], known)
            name = os.path.splitext(os.path.basename(images[i]))[0]
            cells.append(f"[{i + 1}] {lab} {name}".replace("  ", " ").strip())
        print(f"row {r + 1}: " + " | ".join(cells))


# ---------- slides ----------

def brightness(video, every):
    out = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", video, "-vf",
         f"fps=1/{every},scale=64:-1,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
         "-f", "null", "-"],
        capture_output=True, text=True, check=True).stdout
    ts, ys, t = [], [], None
    for line in out.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m[1])
        m = re.search(r"YAVG=([\d.]+)", line)
        if m and t is not None:
            ts.append(t)
            ys.append(float(m[1]))
    return ts, ys


def otsu(values):
    hist = [0] * 256
    for v in values:
        hist[min(255, int(v))] += 1
    total = len(values)
    sum_all = sum(i * h for i, h in enumerate(hist))
    w0 = sum0 = 0
    best, best_t = -1.0, 128
    for t in range(256):
        w0 += hist[t]
        if w0 == 0 or w0 == total:
            continue
        sum0 += t * hist[t]
        m0, m1 = sum0 / w0, (sum_all - sum0) / (total - w0)
        between = w0 * (total - w0) * (m0 - m1) ** 2
        if between > best:
            best, best_t = between, t
    return best_t + 0.5


def slides(args):
    ts, ys = brightness(args.video, args.every)
    if not ys:
        sys.exit("slides: could not read frame brightness")
    thr = args.threshold if args.threshold is not None else otsu(ys)
    on = [(y < thr) if args.polarity == "dark" else (y > thr) for y in ys]
    segs, start = [], None
    for i, flag in enumerate(on + [False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            a, b = ts[start], ts[i - 1] + args.every
            if b - a >= args.min_len:
                segs.append((a, b))
            start = None
    os.makedirs(args.outdir, exist_ok=True)
    rows = ["n\tstart\tend\tgrab"]
    for n, (a, b) in enumerate(segs, 1):
        grab = max(a, b - args.every)  # last sample that was still a slide
        sec = int(grab)
        name = f"slide_{n:03d}_{time_tag(sec)}.jpg"
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{grab:.2f}", "-i", args.video,
             "-frames:v", "1", "-vf", f"scale={args.width}:-2", "-q:v", "4",
             os.path.join(args.outdir, name)])
        rows.append(f"{n}\t{fmt(a)}\t{fmt(b)}\t{fmt(grab)}")
    with open(os.path.join(args.outdir, "index.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    share = sum(b - a for a, b in segs) / (ts[-1] + args.every) if ts else 0
    print(f"{len(segs)} slide segments ({share:.0%} of the video), threshold {thr:.1f} "
          f"({args.polarity}); previews + index.tsv in {args.outdir}")
    if not segs:
        print("No segments: try --polarity bright, or set --threshold.", file=sys.stderr)


# ---------- still / gif ----------

def clean_id(raw):
    """Make an ID safe in a file name: keep [A-Za-z0-9_-], others become "-", max 32 characters.
    Same rule as video_info.py (scripts share no module; see AGENTS.md)."""
    return re.sub(r"[^A-Za-z0-9_-]", "-", raw)[:32]


def asset_path(stem, ext, sec, video_id):
    """<dir>/<video_id>_<name>_<M>m<SS>s<ext> for an asset taken at `sec` seconds."""
    base, given = os.path.splitext(stem)
    if given.lower() in (".jpg", ".gif"):
        stem = base
    folder, name = os.path.split(stem)
    prefix = f"{clean_id(video_id)}_" if video_id else ""
    return os.path.join(folder, f"{prefix}{name}_{time_tag(sec)}{ext}")


def still(args):
    out = asset_path(args.stem, ".jpg", args.time, args.id)
    vf = crop_filter(args.crop) + f"scale='min({args.width},iw)':-2"
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(args.time), "-i", args.video,
         "-frames:v", "1", "-vf", vf, "-q:v", "3", out])
    print(out)


def gif(args):
    out = asset_path(args.stem, ".gif", args.start, args.id)
    crop = crop_filter(args.crop)
    for width, fps, colors in ((720, 10, 96), (640, 10, 64), (560, 8, 64), (480, 8, 48), (400, 6, 32)):
        vf = (f"{crop}fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
              f"[a]palettegen=max_colors={colors}[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(args.start), "-t", str(args.duration),
             "-i", args.video, "-vf", vf, out])
        size = os.path.getsize(out)
        if size <= args.max_bytes:
            print(f"{out} {size} bytes ({width}px, {fps}fps)")
            return
    print(f"{out} {size} bytes: over budget even at 400px/6fps; shorten the clip or add --crop",
          file=sys.stderr)
    sys.exit(3)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sheet"); s.add_argument("out"); s.add_argument("images", nargs="*")
    s.add_argument("--from-report"); s.add_argument("--from-dir")
    s.add_argument("--cols", type=int, default=4); s.add_argument("--width", type=int, default=480)
    s.set_defaults(fn=sheet)

    s = sub.add_parser("slides"); s.add_argument("video"); s.add_argument("outdir")
    s.add_argument("--every", type=float, default=2.0)
    s.add_argument("--polarity", choices=("dark", "bright"), default="dark")
    s.add_argument("--threshold", type=float)
    s.add_argument("--min-len", type=float, default=4.0)
    s.add_argument("--width", type=int, default=400)
    s.set_defaults(fn=slides)

    s = sub.add_parser("still"); s.add_argument("video"); s.add_argument("time", type=seconds); s.add_argument("stem")
    s.add_argument("--width", type=int, default=1280); s.add_argument("--crop"); s.add_argument("--id")
    s.set_defaults(fn=still)

    s = sub.add_parser("gif"); s.add_argument("video"); s.add_argument("start", type=seconds)
    s.add_argument("duration"); s.add_argument("stem"); s.add_argument("--max-bytes", type=int, default=1_000_000)
    s.add_argument("--crop"); s.add_argument("--id"); s.set_defaults(fn=gif)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
