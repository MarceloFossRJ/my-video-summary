#!/usr/bin/env python3
"""Collapse a watch report's rolling-caption transcript into readable blocks.

Usage: transcript.py REPORT.md [--block SECONDS]

Auto-captions repeat each line two or three times as they scroll. This keeps
the first occurrence of each line and groups text into blocks that start every
SECONDS (default 30), each prefixed with its [M:SS] start time.
Stdlib only.
"""
import argparse
import re

LINE = re.compile(r"^\[(?:(\d+):)?(\d{1,2}):(\d{2})\]\s*(.*)$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--block", type=int, default=30)
    args = ap.parse_args()

    text = open(args.report, encoding="utf-8").read()
    section = text.split("## Transcript", 1)[-1]

    blocks, buf, start = [], [], None
    prev_words = []
    for raw in section.splitlines():
        m = LINE.match(raw.strip())
        if not m:
            continue
        h, mi, s, body = m.groups()
        t = int(h or 0) * 3600 + int(mi) * 60 + int(s)
        words = body.split()
        if not words:
            continue
        # drop the prefix already emitted by the previous rolling line
        overlap = 0
        for k in range(min(len(prev_words), len(words)), 0, -1):
            if prev_words[-k:] == words[:k]:
                overlap = k
                break
        new = words[overlap:]
        prev_words = (prev_words + new)[-40:]
        if not new:
            continue
        if start is None or t - start >= args.block:
            if buf:
                blocks.append((start, " ".join(buf)))
            buf, start = [], t
        buf.extend(new)
    if buf:
        blocks.append((start, " ".join(buf)))

    for t, body in blocks:
        print(f"[{t // 60}:{t % 60:02d}] {body}")


if __name__ == "__main__":
    main()
